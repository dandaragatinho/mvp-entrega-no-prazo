from pathlib import Path
import json
import os
import sys
import nbformat
from nbclient import NotebookClient

ROOT=Path(__file__).resolve().parents[1]
work=ROOT/'build/notebook_run'
work.mkdir(parents=True,exist_ok=True)
kernels=ROOT/'build/jupyter/kernels/entrega-mvp'
kernels.mkdir(parents=True,exist_ok=True)
(kernels/'kernel.json').write_text(json.dumps({'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],
    'display_name':'Entrega MVP','language':'python'}),encoding='utf-8')
os.environ['JUPYTER_PATH']=str(ROOT/'build/jupyter')
path=ROOT/'notebooks/Entrega_no_Prazo.ipynb'
nb=nbformat.read(path,as_version=4)
client=NotebookClient(nb,timeout=1200,kernel_name='entrega-mvp',resources={'metadata':{'path':str(work)}})
print('Executando notebook do início ao fim em diretório independente...',flush=True)
client.execute()
nbformat.write(nb,path)
errors=[o for c in nb.cells if c.cell_type=='code' for o in c.outputs if o.output_type=='error']
assert not errors,errors
print('Notebook executado sem erros; saídas preservadas.',flush=True)
