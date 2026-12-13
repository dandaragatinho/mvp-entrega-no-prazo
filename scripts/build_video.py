"""Vídeo legendado com capturas reais da UI e resultados verificados."""
from pathlib import Path
import json
import re
import textwrap
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ROOT=Path(__file__).resolve().parents[1]
FRAMES=ROOT/'video/source_frames'
OUT=ROOT/'video'
OUT.mkdir(exist_ok=True)
M=json.loads((ROOT/'artifacts/metadata.json').read_text(encoding='utf-8'))
tree=ET.parse(ROOT/'reports/pytest.xml')
suite=tree.getroot().find('testsuite')
assert int(suite.attrib['failures'])==0 and int(suite.attrib['errors'])==0
tests=int(suite.attrib['tests'])
W,H,FPS,DURATION=1280,720,6,90
FONT='C:/Windows/Fonts/segoeui.ttf'
BOLD='C:/Windows/Fonts/segoeuib.ttf'
fonts={size:ImageFont.truetype(FONT,size) for size in [16,18,20,22,28]}
head=ImageFont.truetype(BOLD,34)
brand=ImageFont.truetype(BOLD,16)
frames=sorted(FRAMES.glob('scene_*.jpg'),key=lambda p:(p.stem.split('_')[1],int(p.stem.split('_')[2])))
assert len(frames)==48
images={p.name:Image.open(p).convert('RGB') for p in frames}
images['inicio']=Image.open(FRAMES/'00_inicio.jpg').convert('RGB')
subtitles=[]

def paragraph(draw,text,xy,font,color,width=48,gap=10):
    x,y=xy
    for line in textwrap.wrap(text,width=width):
        draw.text((x,y),line,font=font,fill=color)
        y+=font.size+gap
    return y

def terminal():
    im=Image.new('RGB',(600,650),'#162932')
    d=ImageDraw.Draw(im)
    d.text((26,30),'RELATÓRIO REAL · PyTest',font=fonts[22],fill='#8ed7bc')
    lines=['python -m pytest -v -s','',f'{tests} testes aprovados','',
        'Artefato carregado pela API','avaliado no holdout de referência:','',
        f"F1: {M['test_metrics']['f1']:.4f} >= 0.2000",
        f"Recall: {M['test_metrics']['recall']:.4f} >= 0.3000",
        f"Balanced accuracy: {M['test_metrics']['balanced_accuracy']:.4f} >= 0.5500",'',
        'Substituto sempre pontual: REJEITADO','',
        'Também verificados:', 'JSON, campos, faixas e erros;',
        'origem, tamanho e cabeçalhos;', 'saída realmente produzida pelo modelo.']
    y=86
    for line in lines:
        d.text((26,y),line,font=fonts[18],fill='#eef6f1');y+=27
    return im

def results():
    im=Image.new('RGB',(600,650),'#ffffff')
    d=ImageDraw.Draw(im)
    d.text((28,30),'RESULTADOS MEDIDOS',font=fonts[22],fill='#087d72')
    hist=M['test_metrics']; later=M['temporal_stress_metrics']
    y=95
    for title,metrics in [('Holdout histórico independente',hist),('Meses posteriores: stress test',later)]:
        d.text((28,y),title,font=fonts[20],fill='#152e38');y+=48
        for name,key in [('F1 da classe atraso','f1'),('Precisão dos alertas','precision'),('Recall dos atrasos','recall')]:
            d.text((28,y),name,font=fonts[18],fill='#65777d')
            d.text((425,y),f'{metrics[key]:.3f}',font=fonts[22],fill='#152e38');y+=44
        y+=25
    paragraph(d,'O piso de F1 é atendido no histórico e reprovado nos meses posteriores.',(28,y+5),fonts[20],'#a75a27',43)
    return im

