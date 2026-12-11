from datetime import date, datetime
from decimal import Decimal

import pytest
from django.utils import timezone

from core.forecast import demand_forecast
from core.models import Product, Sale, SaleItem, StockLot


def _timestamp(year, month, day=1):
    return timezone.make_aware(datetime(year, month, day, 9))


def _product(name, *, created, cost=5, price=10, stock=0, minimum=0, expiration=None):
    product = Product.objects.create(
        name=name, purchase_price=Decimal(cost), sale_price=Decimal(price),
        stock=stock, minimum_stock=minimum, expiration_date=expiration,
    )
    Product.objects.filter(pk=product.pk).update(created_at=created)
    return product


def _sale(product, year, month, quantity, price=10, day=1):
    sale = Sale.objects.create()
    Sale.objects.filter(pk=sale.pk).update(created_at=_timestamp(year, month, day))
    SaleItem.objects.create(sale=sale, product=product, quantity=quantity, unit_price=price)


@pytest.mark.django_db
def test_forecast_repeated_seasonality_and_historical_import():
    product = _product('Sazonal', created=_timestamp(2026, 12, 5), stock=1, minimum=2)
    _sale(product, 2025, 1, 12)
    _sale(product, 2026, 1, 24)
    _sale(product, 2026, 11, 8)
    result = demand_forecast(date(2026, 12, 9))
    row = result['products'][0]
    assert row['months'] == 23
    assert row['series'][0] == {'month': '2025-01', 'units': 12}
    assert row['seasonal_observations'] == 2
    assert row['seasonal_average'] == 18
    assert row['last_year_same_month'] == 24
    assert row['minimum'] == 2
    assert row['action'] == 'Comprar'
    assert row['purchase'] > 0
    assert result['recommended_count'] == 1


@pytest.mark.django_db
def test_forecast_short_history_low_turnover_and_expiration():
    product = _product(
        'Baixo giro', created=_timestamp(2026, 8, 15), stock=10,
        minimum=5, expiration=date(2027, 1, 15),
    )
    StockLot.objects.create(product=product, received_quantity=3, quantity=3, unit_cost=5)
    StockLot.objects.create(
        product=product, received_quantity=2, quantity=2, unit_cost=5,
        expiration_date=date(2027, 1, 31),
    )
    StockLot.objects.create(
        product=product, received_quantity=1, quantity=1, unit_cost=5,
        expiration_date=date(2027, 2, 1),
    )
    _sale(product, 2026, 10, 1)
    _product('Novo', created=_timestamp(2026, 12, 5))
    result = demand_forecast(date(2026, 12, 9))
    row = result['products'][0]
    assert result['limited_history'] == 1
    assert row['months'] == 3
    assert row['series'][0] == {'month': '2026-09', 'units': 0}
    assert row['mae'] is None and row['rmse'] is None and row['wape'] is None
    assert row['stock'] == 10 and row['usable_stock'] == 4
    assert row['minimum'] == 0 and row['purchase'] == 0
    assert row['action'] == 'Sem reposição sugerida'


@pytest.mark.django_db
def test_forecast_no_recent_sales_negative_margin_and_zero_wape():
    old = _timestamp(2025, 1)
    seasonal = _product('Sazonal sem giro', created=old)
    _sale(seasonal, 2026, 1, 12)
    _product('Sem vendas', created=old)
    loss = _product('Margem negativa', created=old, cost=15)
    _sale(loss, 2026, 11, 4)
    result = demand_forecast(date(2026, 12, 9))
    rows = {row['name']: row for row in result['products']}
    assert rows['Sazonal sem giro']['action'] == 'Reavaliar sazonalidade'
    assert rows['Sem vendas']['action'] == 'Reavaliar / sem giro recente'
    assert rows['Sem vendas']['wape'] is None
    assert all(candidate['wape'] is None for candidate in rows['Sem vendas']['candidates'])
    assert rows['Margem negativa']['unit_margin_before_discounts'] == -5
    assert rows['Margem negativa']['purchase'] == 0
    assert result['recommended_count'] == 0


@pytest.mark.django_db
def test_forecast_defaults_to_local_date(monkeypatch):
    monkeypatch.setattr(timezone, 'localdate', lambda: date(2026, 12, 9))
    result = demand_forecast()
    assert result['as_of'] == '2026-12-09'
    assert result['target_month'] == '2027-01'
    assert result['products'] == []
