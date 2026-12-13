from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from download_data import download
from ml.experiment import run_experiment

if __name__=='__main__':
    download()
    run_experiment(ROOT/'data/raw')
