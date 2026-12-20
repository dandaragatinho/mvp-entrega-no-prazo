import json
import pytest

def test_prediction_uses_loaded_artifact(client,application,payload):
    import pandas as pd
    from backend.app import FEATURES
    expected=int(application.extensions['prediction_model'].predict(pd.DataFrame([payload],columns=FEATURES))[0])
    response=client.post('/api/predict',json=payload)
    assert response.status_code==200
    assert response.json['classe']==expected
    assert response.json['resultado'] in ['Possível atraso','Sem sinal de atraso']
    assert 'garantia' in response.json['aviso']

@pytest.mark.parametrize('field,value',[
    ('uf_origem','XX'),('uf_destino','<script>'),('valor_produto',-10),
    ('valor_frete',-1),('prazo_dias',0),('prazo_dias',1.5),
    ('dia_semana',7),('dia_semana',True),('valor_produto','150'),
    ('valor_frete',None),('valor_produto',float('nan')),('valor_frete',float('inf'))])
def test_invalid_inputs_never_produce_prediction(client,payload,field,value):
    payload[field]=value
    response=client.post('/api/predict',data=json.dumps(payload),content_type='application/json')
    assert response.status_code==422
    assert 'classe' not in response.json

def test_missing_field(client,payload):
    payload.pop('dia_semana')
    assert client.post('/api/predict',json=payload).status_code==422

def test_unknown_field(client,payload):
    payload['order_delivered_customer_date']='2018-01-01'
    assert client.post('/api/predict',json=payload).status_code==422

def test_rejects_non_json(client):
    assert client.post('/api/predict',data='hello').status_code==415

def test_malformed_json(client):
    assert client.post('/api/predict',data='{',content_type='application/json').status_code==400

def test_cross_origin_rejected(client,payload):
    assert client.post('/api/predict',json=payload,headers={'Origin':'https://example.com'}).status_code==403

def test_body_size_limited(client):
    assert client.post('/api/predict',data=' '*5000,content_type='application/json').status_code==413

def test_security_headers_and_health(client):
    response=client.get('/health')
    assert response.json=={'status':'ok','model_loaded':True}
    assert "frame-ancestors 'none'" in response.headers['Content-Security-Policy']
    assert response.headers['X-Content-Type-Options']=='nosniff'
    assert response.headers['Cache-Control']=='no-store'

def test_unknown_route_is_json_without_traceback(client):
    response=client.get('/api/inexistente')
    assert response.status_code==404
    assert 'Traceback' not in response.get_data(as_text=True)

def test_inference_failure_does_not_fake_success(client,application,payload,monkeypatch):
    def fail(*args,**kwargs):
        raise RuntimeError('private internal exception')
    monkeypatch.setattr(application.extensions['prediction_model'],'predict',fail)
    response=client.post('/api/predict',json=payload)
    assert response.status_code==503
    assert 'private' not in response.get_data(as_text=True)
    assert 'classe' not in response.json

def test_frontend_and_examples_exist(client):
    assert client.get('/').status_code==200
    assert len(client.get('/api/examples').json['examples'])==2

def test_openapi_documents_actual_input_contract(client):
    from backend.app import FEATURES
    response=client.get('/openapi.json')
    assert response.status_code==200
    schema=response.json['paths']['/api/predict']['post']['requestBody']['content']['application/json']['schema']
    assert schema['additionalProperties'] is False
    assert set(schema['required'])==set(FEATURES)
    assert set(schema['properties'])==set(FEATURES)
