from pathlib import Path
import hashlib
import json
import pandas as pd
import pytest
from sklearn.dummy import DummyClassifier
from backend.app import FEATURES
from backend.quality import evaluate,enforce

ROOT=Path(__file__).resolve().parents[1]

def test_exported_model_meets_predictive_requirements(application):
    """Carrega o MESMO objeto da API e mede o holdout fora do treinamento."""
    meta=application.extensions['model_metadata']
    path=ROOT/'data/reference/holdout.csv'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['holdout_sha256']
    frame=pd.read_csv(path)
    assert list(frame.columns)==FEATURES+['atrasou']
    acceptance=json.loads((ROOT/'artifacts/acceptance.json').read_text(encoding='utf-8'))
    metrics=evaluate(application.extensions['prediction_model'],frame[FEATURES],frame.atrasou)
    print('\nMétricas do artefato servido:',metrics)
    print('Mínimos congelados:',acceptance['metrics_minimum'])
    enforce(metrics,acceptance['metrics_minimum'])

def test_quality_gate_rejects_majority_only_replacement():
    frame=pd.read_csv(ROOT/'data/reference/holdout.csv')
    bad=DummyClassifier(strategy='constant',constant=0).fit(frame[FEATURES],frame.atrasou)
    metrics=evaluate(bad,frame[FEATURES],frame.atrasou)
    minimum=json.loads((ROOT/'artifacts/acceptance.json').read_text(encoding='utf-8'))['metrics_minimum']
    with pytest.raises(AssertionError,match='abaixo do mínimo'):
        enforce(metrics,minimum)
