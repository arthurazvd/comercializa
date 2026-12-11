from collections import defaultdict
from datetime import date
from decimal import Decimal
from math import ceil

from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import Product, SaleItem
from .stock_lots import stock_snapshot
from .forecast_math import choose_forecast, planning_quantity, seasonal_reference


def shift_month(d, n):
    y, m = divmod(d.year * 12 + d.month - 1 + n, 12)
    return date(y, m + 1, 1)


def _load_history(start, today):
    items = SaleItem.objects.filter(
        sale__canceled_at__isnull=True,
        sale__created_at__date__gte=start,
        sale__created_at__date__lte=today,
    )
    gross = ExpressionWrapper(
        F('quantity') * F('unit_price'),
        output_field=DecimalField(max_digits=18, decimal_places=2),
    )
    rows = (
        items.annotate(month=TruncMonth('sale__created_at', tzinfo=timezone.get_current_timezone()))
        .values('product_id', 'month')
        .annotate(units=Sum('quantity'), gross=Sum(gross))
    )
    history = defaultdict(dict)
    for row in rows:
        history[row['product_id']][row['month'].date()] = (
            row['units'], row['gross'] or Decimal(0),
        )
    return history


def _complete_months(product, history, start, current):
    created = timezone.localtime(product.created_at).date()
    created_month = created.replace(day=1)
    first = created_month
    # Exclude an incomplete first month, without losing imported older sales.
    if created.day != 1:
        first = shift_month(first, 1)
    if history and min(history) < created_month:
        first = min(first, min(history))
    cursor = max(first, start)
    months = []
    while cursor < current:
        months.append(cursor)
        cursor = shift_month(cursor, 1)
    return months


def _usable_stock(product, target_end):
    # Only stock valid beyond the target month enters the purchase position.
    lots = list(product.lots.all())
    legacy = max(0, product.stock - sum(lot.quantity for lot in lots))
    usable = sum(
        lot.quantity for lot in lots
        if not lot.expiration_date or lot.expiration_date >= target_end
    )
    if not product.expiration_date or product.expiration_date >= target_end:
        usable += legacy
    return usable


def _round_optional(value):
    return round(value, 2) if value is not None else None


def _format_candidate(candidate):
    return {
        **candidate,
        'prediction': round(candidate['prediction'], 2),
        'mae': round(candidate['mae'], 2),
        'rmse': round(candidate['rmse'], 2),
        'wape': _round_optional(candidate['wape']),
    }


def _model_details(months, history, current, target):
    values = [history.get(month, (0, 0))[0] for month in months]
    model = choose_forecast(values)
    current_prediction = model['prediction']
    prediction = model.get('next_prediction', current_prediction)
    reference = seasonal_reference(list(zip(months, values)), target)
    # A single previous observation is context, not proof of recurrence.
    if reference['average'] is not None:
        prediction = (prediction + reference['average']) / 2
    return {
        'months': len(values),
        'last_month': values[-1],
        'series': [{'month': m.isoformat()[:7], 'units': v} for m, v in zip(months, values)],
        'method': model['method'],
        'forecast': prediction,
        'mae': _round_optional(model['mae']),
        'rmse': _round_optional(model['rmse']),
        'wape': _round_optional(model['wape']),
        'folds': model['folds'],
        'candidates': [_format_candidate(candidate) for candidate in model['candidates']],
        'current_sold': history.get(current, (0, 0))[0],
        'current_month': current.isoformat()[:7],
        'current_prediction': current_prediction,
        'last_year_same_month': reference['last_year'],
        'seasonal_observations': reference['observations'],
        'seasonal_average': reference['average'],
    }


def _recent_sales(history, months):
    recent = [history.get(month, (0, Decimal(0))) for month in months[-3:]]
    return sum(value[0] for value in recent), sum(value[1] for value in recent)


def _recommendation_action(quantity, last_year, usable, recent_units):
    if quantity:
        return 'Comprar'
    if last_year and last_year > usable:
        return 'Reavaliar sazonalidade'
    if recent_units:
        return 'Sem reposição sugerida'
    return 'Reavaliar / sem giro recente'


def _purchase_details(product, history, months, today, target, forecast):
    available = stock_snapshot(product, today)['available_stock']
    usable = _usable_stock(product, shift_month(target, 1))
    recent_units, recent_gross = _recent_sales(history, months)
    unit_price = recent_gross / recent_units if recent_units else product.sale_price
    margin = unit_price - product.purchase_price
    reserve = product.minimum_stock if recent_units >= 6 else 0
    quantity = 0
    # Avoid speculative purchases without recent demand or positive margin.
    if margin > 0 and recent_units:
        quantity = planning_quantity(
            forecast['current_prediction'], forecast['forecast'],
            forecast['current_sold'], usable, reserve,
        )
    contribution = margin * min(quantity, ceil(forecast['forecast'])) if quantity else Decimal(0)
    return {
        'stock': available,
        'usable_stock': usable,
        'minimum': reserve,
        'purchase': quantity,
        'purchase_cost': round(float(product.purchase_price * quantity), 2),
        'unit_margin_before_discounts': round(float(margin), 2),
        'potential_gross_contribution': round(float(contribution), 2),
        'action': _recommendation_action(
            quantity, forecast['last_year_same_month'], usable, recent_units,
        ),
    }


def _product_forecast(product, history, months, today, current, target):
    forecast = _model_details(months, history, current, target)
    purchase = _purchase_details(product, history, months, today, target, forecast)
    forecast['forecast'] = round(forecast['forecast'], 2)
    forecast['current_prediction'] = round(forecast['current_prediction'], 2)
    return {
        'id': product.pk,
        'name': product.name,
        'sku': product.sku,
        **forecast,
        **purchase,
    }


def demand_forecast(today=None):
    today = today or timezone.localdate()
    current = today.replace(day=1)
    target = shift_month(current, 1)
    start = shift_month(current, -24)
    history = _load_history(start, today)
    result = []
    limited = 0
    for product in Product.objects.filter(active=True).prefetch_related('lots'):
        hist = history[product.pk]
        months = _complete_months(product, hist, start, current)
        if len(months) < 2:
            limited += 1
            continue
        result.append(_product_forecast(product, hist, months, today, current, target))
    result.sort(key=lambda row: (-row['potential_gross_contribution'], -row['purchase'], row['name']))
    return {
        'as_of': today.isoformat(),
        'target_month': target.isoformat()[:7],
        'training_end': shift_month(current, -1).isoformat()[:7],
        'limited_history': limited,
        'recommended_count': sum(row['purchase'] > 0 for row in result),
        'purchase_cost': round(sum(row['purchase_cost'] for row in result), 2),
        'products': result,
    }
