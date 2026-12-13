"""Teste adicional: aplicação futura. A reprovação atual é documentada, não ocultada."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from download_data import download
from ml.experiment import prepare_data,FEATURES
from backend.app import load_artifact
from backend.quality import evaluate,enforce
import json

if __name__=='__main__':
    download()
    frame=prepare_data(ROOT/'data/raw')
    model,meta=load_artifact()
    later=frame[frame.order_purchase_timestamp.ge(meta['cutoff'])]
    metrics=evaluate(model,later[FEATURES],later.atrasou)
    print('Stress test temporal:',metrics,flush=True)
    minimum=json.loads((ROOT/'artifacts/acceptance.json').read_text(encoding='utf-8'))['metrics_minimum']
    enforce(metrics,minimum)
