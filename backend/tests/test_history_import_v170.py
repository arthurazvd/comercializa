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


@pytest.mark.django_db
@pytest.mark.parametrize('old,new', [
    (b'version="1"', b'version="2"'),
    (b'TEST-2025-001', b'bad'),
    (b'end="2025-01-03"', b'end="2024-01-03"'),
    (b'end="2025-01-03"', b'end="2999-01-03"'),
    (b'sku="TEST-01"', b'sku="bad sku"'),
    (b'name="Produto de teste"', b'name=""'),
    (b'sale_price="10.00"', b'sale_price="1.00"'),
    (b'purchase_price="5.00"', b'purchase_price="NaN"'),
    (b'purchase_price="5.00"', b'purchase_price="100000000.00"'),
    (b'purchase_price="5.00"', b'purchase_price="1.001"'),
    (b'quantity="10"', b'quantity="0"'),
    (b'09:00:00-03:00', b'09:00:00'),
    (b'2025-01-01T09:00', b'2024-01-01T09:00'),
    (b'unit_cost="5.00"', b'unit_cost="11.00"'),
    (b'channel="varejo"', b'channel="unknown"'),
    (b'discount="0.00"', b'discount="21.00"'),
    (b'<item ', b'<unknown '),
    (b'category="frete"', b'category="unknown"'),
    (b'description="Frete de teste"', b'description="'+b'a'*201+b'"'),
    (b'introduced="2025-01-01"', b'introduced="2025-01-02"'),
    (b'<product sku=', b'<unknown sku='),
])
def test_invalid_xml_variants_are_atomic(settings, old, new):
    settings.REQUIRE_AUTH = False
    response = post(APIClient(), XML.replace(old, new), True)
    assert response.status_code == 400, response.data
    assert not Product.objects.exists()
    assert not HistoricalImport.objects.exists()


@pytest.mark.django_db
def test_missing_catalog_and_invalid_events(settings):
    settings.REQUIRE_AUTH = False
    client = APIClient()
    variants = [XML.replace(b'<events>', b'<other>').replace(b'</events>', b'</other>'),
                XML.replace(b'<receipt ', b'<other '),
                b'<!DOCTYPE comercializa_history [<!ENTITY x "a">]>' + XML]
    for raw in variants:
        assert post(client, raw, True).status_code == 400
        assert not Product.objects.exists()


@pytest.mark.django_db
def test_existing_product_and_expired_lot(settings):
    settings.REQUIRE_AUTH = False
    client = APIClient()
    Product.objects.create(name='Outro', sku='test-01', sale_price=10)
    assert post(client, apply=True).status_code == 400
    assert Product.objects.count() == 1
    Product.objects.all().delete()
    expired = XML.replace(b'introduced="2025-01-01"', b'introduced="2025-01-01" expiration_date="2025-01-01"')
    assert post(client, expired, True).status_code == 400
    assert not Product.objects.exists() and not HistoricalImport.objects.exists()


@pytest.mark.django_db
def test_import_permissions_and_file_validation(settings, django_user_model):
    settings.REQUIRE_AUTH = True
    client = APIClient()
    user = django_user_model.objects.create_user(username='regular')
    client.force_authenticate(user=user)
    assert post(client, apply=True).status_code == 403
    user.is_staff = True
    user.save(update_fields=['is_staff'])
    assert client.post('/api/history-import/', {}, format='multipart').status_code == 400
    assert post(client, apply=True).status_code == 201


@pytest.mark.django_db
def test_commands_preview_apply_and_error(settings, tmp_path):
    from io import StringIO
    from django.core.management import call_command, CommandError
    settings.REQUIRE_AUTH = False
    path = tmp_path / 'history.xml'
    path.write_bytes(XML)
    output = StringIO()
    call_command('importar_demo', str(path), stdout=output)
    assert not Product.objects.exists()
    call_command('importar_historico', str(path), apply=True, stdout=output)
    assert Product.objects.get().stock == 8
    assert 'revenue' in output.getvalue()
    with pytest.raises(CommandError):
        call_command('importar_historico', str(path), apply=True)
    with pytest.raises(CommandError):
        call_command('importar_historico', str(tmp_path/'missing.xml'))


def test_parse_size_and_simulated_database_guard(settings, monkeypatch):
    from types import SimpleNamespace
    from core import history_import
    with pytest.raises(ValueError, match='8 MB'):
        history_import.parse_history(b'x' * 8_000_001)
    settings.DEMO_MODE = True
    raw = XML.replace(b'origin="recorded"', b'origin="simulated"')
    monkeypatch.setattr(history_import, 'connection', SimpleNamespace(vendor='postgresql'))
    with pytest.raises(ValueError, match='Banco de análise'):
        history_import.parse_history(raw)
    monkeypatch.setattr(history_import, 'connection', SimpleNamespace(vendor='sqlite', settings_dict={'NAME':'comercializa_analise.sqlite3'}))
    assert history_import.parse_history(raw)[0].get('origin') == 'simulated'


@pytest.mark.parametrize('vendor,name,enabled,expected', [
    ('postgresql', 'comercializa_analise', True, True),
    ('postgresql', 'comercializa_analise', False, False),
    ('postgresql', 'neondb', True, False),
    ('sqlite', '/tmp/comercializa_analise.sqlite3', False, True),
    ('sqlite', '/tmp/comercializa_demo.sqlite3', False, True),
    ('sqlite', '/tmp/db.sqlite3', False, False),
    ('mysql', 'comercializa_analise', True, False),
])
def test_isolated_analysis_database_matrix(settings, monkeypatch, vendor, name, enabled, expected):
    from types import SimpleNamespace
    from core import history_import
    settings.ANALYSIS_POSTGRES_ENABLED = enabled
    monkeypatch.setattr(history_import, 'connection', SimpleNamespace(vendor=vendor, settings_dict={'NAME':name}))
    assert history_import.is_isolated_analysis_database() is expected


@pytest.mark.django_db
def test_simulated_import_keeps_origin_and_rejects_nonempty_base(settings, monkeypatch):
    from core import history_import
    settings.REQUIRE_AUTH = False
    settings.DEMO_MODE = True
    monkeypatch.setattr(history_import, 'is_isolated_analysis_database', lambda: True)
    raw = XML.replace(b'origin="recorded"', b'origin="simulated"')
    client = APIClient()
    assert post(client, XML, True).status_code == 400
    assert post(client, raw).status_code == 200
    assert not Product.objects.exists()
    assert post(client, raw, True).status_code == 201
    assert Sale.objects.get().is_simulated is True
    assert HistoricalImport.objects.get().origin == 'simulated'
    assert FinancialEntry.objects.get().description.startswith('[Simulado] ')
    assert post(client, raw.replace(b'TEST-2025-001', b'TEST-2025-002'), True).status_code == 400
    assert Sale.objects.count() == 1
