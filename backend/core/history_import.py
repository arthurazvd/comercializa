"""Importação transacional de histórico XML Comercializa v1."""
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree as ET
from django.conf import settings
import hashlib
import re
from django.db import transaction, connection
from django.utils import timezone
from core.models import Category, Product, Sale, SaleItem, StockMovement, StockLot, StockLotAllocation, FinancialEntry, HistoricalImport


def money(raw):
    v = Decimal(raw)
    if not v.is_finite() or v < 0 or v != v.quantize(Decimal('.01')) or v > Decimal('99999999.99'):
        raise ValueError('Valor monetário inválido')
    return v


def qty(raw, zero=False):
    v = int(raw)
    if not (int(not zero) <= v <= 100000):
        raise ValueError('Quantidade inválida')
    return v


def moment(raw):
    v = datetime.fromisoformat(raw)
    if v.tzinfo is None or v.utcoffset() is None:
        raise ValueError('Data deve incluir fuso horário')
    return v


def backdate(model, obj, ts):
    model.objects.filter(pk=obj.pk).update(created_at=ts)


def import_history(raw, *, apply=False):
    if len(raw) > 8_000_000:
        raise ValueError('XML excede 8 MB')
    decoded = raw.decode('utf-8-sig')
    if '<!DOCTYPE' in decoded.upper() or '<!ENTITY' in decoded.upper():
        raise ValueError('XML não permitido')
    root = ET.fromstring(decoded)
    if root.tag != 'comercializa_history' or root.get('origin') not in ('simulated','recorded') or root.get('version') != '1':
        raise ValueError('Formato histórico Comercializa v1 inválido; não é NF-e')
    simulated = root.get('origin') == 'simulated'
    if simulated != getattr(settings, 'DEMO_MODE', False):
        raise ValueError('Dados simulados exigem banco de análise isolado; dados registrados exigem banco regular.')
    if simulated and (connection.vendor != 'sqlite' or Path(connection.settings_dict['NAME']).name not in ('comercializa_demo.sqlite3','comercializa_analise.sqlite3')):
        raise ValueError('Banco de análise isolado obrigatório.')
    batch_id = root.attrib['batch_id']
    if not re.fullmatch(r'[A-Za-z0-9_-]{8,80}', batch_id):
        raise ValueError('Identificador do lote inválido')
    start, end = date.fromisoformat(root.attrib['start']), date.fromisoformat(root.attrib['end'])
    if start > end or end > timezone.localdate():
        raise ValueError('Intervalo inválido ou futuro')
    with transaction.atomic():
        if simulated and any(model.objects.exists() for model in (Product, Sale, StockMovement, StockLot, FinancialEntry)):
            raise ValueError('A base de análise já contém registros; use uma nova base isolada.')
        existing_names = {name.casefold() for name in Product.objects.values_list('name', flat=True)}
        HistoricalImport.objects.create(batch_id=batch_id, sha256=hashlib.sha256(raw).hexdigest(), origin=root.get('origin'))
        products = {}; dates = {}; n_sales = n_receipts = n_expenses = 0; revenue = Decimal('0')
        catalog = root.find('products'); events = root.find('events')
        if catalog is None or events is None:
            raise ValueError('Catálogo ou eventos ausentes')
        for e in catalog:
            a = e.attrib; sku = a['sku']; introduced = date.fromisoformat(a['introduced'])
            if e.tag != 'product' or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,49}', sku) or sku in products or not start <= introduced <= end or len(sku) > 50 or not a['name'] or len(a['name']) > 150 or len(a['category']) > 100:
                raise ValueError('Produto inválido ou repetido')
            if Product.objects.filter(sku__iexact=sku).exists() or a['name'].casefold() in existing_names:
                raise ValueError(f'Produto já cadastrado: {sku} / {a["name"]}. Não é permitido sobrescrever.')
            category = None if a['category']=='Sem categoria' else Category.objects.get_or_create(name=a['category'])[0]
            cost, retail = money(a['purchase_price']), money(a['sale_price'])
            if retail < cost:
                raise ValueError('Preço de venda abaixo do custo de referência')
            p = Product.objects.create(name=a['name'], sku=sku, category=category, purchase_price=cost, sale_price=retail, stock=0, minimum_stock=qty(a['minimum_stock'], True), expiration_date=date.fromisoformat(a['expiration_date']) if a.get('expiration_date') else None, perishable=bool(a.get('expiration_date')), description='Histórico sintético, não fiscal.' if simulated else '')
            backdate(Product,p,timezone.make_aware(datetime.combine(introduced,time(0))))
            products[sku]=p; dates[sku]=introduced
        ordered=[]
        for e in events:
            if e.tag=='expense':
                d=date.fromisoformat(e.attrib['date'])
                ts=timezone.make_aware(datetime.combine(d,time(12)))
            elif e.tag in ('receipt','sale'):
                ts=moment(e.attrib['at']); d=timezone.localtime(ts).date()
            else: raise ValueError('Evento não reconhecido')
            if not start <= d <= end: raise ValueError('Evento fora do intervalo')
            ordered.append((ts,0 if e.tag=='receipt' else 1,e))
        for ts,_,e in sorted(ordered,key=lambda v:(v[0],v[1])):
            a=e.attrib; d=timezone.localtime(ts).date()
            if e.tag=='receipt':
                p=products[a['sku']]; q=qty(a['quantity']); cost=money(a['unit_cost'])
                if d<dates[p.sku] or cost>p.sale_price: raise ValueError('Recebimento inválido')
                movement=StockMovement.objects.create(product=p,delta=q,stock_before=p.stock,stock_after=p.stock+q,reason=StockMovement.Reason.ADJUSTMENT,justification=StockMovement.Justification.RECEIPT,unit_cost=cost,note='Recebimento simulado (XML)' if simulated else 'Recebimento importado (XML)')
                backdate(StockMovement,movement,ts)
                lot=StockLot.objects.create(product=p,received_quantity=q,quantity=q,unit_cost=cost,receipt_movement=movement,expiration_date=p.expiration_date)
                backdate(StockLot,lot,ts)
                p.stock+=q; p.purchase_price=cost; p.save(update_fields=['stock','purchase_price']); n_receipts+=1
            elif e.tag=='sale':
                channel=a['channel']; discount=money(a['discount']); lines=[]; seen=set(); gross=Decimal('0')
                if channel not in ('atacado','varejo'): raise ValueError('Canal inválido')
                for line in e:
                    if line.tag!='item': raise ValueError('Item inválido')
                    l=line.attrib; p=products[l['sku']]; q=qty(l['quantity']); price=money(l['unit_price'])
                    if p.sku in seen or d<dates[p.sku] or q>p.stock: raise ValueError('Venda com estoque insuficiente, data inválida ou duplicação')
                    seen.add(p.sku); lines.append((p,q,price)); gross+=q*price
                if not lines or discount>gross: raise ValueError('Venda inválida')
                sale=Sale.objects.create(channel=channel,is_simulated=simulated,discount=discount); backdate(Sale,sale,ts)
                for p,q,price in lines:
                    left=q; cost=Decimal('0'); allocations=[]
                    for lot in sorted(p.lots.filter(quantity__gt=0), key=lambda l:(l.expiration_date or date.max,l.created_at,l.pk)):
                        if lot.expiration_date and lot.expiration_date<d: continue
                        take=min(left,lot.quantity); lot.quantity-=take; lot.save(update_fields=['quantity']); cost+=take*lot.unit_cost; allocations.append((lot,take)); left-=take
                        if not left: break
                    if left: raise ValueError('Lote válido insuficiente')
                    SaleItem.objects.create(sale=sale,product=p,quantity=q,unit_price=price,cost_total=cost)
                    movement=StockMovement.objects.create(product=p,sale=sale,delta=-q,stock_before=p.stock,stock_after=p.stock-q,reason=StockMovement.Reason.SALE,note=f'Venda {"simulada" if simulated else "importada"} #{sale.pk}')
                    backdate(StockMovement,movement,ts)
                    StockLotAllocation.objects.bulk_create([StockLotAllocation(movement=movement,lot=l,quantity=v) for l,v in allocations])
                    p.stock-=q; p.save(update_fields=['stock'])
                n_sales+=1; revenue+=gross-discount
            else:
                if len(a['description']) > (189 if simulated else 200): raise ValueError('Descrição financeira excede o limite')
                if a['category'] not in FinancialEntry.Category.values: raise ValueError('Categoria financeira inválida')
                FinancialEntry.objects.create(kind=FinancialEntry.Kind.EXPENSE,category=a['category'],description=('[Simulado] ' if simulated else '')+a['description'],amount=money(a['amount']),entry_date=d); n_expenses+=1
        for p in products.values():
            if p.stock!=sum(p.lots.values_list('quantity',flat=True)): raise ValueError('Saldo por lote divergente')
        if not apply: transaction.set_rollback(True)
    return {'batch_id':batch_id,'origin':root.get('origin'),'products':len(products),'sales':n_sales,'receipts':n_receipts,'expenses':n_expenses,'revenue':str(revenue),'applied':apply}
