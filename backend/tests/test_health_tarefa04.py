import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
@pytest.mark.parametrize('path', ['/health', '/health/', '/api/health/'])
def test_health_publico(path, settings, monkeypatch):
    settings.REQUIRE_AUTH = True
    monkeypatch.setenv('RENDER_GIT_COMMIT', 'commit-teste')
    response = APIClient().get(path)
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}
    assert response['X-Comercializa-Revision'] == 'commit-teste'


def test_health_banco_indisponivel(monkeypatch):
    from django.db import DatabaseError
    from core.auth_views import connection

    def fail():
        raise DatabaseError('simulated')

    monkeypatch.setattr(connection, 'cursor', fail)
    response = APIClient().get('/health')
    assert response.status_code == 503
    assert response.json() == {'status': 'unavailable'}
