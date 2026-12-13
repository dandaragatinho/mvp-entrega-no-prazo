"""Verificação objetiva da qualidade preditiva do artefato publicado."""
from sklearn.metrics import balanced_accuracy_score, f1_score, recall_score

def evaluate(model, features, labels):
    pred=model.predict(features)
    return {'f1':float(f1_score(labels,pred,zero_division=0)),
            'recall':float(recall_score(labels,pred,zero_division=0)),
            'balanced_accuracy':float(balanced_accuracy_score(labels,pred))}

def enforce(metrics, minimum):
    for name,limit in minimum.items():
        assert metrics[name]>=limit, f'{name}={metrics[name]:.4f} abaixo do mínimo {limit:.4f}'
