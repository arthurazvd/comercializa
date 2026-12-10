"""Integration tests to run with Django installed; no production access."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from core.models import Product, Sale, StockLot, HistoricalImport, FinancialEntry

XML = b'''<comercializa_history version="1" origin="recorded" batch_id="TEST-2025-001" start="2025-01-01" end="2025-01-03">
<products><product sku="TEST-01" name="Produto de teste" category="Teste" purchase_price="5.00" sale_price="10.00" minimum_stock="0" introduced="2025-01-01"/></products><events>
<receipt at="2025-01-01T09:00:00-03:00" sku="TEST-01" quantity="10" unit_cost="5.00"/>
<sale at="2025-01-02T09:15:00-03:00" channel="varejo" discount="0.00"><item sku="TEST-01" quantity="2" unit_price="10.00"/></sale>
<expense date="2025-01-03" category="frete" description="Frete de teste" amount="3.00"/>
</events></comercializa_history>'''

def post(client, raw=XML, apply=False):
    return client.post('/api/history-import/', {'file':SimpleUploadedFile('history.xml',raw,content_type='application/xml'),'apply':str(apply).lower()}, format='multipart')

@pytest.mark.django_db
def test_preview_apply_and_duplicate(settings):
    settings.REQUIRE_AUTH=False
    client=APIClient()
    assert post(client).status_code==200
    assert not Product.objects.exists() and not HistoricalImport.objects.exists()
    result=post(client,apply=True)
    assert result.status_code==201, result.data
    assert Product.objects.get().stock==8
    assert StockLot.objects.get().quantity==8
    assert Sale.objects.get().items.get().cost_total==10
    assert FinancialEntry.objects.get().amount==3
    assert post(client,apply=True).status_code==409
    assert Sale.objects.count()==1

@pytest.mark.django_db
def test_invalid_stock_rolls_back_and_simulation_blocked(settings):
    settings.REQUIRE_AUTH=False
    client=APIClient()
    assert post(client,XML.replace(b'quantity="2"',b'quantity="20"'),True).status_code==400
    assert not Product.objects.exists() and not HistoricalImport.objects.exists()
    assert post(client,XML.replace(b'origin="recorded"',b'origin="simulated"'),True).status_code==400
    assert not Sale.objects.exists()
