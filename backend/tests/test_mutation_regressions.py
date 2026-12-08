"""Regressões derivadas do relatório de mutação de 08/12/2026."""
from datetime import date, timedelta
from decimal import Decimal as D
from types import SimpleNamespace as NS
from unittest.mock import MagicMock
import pytest
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from core.services import (_restock_recommendation, _expiration_recommendations,
                           _product_recommendations, dashboard_data)
from core.stock_lots import stock_snapshot, _eligible_stock, _consume_available_lots, consume_lots
from core.models import Product, Sale, SaleItem, StockLot

DAY = date(2026, 12, 8)

def fake(stock=1, minimum=2, expiration=None, lots=()):
    return NS(id=42, name="Arroz", stock=stock, minimum_stock=minimum,
              expiration_date=expiration, purchase_price=D("3"),
              lots=NS(all=lambda: list(lots)))

def lot(q, offset, cost="2"):
    return NS(quantity=q, expiration_date=None if offset is None else DAY+timedelta(days=offset), unit_cost=D(cost))

@pytest.mark.parametrize("available,velocity,priority,qty", [
    (2, 1, "alta", 13), (2, .5, "média", 6), (0, 0, "alta", 4),
    (2, 0, "média", 2), (3, 1, None, None),
    (2, 2/3, "alta", 8), (2, .6, "média", 7),
])
def test_restock_contract(available, velocity, priority, qty):
    result = _restock_recommendation(fake(), {"available_stock": available}, velocity)
    if priority is None:
        assert result is None
    else:
        assert result == {"type":"reposição", "priority":priority, "product_id":42,
                          "product":"Arroz", "message":f"Repor aproximadamente {qty} unidade(s).",
                          "reason":"Estoque atual está no nível mínimo ou abaixo dele."}

@pytest.mark.parametrize("offset,priority", [(0,"alta"),(5,"alta"),(6,"média"),(15,"média")])
@pytest.mark.parametrize("tracked", [True, False])
def test_expiration_boundaries(offset, priority, tracked):
    expiry=DAY+timedelta(days=offset)
    p=fake(expiration=expiry if not tracked else None, lots=[lot(1,offset)] if tracked else [])
    assert _expiration_recommendations(p, stock_snapshot(p,DAY), DAY, DAY+timedelta(days=15)) == [
        {"type":"validade","priority":priority,"product_id":42,"product":"Arroz",
         "message":"Avaliar promoção ou desconto para acelerar a saída.",
         "reason":f"Produto vence em {offset} dia(s)."}]

def test_expired_contract():
    p=fake(expiration=DAY-timedelta(days=1))
    assert _expiration_recommendations(p,stock_snapshot(p,DAY),DAY,DAY+timedelta(days=15)) == [
        {"type":"vencido","priority":"alta","product_id":42,"product":"Arroz",
         "message":"Separar unidades vencidas; vender apenas o saldo válido.",
         "reason":"Validade já ultrapassada."}]

def test_ignore_empty_lot_and_stale_legacy_date():
    p=fake(expiration=DAY, lots=[lot(0,0),lot(1,6)])
    r=_expiration_recommendations(p,stock_snapshot(p,DAY),DAY,DAY+timedelta(days=15))
    assert r[0]["reason"]=="Produto vence em 6 dia(s)."

@pytest.mark.parametrize("stock,sold,expected", [(1,set(),True),(0,set(),False),(1,{42},False)])
def test_stagnant_contract(stock,sold,expected):
    p=fake(stock=stock,minimum=0)
    r=_product_recommendations(p,stock_snapshot(p,DAY),0,sold,DAY,DAY+timedelta(days=15))
    stagnant=[x for x in r if x["type"]=="baixa movimentação"]
    assert stagnant == ([{"type":"baixa movimentação","priority":"baixa","product_id":42,
        "product":"Arroz","message":"Reavaliar nova compra e considerar ação promocional.",
        "reason":"Nenhuma venda registrada nos últimos 30 dias."}] if expected else [])

def test_snapshot_mixed_dates_and_costs():
    p=fake(stock=12,expiration=DAY,lots=[lot(2,-1,"4"),lot(1,0),lot(3,15),lot(2,16),lot(1,None),lot(0,-5)])
    assert stock_snapshot(p,DAY)=={
        "inventory_value":D("31"),"expired_stock_value":D("8"),"available_stock":10,
        "expired_units":2,"expiring_units":7,"nearest_expiration":DAY-timedelta(days=1),"lot_count":5}

def test_snapshot_without_expiry():
    p=fake(stock=3,lots=[lot(1,None)])
    assert stock_snapshot(p,DAY)["nearest_expiration"] is None

def test_eligible_legacy_boundary_and_error():
    p=fake(expiration=DAY)
    assert _eligible_stock(p,[],1,DAY,True,1)==([],1)
    p.expiration_date=DAY-timedelta(days=1)
    with pytest.raises(ValidationError) as e:
        _eligible_stock(p,[],1,DAY,True,1)
    assert e.value.detail=={"items":"Estoque válido insuficiente para 'Arroz'."}

