"""Importação transacional de histórico XML Comercializa v1."""
import hashlib
import re
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from defusedxml import ElementTree as ET
from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone
from core.models import (
    Category, Product, Sale, SaleItem, StockMovement, StockLot,
    StockLotAllocation, FinancialEntry, HistoricalImport,
)


def money(raw):
    value = Decimal(raw)
    if not value.is_finite() or not 0 <= value <= Decimal('99999999.99') or value != value.quantize(Decimal('.01')):
        raise ValueError('Valor monetário inválido')
    return value


def qty(raw, zero=False):
    value = int(raw)
    if not (int(not zero) <= value <= 100000):
        raise ValueError('Quantidade inválida')
    return value


def moment(raw):
    value = datetime.fromisoformat(raw)
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError('Data deve incluir fuso horário')
    return value


def backdate(model, obj, ts):
    model.objects.filter(pk=obj.pk).update(created_at=ts)


def validate_origin(simulated):
    if simulated != getattr(settings, 'DEMO_MODE', False):
        raise ValueError('Dados simulados exigem banco de análise isolado; dados registrados exigem banco regular.')
    if simulated and not is_isolated_analysis_database():
        raise ValueError('Banco de análise isolado obrigatório.')


def is_isolated_analysis_database():
    if connection.vendor == 'sqlite':
        return Path(connection.settings_dict['NAME']).name in (
            'comercializa_demo.sqlite3', 'comercializa_analise.sqlite3',
        )
    if connection.vendor == 'postgresql' and getattr(settings, 'ANALYSIS_POSTGRES_ENABLED', False):
        return connection.settings_dict['NAME'] == 'comercializa_analise'
    return False


def parse_history(raw):
    if len(raw) > 8_000_000:
        raise ValueError('XML excede 8 MB')
    root = ET.fromstring(raw.decode('utf-8-sig'), forbid_dtd=True, forbid_entities=True, forbid_external=True)
    if root.tag != 'comercializa_history' or root.get('origin') not in ('simulated', 'recorded') or root.get('version') != '1':
        raise ValueError('Formato histórico Comercializa v1 inválido; não é NF-e')
    validate_origin(root.get('origin') == 'simulated')
    if not re.fullmatch(r'[A-Za-z0-9_-]{8,80}', root.attrib['batch_id']):
        raise ValueError('Identificador do lote inválido')
    start, end = date.fromisoformat(root.attrib['start']), date.fromisoformat(root.attrib['end'])
    if start > end or end > timezone.localdate():
        raise ValueError('Intervalo inválido ou futuro')
    if root.find('products') is None or root.find('events') is None:
        raise ValueError('Catálogo ou eventos ausentes')
    return root, start, end


def validate_product(element, introduced, start, end):
    a = element.attrib
    valid_sku = re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,49}', a['sku'])
    if element.tag != 'product' or not valid_sku or not start <= introduced <= end:
        raise ValueError('Produto inválido ou repetido')
    if not a['name'] or len(a['name']) > 150 or len(a['category']) > 100:
        raise ValueError('Produto inválido ou repetido')


def create_catalog(catalog, start, end, simulated):
    names = {name.casefold() for name in Product.objects.values_list('name', flat=True)}
    products, dates = {}, {}
    for element in catalog:
        a = element.attrib
        sku, introduced = a['sku'], date.fromisoformat(a['introduced'])
        validate_product(element, introduced, start, end)
        if Product.objects.filter(sku__iexact=sku).exists() or a['name'].casefold() in names:
            raise ValueError(f'Produto já cadastrado: {sku} / {a["name"]}. Não é permitido sobrescrever.')
        category = None if a['category'] == 'Sem categoria' else Category.objects.get_or_create(name=a['category'])[0]
        cost, retail = money(a['purchase_price']), money(a['sale_price'])
        if retail < cost:
            raise ValueError('Preço de venda abaixo do custo de referência')
        expires = date.fromisoformat(a['expiration_date']) if a.get('expiration_date') else None
        product = Product.objects.create(
            name=a['name'], sku=sku, category=category, purchase_price=cost,
            sale_price=retail, stock=0, minimum_stock=qty(a['minimum_stock'], True),
            expiration_date=expires, perishable=bool(expires),
            description='Histórico sintético, não fiscal.' if simulated else '',
        )
        backdate(Product, product, timezone.make_aware(datetime.combine(introduced, time(0))))
        products[sku], dates[sku] = product, introduced
        # The existing XML contains distinct SKUs with the same display name.
        # Keep the pre-import name check and use the database for SKU collisions.
    return products, dates


def event_timestamp(element):
    if element.tag == 'expense':
        return timezone.make_aware(datetime.combine(date.fromisoformat(element.attrib['date']), time(12)))
    if element.tag in ('receipt', 'sale'):
        return moment(element.attrib['at'])
    raise ValueError('Evento não reconhecido')


def ordered_events(events, start, end):
    ordered = []
    for element in events:
        ts = event_timestamp(element)
        if not start <= timezone.localtime(ts).date() <= end:
            raise ValueError('Evento fora do intervalo')
        ordered.append((ts, 0 if element.tag == 'receipt' else 1, element))
    return sorted(ordered, key=lambda item: (item[0], item[1]))


