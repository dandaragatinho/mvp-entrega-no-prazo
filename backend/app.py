from pathlib import Path
import hashlib
import json
import math

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException
import joblib
import pandas as pd
import sklearn

ROOT=Path(__file__).resolve().parents[1]
UF=set('AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split())
FEATURES=['uf_origem','uf_destino','valor_produto','valor_frete','prazo_dias','dia_semana']


def validate(payload):
    """Valida o contrato antes de montar a linha de inferência."""
    if not isinstance(payload,dict):
        raise ValueError('Envie um objeto JSON com os seis campos do pedido.')
    if set(payload)!=set(FEATURES):
        raise ValueError('Informe exatamente: '+', '.join(FEATURES)+'.')
    row=dict(payload)
    for name in ['uf_origem','uf_destino']:
        if not isinstance(row[name],str) or row[name] not in UF:
            raise ValueError(f'{name}: selecione uma UF brasileira válida.')
    bounds={'valor_produto':(.01,50000),'valor_frete':(0,10000),
            'prazo_dias':(1,120),'dia_semana':(0,6)}
    for name,(low,high) in bounds.items():
        value=row[name]
        if (isinstance(value,bool) or not isinstance(value,(int,float))
            or not math.isfinite(value) or not low<=value<=high):
            raise ValueError(f'{name}: informe um número entre {low} e {high}.')
        if name in ['prazo_dias','dia_semana'] and not float(value).is_integer():
            raise ValueError(f'{name}: informe um número inteiro.')
    return row


def load_artifact():
    """Só carrega o artefato local distribuído; nenhum upload é aceito."""
    path=ROOT/'artifacts/model.joblib'
    meta=json.loads((ROOT/'artifacts/metadata.json').read_text(encoding='utf-8'))
    if hashlib.sha256(path.read_bytes()).hexdigest()!=meta['model_sha256']:
        raise RuntimeError('Artefato alterado; verifique a distribuição do projeto.')
    if sklearn.__version__!=meta['sklearn']:
        raise RuntimeError('Versão incompatível de scikit-learn; instale requirements.txt.')
    return joblib.load(path),meta


def create_app():
    app=Flask(__name__,static_folder=str(ROOT/'frontend'),static_url_path='/static')
    app.config.update(MAX_CONTENT_LENGTH=4096,TRUSTED_HOSTS=['localhost','127.0.0.1','[::1]'])
    model,meta=load_artifact()
    app.extensions['prediction_model']=model
    app.extensions['model_metadata']=meta

    @app.after_request
    def security(response):
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='no-referrer'
        response.headers['Cache-Control']='no-store'
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error='Requisição não atendida.',status=error.code),error.code

    @app.get('/')
    def index():
        return send_from_directory(ROOT/'frontend','index.html')

    @app.get('/health')
    def health():
        return jsonify(status='ok',model_loaded=True)

    @app.get('/api/examples')
    def examples():
        examples=json.loads((ROOT/'reports/exemplos_interface.json').read_text(encoding='utf-8'))
        return jsonify(examples=[{k:v for k,v in row.items() if k in FEATURES} for row in examples])

    @app.get('/api/model-info')
    def model_info():
        return jsonify(name=meta['name'],model=meta['model_class'],
                       metrics=meta['test_metrics'],scope=meta['scope'],
                       cv_f1=meta['best_cv_f1'])

    @app.get('/openapi.json')
    def openapi():
        return send_from_directory(ROOT/'docs','openapi.json')

    @app.post('/api/predict')
    def predict():
        origin=request.headers.get('Origin')
        if origin and origin!=request.host_url.rstrip('/'):
            return jsonify(error='Origem não permitida.'),403
        if not request.is_json:
            return jsonify(error='Use Content-Type: application/json.'),415
        try:
            row=validate(request.get_json())
        except ValueError as error:
            return jsonify(error=str(error)),422
        try:
            frame=pd.DataFrame([row],columns=FEATURES)
            label=int(app.extensions['prediction_model'].predict(frame)[0])
        except Exception:
            app.logger.error('Falha de inferência; nenhuma entrada foi registrada.')
            return jsonify(error='Não foi possível analisar. Tente novamente mais tarde.'),503
        return jsonify(classe=label,
            resultado='Possível atraso' if label else 'Sem sinal de atraso',
            mensagem=('Vale acompanhar o prazo e planejar uma margem para o recebimento.' if label
                      else 'As características se aproximam dos pedidos classificados como no prazo.'),
            aviso='Estimativa acadêmica baseada em pedidos históricos. Não é rastreamento nem garantia de entrega.')

    return app


if __name__=='__main__':
    create_app().run(host='127.0.0.1',port=5000,debug=False)
