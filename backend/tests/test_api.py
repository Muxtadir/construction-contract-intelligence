from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    assert client.get('/health').json()['status'] == 'ok'

def test_demo_summary_is_project_scoped():
    assert client.get('/api/projects/bayview/summary').status_code == 200
    assert client.get('/api/projects/other/summary').status_code == 404

def test_rfi_approval_is_explicit():
    response = client.patch('/api/projects/bayview/rfis/RFI-001', json={'status': 'approved'})
    assert response.status_code == 200
    assert response.json()['rfi']['status'] == 'approved'