def import_receipt(a, ts, products, dates, simulated):
    p = products[a['sku']]
    q, cost = qty(a['quantity']), money(a['unit_cost'])
    if timezone.localtime(ts).date() < dates[p.sku] or cost > p.sale_price:
        raise ValueError('Recebimento inválido')
    movement = StockMovement.objects.create(
        product=p, delta=q, stock_before=p.stock, stock_after=p.stock+q,
        reason=StockMovement.Reason.ADJUSTMENT, justification=StockMovement.Justification.RECEIPT,
        unit_cost=cost, note='Recebimento simulado (XML)' if simulated else 'Recebimento importado (XML)',
    )
    backdate(StockMovement, movement, ts)
    lot = StockLot.objects.create(product=p, received_quantity=q, quantity=q, unit_cost=cost, receipt_movement=movement, expiration_date=p.expiration_date)
    backdate(StockLot, lot, ts)
    p.stock += q
    p.purchase_price = cost
    p.save(update_fields=['stock', 'purchase_price'])


def sale_lines(element, day, products, dates):
    lines, seen, gross = [], set(), Decimal('0')
    for line in element:
        if line.tag != 'item':
            raise ValueError('Item inválido')
        a = line.attrib
        p, q, price = products[a['sku']], qty(a['quantity']), money(a['unit_price'])
        if p.sku in seen or day < dates[p.sku] or q > p.stock:
            raise ValueError('Venda com estoque insuficiente, data inválida ou duplicação')
        seen.add(p.sku)
        lines.append((p, q, price))
        gross += q*price
    return lines, gross


def allocate_lots(p, q, day):
    left, cost, allocations = q, Decimal('0'), []
    for lot in sorted(p.lots.filter(quantity__gt=0), key=lambda l: (l.expiration_date or date.max, l.created_at, l.pk)):
        if lot.expiration_date and lot.expiration_date < day:
            continue
        take = min(left, lot.quantity)
        lot.quantity -= take
        lot.save(update_fields=['quantity'])
        cost += take*lot.unit_cost
        allocations.append((lot, take))
        left -= take
        if not left:
            break
    if left:
        raise ValueError('Lote válido insuficiente')
    return cost, allocations


def save_sale_line(sale, p, q, price, ts, simulated):
    cost, allocations = allocate_lots(p, q, timezone.localtime(ts).date())
    SaleItem.objects.create(sale=sale, product=p, quantity=q, unit_price=price, cost_total=cost)
    movement = StockMovement.objects.create(
        product=p, sale=sale, delta=-q, stock_before=p.stock, stock_after=p.stock-q,
        reason=StockMovement.Reason.SALE, note=f'Venda {"simulada" if simulated else "importada"} #{sale.pk}',
    )
    backdate(StockMovement, movement, ts)
    StockLotAllocation.objects.bulk_create([StockLotAllocation(movement=movement, lot=lot, quantity=value) for lot, value in allocations])
    p.stock -= q
    p.save(update_fields=['stock'])


def import_sale(element, ts, products, dates, simulated):
    channel, discount = element.attrib['channel'], money(element.attrib['discount'])
    if channel not in ('atacado', 'varejo'):
        raise ValueError('Canal inválido')
    lines, gross = sale_lines(element, timezone.localtime(ts).date(), products, dates)
    if not lines or discount > gross:
        raise ValueError('Venda inválida')
    sale = Sale.objects.create(channel=channel, is_simulated=simulated, discount=discount)
    backdate(Sale, sale, ts)
    for p, q, price in lines:
        save_sale_line(sale, p, q, price, ts, simulated)
    return gross-discount


def import_expense(a, day, simulated):
    if len(a['description']) > (189 if simulated else 200):
        raise ValueError('Descrição financeira excede o limite')
    if a['category'] not in FinancialEntry.Category.values:
        raise ValueError('Categoria financeira inválida')
    FinancialEntry.objects.create(kind=FinancialEntry.Kind.EXPENSE, category=a['category'], description=('[Simulado] ' if simulated else '')+a['description'], amount=money(a['amount']), entry_date=day)


def import_events(events, products, dates, simulated):
    counts = {'sales': 0, 'receipts': 0, 'expenses': 0}
    revenue = Decimal('0')
    for ts, _, element in events:
        if element.tag == 'receipt':
            import_receipt(element.attrib, ts, products, dates, simulated)
            counts['receipts'] += 1
        elif element.tag == 'sale':
            revenue += import_sale(element, ts, products, dates, simulated)
            counts['sales'] += 1
        else:
            import_expense(element.attrib, timezone.localtime(ts).date(), simulated)
            counts['expenses'] += 1
    return {**counts, 'revenue': str(revenue)}


def verify_balances(products):
    for p in products.values():
        if p.stock != sum(p.lots.values_list('quantity', flat=True)):
            raise ValueError('Saldo por lote divergente')


def import_history(raw, *, apply=False):
    root, start, end = parse_history(raw)
    origin, batch_id = root.attrib['origin'], root.attrib['batch_id']
    simulated = origin == 'simulated'
    events = ordered_events(root.find('events'), start, end)
    with transaction.atomic():
        if simulated and any(model.objects.exists() for model in (Product, Sale, StockMovement, StockLot, FinancialEntry)):
            raise ValueError('A base de análise já contém registros; use uma nova base isolada.')
        HistoricalImport.objects.create(batch_id=batch_id, sha256=hashlib.sha256(raw).hexdigest(), origin=origin)
        products, dates = create_catalog(root.find('products'), start, end, simulated)
        result = import_events(events, products, dates, simulated)
        verify_balances(products)
        if not apply:
            transaction.set_rollback(True)
    return {'batch_id': batch_id, 'origin': origin, 'products': len(products), **result, 'applied': apply}
