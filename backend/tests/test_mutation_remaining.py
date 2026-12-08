"""Regressões adicionais a partir dos sobreviventes da segunda execução."""
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from django.utils import timezone
from core import services
from core.models import Product, StockLot
from core.stock_lots import stock_snapshot, _consume_available_lots


def test_snapshot_ignores_legacy_expiry_when_all_stock_is_tracked():
    today = date(2026, 12, 8)
    lot = SimpleNamespace(quantity=2, expiration_date=today + timedelta(days=5), unit_cost=Decimal('2'))
    product = SimpleNamespace(stock=2, expiration_date=today - timedelta(days=2),
                              purchase_price=Decimal('3'), lots=SimpleNamespace(all=lambda: [lot]))
    result = stock_snapshot(product, today)
    assert result['nearest_expiration'] == today + timedelta(days=5)
    assert result['expired_units'] == 0
    assert result['available_stock'] == 2


def test_snapshot_undated_legacy_and_dated_lot():
    today = date(2026, 12, 8)
    lot = SimpleNamespace(quantity=1, expiration_date=today, unit_cost=Decimal('2'))
    product = SimpleNamespace(stock=2, expiration_date=None, purchase_price=Decimal('3'),
                              lots=SimpleNamespace(all=lambda: [lot]))
    assert stock_snapshot(product, today)['nearest_expiration'] == today


def test_consume_stops_after_fulfilling_quantity():
    class Lot:
        quantity = 1
        pk = 1
        objects = MagicMock()
    Lot.objects.filter.return_value.update.return_value = 1
    first = Lot()
    def lots():
        yield first
        pytest.fail('Nao deve consultar outro lote apos satisfazer a quantidade')
    assert _consume_available_lots(lots(), 1) == ([(first, 1)], 0)
    Lot.objects.filter.assert_called_once()


@pytest.mark.django_db
def test_dashboard_uses_fifteen_day_expiration_policy(monkeypatch):
    today = timezone.localdate()
    Product.objects.create(name='Janela de validade', stock=1, sale_price=Decimal('10'),
                           expiration_date=today + timedelta(days=16))
    original = services._product_recommendations
    seen = []
    def check(product, snapshot, velocity, sold_ids, reference, limit):
        seen.append((reference, limit))
        return original(product, snapshot, velocity, sold_ids, reference, limit)
    monkeypatch.setattr(services, '_product_recommendations', check)
    result = services.dashboard_data()
    assert seen == [(today, today + timedelta(days=15))]
    assert result['summary']['expiring_count'] == 0
    assert not any(r['type'] == 'validade' for r in result['recommendations'])


@pytest.mark.django_db
def test_zero_total_stock_with_residual_lot_does_not_trigger_expiration_alert():
    # Estado inconsistente defensivo: saldo agregado zerado, lote residual.
    today = timezone.localdate()
    p = Product.objects.create(name='Saldo zerado', stock=0, sale_price=Decimal('10'))
    StockLot.objects.create(product=p, quantity=1, received_quantity=1, expiration_date=today)
    p.refresh_from_db()
    assert p.stock == 0
    result = services.dashboard_data()
    assert result['summary']['expiring_count'] == 0
    assert not any(r['type'] == 'validade' for r in result['recommendations'])