terminal_image=terminal(); result_image=results()
segments=[
    (0,10,'Uma compra. Um prazo. Uma estimativa.',
     'Entrega no Prazo é um MVP acadêmico que classifica possível atraso em compras online. Não consulta transportadoras nem garante a entrega.'),
    (10,20,'Dados disponíveis na compra',
     'Base pública Olist. Seis entradas: origem, destino, preço, frete, prazo em dias e dia da compra. A entrega real cria o alvo e nunca é uma entrada.'),
    (20,50,'Aplicação real, do formulário ao modelo',
     'O formulário envia JSON ao Flask. O backend valida os dados e carrega a pipeline salva. As duas respostas exibidas foram obtidas por chamadas reais à API.'),
    (50,65,'Qualidade verificada com PyTest',
     f'O teste usa o mesmo modelo da API e mede F1, recall e balanced accuracy. Um modelo que sempre prevê pontualidade é rejeitado. Os {tests} testes passaram.'),
    (65,80,'Limitação que precisa ficar clara',
     'Há muitos falsos alertas. O teste dos meses posteriores reprovou o piso de F1. O modelo e os limites foram preservados. Esta é uma demonstração acadêmica, sem validação para uso logístico real.'),
    (80,90,'Tudo organizado para reproduzir',
     'Notebook independente para Colab, quatro algoritmos comparados, modelo exportado, API, interface, testes e instruções no README. Revise os arquivos e os limites antes da apresentação.')]
for start,end,title,body in segments:
    subtitles.append((start,end,title+' '+body))

writer=imageio_ffmpeg.write_frames(str(OUT/'demonstracao_mvp.mp4'),(W,H),fps=FPS,
    codec='libx264',pix_fmt_in='rgb24',pix_fmt_out='yuv420p',quality=8,
    output_params=['-preset','veryfast','-threads','2','-movflags','+faststart'])
writer.send(None)
for frame_no in range(DURATION*FPS):
    t=frame_no/FPS
    start,end,title,body=next(s for s in segments if s[0]<=t<s[1])
    canvas=Image.new('RGB',(W,H),'#f1f5f0')
    if 50<=t<65:
        left=terminal_image
    elif 65<=t<80:
        left=result_image
    else:
        if 20<=t<50:
            index=min(len(frames)-1,int((t-20)/30*len(frames)))
            p=frames[index]
            source=images[p.name]
            scene=p.stem.split('_')[1]
            y=310 if scene in ['a','b','d'] else 835
        elif t>=80:
            source=images[frames[-1].name];y=835
        else:
            source=images['inicio'];y=int(min(1,t/20)*310)
        y=max(0,min(y,source.height-650))
        left=source.crop((0,y,source.width,y+650)).resize((600,650),Image.Resampling.LANCZOS)
    canvas.paste(left,(24,24))
    d=ImageDraw.Draw(canvas)
    d.text((665,36),'ENTREGA NO PRAZO / MVP',font=brand,fill='#087d72')
    y=paragraph(d,title,(665,106),head,'#152e38',25,10)
    paragraph(d,body,(665,y+30),fonts[22],'#465f65',43,10)
    d.text((665,620),'CAPTURAS REAIS · LEGENDAS INCORPORADAS',font=fonts[16],fill='#65777d')
    d.rectangle((24,696,W-24,700),fill='#dce5dc')
    d.rectangle((24,696,24+int((W-48)*t/DURATION),700),fill='#087d72')
    d.text((1170,663),f'{int(t)//60:02}:{int(t)%60:02} / 01:30',font=fonts[16],fill='#65777d')
    writer.send(canvas.tobytes())
    if frame_no in [0,25*FPS,55*FPS,70*FPS]:
        canvas.save(ROOT/f'reports/video_preview_{int(t):02}.jpg',quality=90)
writer.close()
def stamp(s):return f'{s//3600:02}:{s//60%60:02}:{s%60:02},000'
(OUT/'legendas.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{text}' for i,(a,b,text) in enumerate(subtitles)),encoding='utf-8')
(OUT/'PROVENIENCIA.md').write_text('''# Demonstração audiovisual

Duração: 90 segundos. Codec H.264, 1280x720, sem trilha de voz pessoal; legendas incorporadas e SRT adicional. Capturas reais da interface no navegador, com interação e chamadas efetivas à API. A sequência foi editada para legibilidade, com enquadramento e apresentação de resultados. Métricas e testes vêm dos relatórios reais do projeto, incluindo reprovação temporal. Não é filmagem contínua sem edição e não representa integração com transportadora.
''',encoding='utf-8')
print('Vídeo gerado:',OUT/'demonstracao_mvp.mp4', '| 90 segundos',flush=True)
