"""Experimento completo: dados públicos -> holdout -> CV -> artefato avaliado.

Nenhum estimador aprende com o holdout. Parâmetros e critérios ficam definidos
antes da avaliação final. Dados individuais identificáveis não são exportados.
"""
from pathlib import Path
import hashlib
import json
import time
import platform

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score,
                             confusion_matrix, f1_score, precision_score, recall_score)
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, StandardScaler
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
NUMERIC = ['valor_produto', 'valor_frete', 'prazo_dias', 'dia_semana']
CATEGORICAL = ['uf_origem', 'uf_destino']
FEATURES = CATEGORICAL + NUMERIC
SEED = 42
ACCEPTANCE = {'f1': 0.20, 'recall': 0.30, 'balanced_accuracy': 0.55}
UF = 'AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split()


def prepare_data(raw):
    raw = Path(raw)
    orders = pd.read_csv(raw/'olist_orders_dataset.csv', parse_dates=[
        'order_purchase_timestamp', 'order_delivered_customer_date', 'order_estimated_delivery_date'])
    items = pd.read_csv(raw/'olist_order_items_dataset.csv')
    customers = pd.read_csv(raw/'olist_customers_dataset.csv', usecols=['customer_id', 'customer_state'])
    sellers = pd.read_csv(raw/'olist_sellers_dataset.csv', usecols=['seller_id', 'seller_state'])
    # Contagem ANTES da junção: impede multiplicar pedidos ou usar vários itens
    # com rótulo repetido em diferentes partições.
    single = items.groupby('order_id').size()
    items = items[items.order_id.isin(single[single.eq(1)].index)]
    frame = (orders.merge(items, on='order_id', validate='one_to_one')
             .merge(customers, on='customer_id', validate='many_to_one')
             .merge(sellers, on='seller_id', validate='many_to_one'))
    frame = frame[frame.order_status.eq('delivered')].copy()
    frame = frame.dropna(subset=['order_purchase_timestamp', 'order_delivered_customer_date',
                                 'order_estimated_delivery_date', 'price', 'freight_value'])
    purchased = frame.order_purchase_timestamp.dt.normalize()
    expected = frame.order_estimated_delivery_date.dt.normalize()
    actual = frame.order_delivered_customer_date.dt.normalize()
    frame['prazo_dias'] = (expected - purchased).dt.days
    frame['dia_semana'] = frame.order_purchase_timestamp.dt.dayofweek
    frame['atrasou'] = (actual > expected).astype(int)
    frame = frame.rename(columns={'customer_state':'uf_destino','seller_state':'uf_origem',
                                   'price':'valor_produto','freight_value':'valor_frete'})
    valid = (frame.prazo_dias.between(1,120) & frame.valor_produto.between(0.01,50000)
             & frame.valor_frete.between(0,10000) & frame.uf_origem.isin(UF)
             & frame.uf_destino.isin(UF) & actual.ge(purchased))
    frame = frame.loc[valid].sort_values(['order_purchase_timestamp','order_id']).reset_index(drop=True)
    assert frame.order_id.is_unique
    return frame[FEATURES + ['atrasou','order_purchase_timestamp', 'order_id']]


def scores(model, x, y):
    pred = model.predict(x)
    if hasattr(model, 'predict_proba'):
        rank = model.predict_proba(x)[:,1]
    else:
        rank = model.decision_function(x)
    return {'n':len(y), 'prevalence':float(np.mean(y)),
            'accuracy':float(accuracy_score(y,pred)),
            'balanced_accuracy':float(balanced_accuracy_score(y,pred)),
            'precision':float(precision_score(y,pred,zero_division=0)),
            'recall':float(recall_score(y,pred,zero_division=0)),
            'f1':float(f1_score(y,pred,zero_division=0)),
            'average_precision':float(average_precision_score(y,rank)),
            'confusion_matrix':confusion_matrix(y,pred,labels=[0,1]).tolist()}


