from unittest.mock import patch
import psycopg
from app.main import app


def test_liveness():
    assert app.test_client().get('/healthz').status_code == 200


def test_tickets_success():
    with patch('app.main.list_tickets', return_value=[(1,'demo','Medium')]):
        response=app.test_client().get('/api/tickets')
        assert response.status_code == 200
        assert response.json['tickets'][0]['title'] == 'demo'


def test_tickets_dependency_failure_is_observable():
    with patch('app.main.list_tickets', side_effect=psycopg.OperationalError('private details')):
        response=app.test_client().get('/api/tickets')
        assert response.status_code == 503
        assert response.json['error'] == 'database_unavailable'
        assert 'private details' not in response.get_data(as_text=True)
        assert app.test_client().get('/healthz').status_code == 200
        assert 'helpdesk_requests_total{status="503"}' in app.test_client().get('/metrics').get_data(as_text=True)


def test_readiness_failure():
    with patch('app.main.connect', side_effect=psycopg.OperationalError('offline')):
        assert app.test_client().get('/ready').status_code == 503
