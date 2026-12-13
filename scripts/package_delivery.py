"""Audita e empacota somente arquivos necessários; não inclui ambiente ou dados brutos."""
from pathlib import Path
import ast
import hashlib
import json
import re
import zipfile
import xml.etree.ElementTree as ET
import nbformat
import imageio_ffmpeg

ROOT=Path(__file__).resolve().parents[1]
meta=json.loads((ROOT/'artifacts/metadata.json').read_text(encoding='utf-8'))
initial=json.loads((ROOT/'reports/primeira_avaliacao_temporal.json').read_text(encoding='utf-8'))
assert initial['model_sha256']==meta['model_sha256'], 'O artefato mudou após a primeira avaliação.'
assert hashlib.sha256((ROOT/'artifacts/model.joblib').read_bytes()).hexdigest()==meta['model_sha256']
independent=ROOT/'build/notebook_run/saida_mvp/artifacts/metadata.json'
if independent.exists():
    other=json.loads(independent.read_text(encoding='utf-8'))
    assert other['model_sha256']==meta['model_sha256'], 'Notebook e API não produziram o mesmo artefato.'
path=ROOT/'notebooks/Entrega_no_Prazo.ipynb'
nb=nbformat.read(path,as_version=4)
nbformat.validate(nb)
assert all(c.get('execution_count') for c in nb.cells if c.cell_type=='code')
assert not [o for c in nb.cells if c.cell_type=='code' for o in c.outputs if o.output_type=='error']
# Suprime apenas caminhos locais pessoais das saídas textuais antes de publicar.
for c in nb.cells:
    for o in c.get('outputs',[]):
        if o.output_type=='stream':
            o.text=o.text.replace(str(ROOT),'{pasta_local_do_projeto}')
nbformat.write(nb,path)
for name in ['pytest.txt','pytest.xml','stress_temporal.txt']:
    p=ROOT/'reports'/name
    content=p.read_text(encoding='utf-8-sig')
    p.write_text(content.replace(str(ROOT),'{pasta_local_do_projeto}'),encoding='utf-8')
suite=ET.parse(ROOT/'reports/pytest.xml').getroot().find('testsuite')
assert suite.attrib['failures']=='0' and suite.attrib['errors']=='0'
video=ROOT/'video/demonstracao_mvp.mp4'
reader=imageio_ffmpeg.read_frames(str(video),pix_fmt='rgb24')
vmeta=next(reader)
assert 0<vmeta['duration']<=180,vmeta
count=0
for frame in reader:
    count+=1
assert count>=500,count
excluded={'.venv','.git','__pycache__','.pytest_cache','build','.ipynb_checkpoints'}
files=[]
for p in ROOT.rglob('*'):
    if not p.is_file():continue
    rel=p.relative_to(ROOT)
    if any(s in excluded for s in rel.parts) or rel.parts[:2] in [('data','raw'),('data','interim')]:continue
    if p.suffix=='.log' or p.name=='.env':continue
    if p.suffix=='.py':ast.parse(p.read_text(encoding='utf-8'))
    if p.suffix in ['.py','.md','.json','.js','.html','.yml','.txt']:
        text=p.read_text(encoding='utf-8-sig')
        assert not re.search(r'gh[pousr]_[A-Za-z0-9]{25,}|sk-[A-Za-z0-9]{30,}',text),f'Possível segredo: {rel}'
    files.append((p,rel))
checks={'tests_passed':int(suite.attrib['tests']),'notebook_executed_code_cells':sum(c.cell_type=='code' for c in nb.cells),
        'notebook_errors':0,'model_identical_to_first_evaluation':True,
        'notebook_reproduces_same_model':independent.exists(),'video_seconds':vmeta['duration'],
        'video_decoded_frames':count,'public_files':len(files),
        'repository':'https://github.com/dandaragatinho/mvp-entrega-no-prazo',
        'colab_execution_verified':(ROOT/'reports/VALIDACAO_COLAB.json').exists(),
        'pending':(['Envio oficial pelo estudante'] if (ROOT/'reports/VALIDACAO_COLAB.json').exists()
                   else ['Execução conferida no serviço remoto Colab','Envio oficial pelo estudante'])}
(ROOT/'reports/AUDITORIA_FINAL.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
destination=ROOT.parent/'MVP_ENTREGA_NO_PRAZO.zip'
with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
    for p,rel in files: archive.write(p,Path('MVP_ENTREGA_NO_PRAZO')/rel)
    if not any(rel.as_posix()=='reports/AUDITORIA_FINAL.json' for _,rel in files):
        archive.write(ROOT/'reports/AUDITORIA_FINAL.json','MVP_ENTREGA_NO_PRAZO/reports/AUDITORIA_FINAL.json')
print(json.dumps(checks,ensure_ascii=False,indent=2))
print('Pacote:',destination,'| bytes:',destination.stat().st_size)