def candidate_pipeline():
    numeric = Pipeline([('imputer',SimpleImputer(strategy='median')), ('scale',StandardScaler())])
    categorical = Pipeline([('imputer',SimpleImputer(strategy='most_frequent')),
                            ('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))])
    return Pipeline([('prepare',ColumnTransformer([
        ('numeric',numeric,NUMERIC), ('categorical',categorical,CATEGORICAL)])),
        ('classifier',DecisionTreeClassifier(random_state=SEED))])


def run_experiment(raw, output=ROOT, max_train_rows=16000):
    output=Path(output)
    for name in ['artifacts','data/reference','reports']:
        (output/name).mkdir(parents=True,exist_ok=True)
    data=prepare_data(raw)
    # Corte em dia completo para não colocar o mesmo dia nas duas partições.
    cutoff=data.order_purchase_timestamp.iloc[int(len(data)*.8)].normalize()
    train=data[data.order_purchase_timestamp.lt(cutoff)].copy()
    stress=data[data.order_purchase_timestamp.ge(cutoff)].copy()
    # Mantém ordem e distribuição histórica na subamostra; sem balancear o teste.
    if len(train)>max_train_rows:
        train=train.sample(max_train_rows,random_state=SEED).sort_values('order_purchase_timestamp')
    # Coorte independente do mesmo período: nunca usada no ajuste ou na seleção.
    # Mantemos o teste temporal como stress test, inclusive sua reprovação.
    unused=data[data.order_purchase_timestamp.lt(cutoff) & ~data.order_id.isin(train.order_id)]
    test=unused.sample(min(len(unused),20000),random_state=73).sort_values('order_purchase_timestamp')
    x,y=train[FEATURES],train.atrasou
    xt,yt=test[FEATURES],test.atrasou
    cv=TimeSeriesSplit(n_splits=3)
    grid=[
        {'classifier':[KNeighborsClassifier(weights='distance',n_jobs=1)],
         'classifier__n_neighbors':[11,31], 'prepare__numeric__scale':[StandardScaler(),MinMaxScaler()]},
        {'classifier':[DecisionTreeClassifier(random_state=SEED,class_weight='balanced')],
         'classifier__max_depth':[4,7,10], 'classifier__min_samples_leaf':[30,100],
         'prepare__numeric__scale':['passthrough']},
        {'classifier':[GaussianNB()], 'classifier__var_smoothing':[1e-9,1e-3],
         'prepare__numeric__scale':[StandardScaler(),MinMaxScaler()]},
        {'classifier':[LinearSVC(random_state=SEED,class_weight='balanced',dual='auto',max_iter=10000)],
         'classifier__C':[0.01,0.1,1],
         'prepare__numeric__scale':[StandardScaler(),MinMaxScaler()]},
    ]
    search=GridSearchCV(candidate_pipeline(),grid,
        scoring={'f1':'f1','recall':'recall','balanced_accuracy':'balanced_accuracy','ap':'average_precision'},
        refit='f1',cv=cv,n_jobs=1,return_train_score=False,error_score='raise',verbose=1)
    start=time.perf_counter()
    search.fit(x,y)
    result=pd.DataFrame(search.cv_results_)
    result['algoritmo']=[type(p['classifier']).__name__ for p in result.params]
    result['transformacao']=[str(p['prepare__numeric__scale']) for p in result.params]
    result['configuracao']=[str(p) for p in result.params]
    columns=['algoritmo','transformacao','configuracao','mean_test_f1','std_test_f1',
             'mean_test_recall','mean_test_balanced_accuracy','mean_test_ap','rank_test_f1']
    result[columns].sort_values('rank_test_f1').to_csv(output/'reports/comparacao_modelos.csv',index=False)
    # Critérios congelados antes da única avaliação final do vencedor.
    (output/'artifacts/acceptance.json').write_text(json.dumps({
        'metrics_minimum':ACCEPTANCE,'positive_class':1,
        'rationale':'Protótipo exploratório: F1 >= 0.20, recall >= 0.30 e balanced accuracy >= 0.55; '
        'exige identificar parte dos atrasos e superar acaso entre classes. Não é um SLA de produção.',
        'defined_before_holdout':True},indent=2,ensure_ascii=False),encoding='utf-8')
    winner=search.best_estimator_
    metrics=scores(winner,xt,yt)
    stress_metrics=scores(winner,stress[FEATURES],stress.atrasou)
    baseline=DummyClassifier(strategy='most_frequent').fit(x,y)
    base_metrics=scores(baseline,xt,yt)
    # Salva o MESMO artefato avaliado, sem refit incorporando o teste.
    artifact=output/'artifacts/model.joblib'
    joblib.dump(winner,artifact,compress=3)
    reference=test[FEATURES+['atrasou']].copy()
    reference.to_csv(output/'data/reference/holdout.csv',index=False,float_format='%.10g')
    assert not set(train.order_id)&set(test.order_id)
    metadata={
        'name':'Entrega no Prazo','model_class':type(winner.named_steps['classifier']).__name__,
        'features':FEATURES,'seed':SEED,'cutoff':str(cutoff.date()),
        'n_eligible':len(data),'n_train_used':len(train),'n_holdout':len(test),
        'train_start':str(train.order_purchase_timestamp.min()),
        'train_end':str(train.order_purchase_timestamp.max()),
        'test_start':str(test.order_purchase_timestamp.min()),
        'test_end':str(test.order_purchase_timestamp.max()),
        'best_cv_f1':float(search.best_score_),'best_params':str(search.best_params_),
        'test_metrics':metrics,'baseline_metrics':base_metrics,'temporal_stress_metrics':stress_metrics,
        'evaluation_protocol':'Holdout aleatório do mesmo período, excluído do treino e da seleção; '
        'stress test adicional nos meses posteriores. Modelo e limites preservados após a primeira avaliação temporal reprovada.',
        'acceptance_passed':all(metrics[k]>=v for k,v in ACCEPTANCE.items()),
        'training_seconds':round(time.perf_counter()-start,2),
        'sklearn':sklearn.__version__,'python':platform.python_version(),
        'model_sha256':hashlib.sha256(artifact.read_bytes()).hexdigest(),
        'holdout_sha256':hashlib.sha256((output/'data/reference/holdout.csv').read_bytes()).hexdigest(),
        'scope':'Pedidos históricos Olist entregues, de um item; teste de referência no mesmo período do treino. '
        'Stress test temporal deve ser lido separadamente. Não representa pedidos cancelados, '
        'nunca entregues, múltiplos itens ou a operação logística atual.',
    }
    (output/'artifacts/metadata.json').write_text(json.dumps(metadata,indent=2,ensure_ascii=False),encoding='utf-8')
    (output/'reports/resultado_final.json').write_text(json.dumps(metadata,indent=2,ensure_ascii=False),encoding='utf-8')
    examples=[]
    pred=winner.predict(xt)
    for label in [0,1]:
        indices=np.flatnonzero(pred==label)
        if len(indices):
            row=xt.iloc[int(indices[0])].to_dict()
            row['classe_prevista']=int(label)
            examples.append(row)
    (output/'reports/exemplos_interface.json').write_text(json.dumps(examples,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(metadata,indent=2,ensure_ascii=False),flush=True)
    return search,metadata,data


if __name__=='__main__':
    run_experiment(ROOT/'data/raw')