def test_concurrent_lot_update_error():
    # Use a real class with a mocked manager; type(l).objects is accessed by production.
    class FakeLot:
        quantity=1
        pk=1
        objects=MagicMock()
    FakeLot.objects.filter.return_value.update.return_value=0
    with pytest.raises(ValidationError) as e:
        _consume_available_lots([FakeLot()],1)
    assert e.value.detail=={"delta":"Lote alterado simultaneamente. Tente novamente."}

@pytest.mark.django_db
def test_fefo_and_insufficient_stock():
    today=timezone.localdate()
    p=Product.objects.create(name="FEFO",stock=2,sale_price=D("10"))
    undated=StockLot.objects.create(product=p,quantity=1,received_quantity=1)
    dated=StockLot.objects.create(product=p,quantity=1,received_quantity=1,expiration_date=today)
    assert [(l.pk,q) for l,q in consume_lots(p,1,sale_only=True)]==[(dated.pk,1)]
    # Separate fully tracked product: insufficient adjustment must not invent legacy units.
    p2=Product.objects.create(name="Sem saldo legado",stock=1,sale_price=D("10"))
    StockLot.objects.create(product=p2,quantity=1,received_quantity=1)
    with pytest.raises(ValidationError) as e:
        consume_lots(p2,2,sale_only=False)
    assert e.value.detail=={"delta":"Saldo disponível insuficiente."}

@pytest.mark.django_db
def test_dashboard_contract_and_limits():
    today=timezone.localdate()
    now=timezone.now()
    def product(name,stock=1,minimum=2,offset=None):
        return Product.objects.create(name=name,stock=stock,minimum_stock=minimum,sale_price=D("10"),
               expiration_date=None if offset is None else today+timedelta(days=offset))
    expired=[product(f"E{i:02}",offset=-i-1) for i in range(11)]
    expiring=[product(f"V{i:02}",offset=15-i) for i in range(11)]
    sold=[product(f"S{i:02}",stock=100,minimum=0) for i in range(6)]
    for i,p in enumerate(sold):
        sale=Sale.objects.create(discount=D("1"))
        SaleItem.objects.create(sale=sale,product=p,quantity=i+1,unit_price=D("10"))
        Sale.objects.filter(pk=sale.pk).update(created_at=now-timedelta(days=6))
    old=Sale.objects.create(discount=D("0"))
    SaleItem.objects.create(sale=old,product=sold[0],quantity=100,unit_price=D("10"))
    Sale.objects.filter(pk=old.pk).update(created_at=now-timedelta(days=30,hours=12))
    r=dashboard_data()
    assert r["summary"]["gross_revenue"]==D("210")
    assert r["summary"]["discounts"]==D("6")
    assert r["summary"]["revenue"]==D("204")
    assert r["summary"]["average_ticket"]==D("34")
    assert r["summary"]["sales_count"]==6
    assert r["summary"]["expired_count"]==11
    assert r["summary"]["expiring_count"]==11
    assert len(r["top_products"])==5
    assert r["daily_revenue"][0]=={"date":(today-timedelta(days=6)).isoformat(),"revenue":D("204")}
    def row(p):
        return {"id":p.pk,"name":p.name,"stock":p.stock,"expiration_date":p.expiration_date}
    assert r["expired"]==[row(p) for p in reversed(expired[1:])]
    assert r["expiring"]==[row(p) for p in reversed(expiring[1:])]
    assert len(r["low_stock"])==10
    assert r["low_stock"][0]=={"id":expired[0].pk,"name":expired[0].name,"stock":1,"available_stock":0,"minimum_stock":2}
    assert len(r["stagnant"])==10
    assert r["stagnant"][0]=={"id":expired[0].pk,"name":expired[0].name,"stock":1}

@pytest.mark.django_db
def test_dashboard_restock_velocity_and_priority_order():
    p=Product.objects.create(name="Z urgente",stock=2,minimum_stock=2,sale_price=D("10"))
    Product.objects.create(name="A médio",stock=2,minimum_stock=2,sale_price=D("10"))
    sale=Sale.objects.create()
    SaleItem.objects.create(sale=sale,product=p,quantity=20,unit_price=D("10"))
    r=dashboard_data()["recommendations"]
    restock=[x for x in r if x["type"]=="reposição"]
    assert [(x["product"],x["priority"],x["message"]) for x in restock]==[
        ("Z urgente","alta","Repor aproximadamente 8 unidade(s)."),
        ("A médio","média","Repor aproximadamente 2 unidade(s).")]

def test_expiration_no_dates_in_window():
    p=fake(expiration=DAY+timedelta(days=16))
    assert _expiration_recommendations(p,{"expired_units":0,"expiring_units":1},DAY,DAY+timedelta(days=15))==[]
