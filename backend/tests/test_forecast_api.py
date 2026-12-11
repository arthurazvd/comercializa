from datetime import datetime
from decimal import Decimal
from django.utils import timezone
import pytest
from core.models import Product, Sale, SaleItem
from core.forecast import demand_forecast


@pytest.mark.django_db
def test_forecast_excludes_partial_month_and_canceled_sales():
    p=Product.objects.create(name='Previsão', purchase_price=Decimal('5'), sale_price=Decimal('10'),stock=2,minimum_stock=1)
    def ts(y,m,d=1): return timezone.make_aware(datetime(y,m,d,9))
    Product.objects.filter(pk=p.pk).update(created_at=ts(2026,1))
    for m in range(1,7):
        s=Sale.objects.create(); Sale.objects.filter(pk=s.pk).update(created_at=ts(2026,m))
        SaleItem.objects.create(sale=s,product=p,quantity=10 if m<6 else 3,unit_price=10,cost_total=50 if m<6 else 15)
    s=Sale.objects.create(canceled_at=ts(2026,5,3)); Sale.objects.filter(pk=s.pk).update(created_at=ts(2026,5,2))
    SaleItem.objects.create(sale=s,product=p,quantity=99,unit_price=10)
    data=demand_forecast(ts(2026,6,9).date()); r=data['products'][0]
    assert data['target_month']=='2026-07' and data['training_end']=='2026-05'
    assert r['last_month']==10 and r['forecast']==10 and r['current_sold']==3
    assert r['purchase']==16
