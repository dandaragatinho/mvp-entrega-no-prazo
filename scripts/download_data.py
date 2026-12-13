"""Baixa somente a fonte pública; não utiliza credenciais do Kaggle."""
from pathlib import Path
import hashlib
import json
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce'
FILES = ['olist_orders_dataset.csv', 'olist_order_items_dataset.csv',
         'olist_customers_dataset.csv', 'olist_sellers_dataset.csv']

def download():
    target = ROOT/'data/raw'
    target.mkdir(parents=True, exist_ok=True)
    archive = target/'olist.zip'
    if not archive.exists():
        request = urllib.request.Request(URL, headers={'User-Agent': 'EntregaNoPrazo-Educational/1.0'})
        with urllib.request.urlopen(request, timeout=120) as response:
            archive.write_bytes(response.read())
    with zipfile.ZipFile(archive) as z:
        for name in FILES:
            (target/name).write_bytes(z.read(name))
    result = {'url': URL, 'sha256_zip': hashlib.sha256(archive.read_bytes()).hexdigest(),
              'arquivos': {name: hashlib.sha256((target/name).read_bytes()).hexdigest() for name in FILES}}
    (target/'proveniencia.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('Fonte Olist obtida:', {n:(target/n).stat().st_size for n in FILES}, flush=True)
    return result

if __name__ == '__main__':
    download()
