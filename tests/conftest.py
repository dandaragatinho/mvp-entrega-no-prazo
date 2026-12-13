import pytest
from backend.app import create_app

@pytest.fixture(scope='session')
def application():
    app=create_app()
    app.config['TESTING']=True
    return app

@pytest.fixture
def client(application):
    return application.test_client()

@pytest.fixture
def payload():
    return {'uf_origem':'SP','uf_destino':'CE','valor_produto':150.0,
            'valor_frete':25.0,'prazo_dias':12,'dia_semana':0}
