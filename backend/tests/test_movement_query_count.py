"""Regressao: a listagem nao deve consultar lotes por movimentacao."""
import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from core.models import Product


@pytest.mark.django_db
def test_movement_list_reuses_prefetched_lots():
    client = APIClient()
    product = Product.objects.create(name="Teste de estoque", sku="PERF-MOV",
                                     sale_price=10, purchase_price=4, stock=0,
                                     minimum_stock=1)
    for _ in range(12):
        response = client.post('/api/stock-movements/', {
            'product': product.pk, 'delta': 1, 'note': 'Recebimento',
            'justification': 'recebimento', 'unit_cost': '4.00',
        }, format='json')
        assert response.status_code == 201, response.data
    with CaptureQueriesContext(connection) as queries:
        response = client.get('/api/stock-movements/')
        assert response.status_code == 200
        assert len(response.data) == 12
        assert all(len(item['lots']) == 1 for item in response.data)
    assert len(queries) <= 6, [query['sql'] for query in queries]
