"""Gera notebook autossuficiente usando o mesmo código do experimento local."""
from pathlib import Path
import ast
import json
import textwrap

ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'ml/experiment.py').read_text(encoding='utf-8')
tree=ast.parse(source)
lines=source.splitlines()
functions={n.name:'\n'.join(lines[n.lineno-1:n.end_lineno]) for n in tree.body if isinstance(n,ast.FunctionDef)}
cells=[]
def md(text):
    cells.append({'cell_type':'markdown','metadata':{},'source':text.strip().splitlines(keepends=True)})
def code(text):
    cells.append({'cell_type':'code','execution_count':None,'metadata':{},'outputs':[],
                  'source':textwrap.dedent(text).strip().splitlines(keepends=True)})

md('''# Entrega no Prazo: classificação de atraso em compras online
MVP de Engenharia de Software — Qualidade, Segurança e Sistemas Inteligentes.

**Pergunta:** usando somente informações conhecidas na compra, é possível reconhecer parte dos pedidos que serão entregues depois do prazo prometido?

**Escopo:** pedidos históricos Olist entregues, com um item. Classe 1 = entrega em dia posterior ao prometido; classe 0 = no dia ou antes. Não prevê número de dias de atraso, não consulta transportadoras e não garante pontualidade. A análise não cobre compras canceladas ou nunca entregues.

**Como executar:** no Colab, use um ambiente novo com Python 3.12 ou 3.13 e `Ambiente de execução > Executar tudo`. O notebook baixa os dados por URL pública e não depende da API, de Drive privado, de login no Kaggle ou dos outros arquivos do projeto. Saídas são geradas em `saida_mvp/`. O tempo depende do ambiente; a busca usa uma tarefa por vez e uma subamostra de treino.''')
md('''## 1. Ambiente e reprodutibilidade
Fixamos versões para exportar uma pipeline que possa ser carregada pelo backend. A instalação ocorre antes das importações de bibliotecas científicas. Semente 42 torna a subamostra e os estimadores reprodutíveis. Pequenas diferenças numéricas entre plataformas ainda podem ocorrer.''')
code('%pip -q install numpy==2.2.6 pandas==2.2.3 scipy==1.15.3 scikit-learn==1.7.2 joblib==1.5.2 matplotlib==3.10.6')
imports=source[source.index('from pathlib import Path'):source.index('\ndef prepare_data')]
imports=imports.replace('ROOT = Path(__file__).resolve().parents[1]', "ROOT = Path.cwd()/'saida_mvp'\nROOT.mkdir(exist_ok=True)")
code(imports)
md('''## 2. Origem dos dados e uso responsável
Fonte original: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Usamos pedidos, itens, clientes e vendedores. O download é público e a soma SHA-256 registra os arquivos usados. Atribua a Olist e observe a licença da fonte; a licença do código não relicencia os dados.

As tabelas brutas ficam apenas no ambiente de execução. Não exportamos nomes, CEPs, cidades, identificadores de compradores ou de pedidos para a API ou a base de referência. Essa minimização reduz exposição e **não prova anonimização absoluta**.''')
download=(ROOT/'scripts/download_data.py').read_text(encoding='utf-8')
download=download[download.index('import hashlib'):download.index("if __name__ == '__main__':")]
download=download.replace('ROOT = Path(__file__).resolve().parents[1]', "ROOT = Path.cwd()/'saida_mvp'")
code(download+'\nproveniencia = download()\nprint(json.dumps(proveniencia, indent=2))')
md('''## 3. Preparação e prevenção de vazamento
Junções têm cardinalidade verificada. Mantemos uma linha por pedido, entregues e de um único item. Eliminamos ausência nas datas essenciais e registros fora dos limites declarados da interface. Comparamos **dias**, não horários, para não chamar uma entrega no mesmo dia de atrasada.

Entradas: UF do vendedor, UF do comprador, preço, frete, prazo prometido em dias corridos e dia da semana da compra (segunda=0). A data real da entrega só cria o alvo. Status final, avaliações, duração real e data de entrega **não** entram no modelo. O recorte por pedidos entregues é uma limitação de seleção, e não uma simulação de toda a operação.''')
code(functions['prepare_data']+'\ndata=prepare_data(ROOT/"data/raw")\nprint("Pedidos elegíveis:", len(data))\ndisplay(data[FEATURES+["atrasou"]].head())\ndisplay(data[FEATURES].describe(include="all"))')
md('''## 4. Análise exploratória
Primeiro verificamos dimensões, ausência, distribuição das classes e das entradas. Como atrasos são menos frequentes, acurácia isolada pode premiar um modelo que sempre prevê pontualidade. A inspeção abaixo é descritiva; não usamos o holdout para escolher parâmetros ou transformações.''')
code('''import matplotlib.pyplot as plt
print("Ausências nas entradas:")
display(data[FEATURES].isna().sum().to_frame("ausentes"))
display(data.atrasou.value_counts().rename_axis("atrasou").to_frame("quantidade"))
fig, axes = plt.subplots(1, 2, figsize=(11, 3.5))
data.atrasou.value_counts().sort_index().plot.bar(ax=axes[0], color=["#087d72", "#cf7b39"])
axes[0].set(title="Distribuição das classes", xlabel="0: no prazo | 1: atraso", ylabel="Pedidos")
data.prazo_dias.hist(ax=axes[1], bins=30, color="#087d72")
axes[1].set(title="Prazo prometido", xlabel="Dias corridos", ylabel="Pedidos")
plt.tight_layout(); plt.show()
''')
body=textwrap.dedent('\n'.join(functions['run_experiment'].splitlines()[1:]))
# Desempacota o corpo da função em células, sem importações locais de arquivos.
body=body.replace('output=Path(output)', 'output=ROOT\nraw=ROOT/"data/raw"\nmax_train_rows=16000')
body=body[:body.rindex('return search,metadata,data')]
split1=body.index('cv=TimeSeriesSplit')
split2=body.index('start=time.perf_counter()')
split3=body.index('# Critérios congelados')
split4=body.index('winner=search.best_estimator_')
split5=body.index('# Salva o MESMO')
md('''## 5. Holdout de referência e stress test temporal
Reservamos os 20% finais por data de compra para um **stress test temporal**, sem compartilhar o dia de corte. No período anterior, sorteamos até 16 mil pedidos para treino e até 20 mil outros pedidos para holdout de referência, sem sobreposição e sem balanceamento artificial. O treino é ordenado por data para a validação cruzada temporal. O modelo é selecionado somente no treino.

**Histórico transparente do desenvolvimento:** a primeira avaliação nos meses finais reprovou o piso de F1. Preservamos modelo, parâmetros e pisos, sem usar esse resultado para retuná-los. Acrescentamos uma coorte do período anterior nunca usada em treinamento ou seleção para investigar a hipótese de mudança temporal. Essa coorte permite avaliar reconhecimento histórico; não substitui evidência de generalização futura. A reprovação temporal continua no relatório e nas conclusões. Uma futura alteração orientada pelos resultados exigirá outro teste independente.

O recorte é uma avaliação retrospectiva: alguns rótulos do treino poderiam só ser conhecidos depois de sua compra. Não afirmamos simulação de operação em tempo real com disponibilidade histórica de cada rótulo.''')
code(body[:split1]+'\nprint("Treino utilizado:",len(train),"| Holdout:",len(test),"| Corte:",cutoff.date())\nprint("Taxa de atraso no treino:",y.mean(),"| no holdout:",yt.mean())')
md('''## 6. Pipelines, algoritmos e hiperparâmetros
Cada fold aprende imputação, codificação categórica e escala apenas no seu treino. Comparamos **KNN, Árvore de Classificação, Naive Bayes Gaussiano e SVM linear**. A SVM linear mantém a execução econômica; otimizamos C. KNN varia vizinhos, árvore varia profundidade e mínimo por folha, Naive Bayes varia suavização.

Comparamos **MinMaxScaler** (normalização por faixa) e **StandardScaler** (padronização). Árvore utiliza ausência de escala como controle, pois não depende da magnitude da mesma forma. A busca usa três folds temporais, sempre treinando no passado e validando no trecho seguinte. A métrica primária de seleção é F1 da classe atraso, acompanhada de recall, balanced accuracy e average precision. O holdout permanece reservado.''')
code(functions['candidate_pipeline']+'\n\n'+functions['scores']+'\n\n'+body[split1:split2])
md('''## 7. Execução da busca e comparação
Todas as configurações são avaliadas nas mesmas partições. Escolhemos pelo F1 médio de validação, não pela métrica do teste final. Resultados próximos e desvios entre folds devem ser interpretados com cautela: a carga logística pode variar no tempo.''')
code(body[split2:split3]+'''\ndisplay(result[columns].sort_values("rank_test_f1"))
best_by_model=result.sort_values("rank_test_f1").drop_duplicates("algoritmo")
best_by_model.plot.bar(x="algoritmo", y="mean_test_f1", legend=False, color="#087d72", figsize=(8,3))
plt.ylabel("F1 médio em validação temporal"); plt.tight_layout(); plt.show()
''')
md('''## 8. Critérios de aceitação congelados
Este protótipo exige **F1 >= 0,20; recall >= 0,30; balanced accuracy >= 0,55**. São pisos exploratórios: identificar uma parcela dos atrasos e superar o acaso entre classes. Não são uma promessa de produção nem um limite imposto pela disciplina. Em produção seria necessário negociar custo de falsos alertas e atrasos não detectados, obter dados atuais e validar externamente.

Os limites abaixo são definidos antes da avaliação final e serão usados pelo PyTest. Se o escolhido não os atingir, devemos registrar a falha; não reduzir limites para encobri-la.''')
code(body[split3:split4])
md('''## 9. Avaliação final e baseline
Agora avaliamos uma única vez o vencedor congelado e comparamos com a regra “sempre no prazo”. A matriz apresenta verdade nas linhas e previsão nas colunas, na ordem [no prazo, atraso]. Precisão informa quantos alertas foram corretos; recall informa quantos atrasos foram detectados. Não confundir esses valores com probabilidade individual calibrada.''')
code(body[split4:split5]+'''\ndisplay(pd.DataFrame([metrics,base_metrics],index=["Vencedor","Sempre no prazo"]))
fig, ax=plt.subplots(figsize=(4,3))
cm=np.array(metrics["confusion_matrix"])
ax.imshow(cm,cmap="Greens")
for (i,j),v in np.ndenumerate(cm): ax.text(j,i,str(v),ha="center",va="center")
ax.set(xticks=[0,1],yticks=[0,1],xlabel="Previsto",ylabel="Real",title="Matriz de confusão")
plt.tight_layout(); plt.show()
''')
md('''## 10. Exportação e inferência independente
Exportamos a pipeline completa com a preparação aprendida, sem retreinar com o holdout. O backend carrega exatamente esse artefato. A referência exportada contém apenas as seis entradas e o alvo. Hashes registram integridade, e versões precisam corresponder. Joblib só deve abrir artefatos de origem confiável, pois pode executar código ao desserializar.''')
code(body[split5:]+'''\nrestored=joblib.load(output/"artifacts/model.joblib")
assert np.array_equal(winner.predict(xt.head(20)),restored.predict(xt.head(20)))
print("Exportação e leitura verificadas. Arquivos em:",output)
''')
md('''## 11. Conclusão guiada pelos resultados
Na execução registrada, a SVM linear (LinearSVC) foi selecionada entre os quatro algoritmos, com F1 médio de validação cruzada de **0,248**. Em 20 mil pedidos históricos reservados para teste, alcançou F1 de **0,229**, recall de **0,573** e balanced accuracy de **0,640**, superando os três limites exploratórios definidos. A precisão de **0,143** indica que a maioria dos alertas era incorreta. A regra sempre pontual teve acurácia de 0,921, mas F1 igual a zero, evidenciando a inadequação da acurácia isolada neste problema desbalanceado.

Nos 17.435 pedidos dos meses posteriores, o F1 caiu para **0,117**, abaixo do mínimo de 0,20. Essa reprovação limita a generalização temporal: o desempenho histórico não valida a solução para compras atuais. Também é necessário considerar a idade dos dados, o recorte de pedidos entregues com um item, os falsos positivos e os atrasos não detectados.

**Conclusão:** o MVP demonstrou o processo completo de classificação, exportação e integração com a aplicação e o teste automatizado. O resultado é útil como experimento acadêmico; para avançar, seria necessário coletar dados atuais autorizados, revisar o custo dos erros e validar um novo modelo em dados independentes. A célula seguinte recalcula o resumo com os resultados de cada nova execução.''')
code('''print(f"Escolhido: {metadata['model_class']}; F1 CV={metadata['best_cv_f1']:.3f}.")
print(f"Holdout: F1={metrics['f1']:.3f}, precisão={metrics['precision']:.3f}, recall={metrics['recall']:.3f}, balanced accuracy={metrics['balanced_accuracy']:.3f}.")
print(f"Baseline sempre pontual: acurácia={base_metrics['accuracy']:.3f}, F1={base_metrics['f1']:.3f}.")
print("Critérios de aceitação:","ATENDIDOS" if metadata['acceptance_passed'] else "NÃO ATENDIDOS")
print("Stress test temporal:",metadata['temporal_stress_metrics'])
print("Limitações: qualidade de referência medida no mesmo período do treino; stress test temporal reprovou F1; dados antigos; poucos atributos; seleção de pedidos entregues de um item; falsos positivos e negativos; ausência de validação externa atual.")
print("Próximos passos: dados atuais autorizados, avaliação por região, análise de custos, monitoramento e eventual calibração antes de usar probabilidades.")
''')
md('''## 12. Integração, teste e segurança
No projeto entregue, a interface envia JSON ao Flask em `POST /api/predict`. O backend valida UF, tipos, limites, campos e tamanho do corpo; carrega o arquivo do modelo e devolve a classe. Não recebe credenciais, nome, endereço nem rastreio. Não guarda o conteúdo das requisições. A interface não interpreta dados como HTML e evita exibir uma previsão anterior quando os campos mudam.

O teste `tests/test_model_performance.py` carrega o mesmo modelo da API, calcula métricas no holdout e aplica os limites congelados. Outro teste demonstra que um substituto que sempre prevê pontualidade seria rejeitado. Testes adicionais cobrem entradas inválidas, falhas de inferência e contrato da API.

**Referências:** Olist (dataset e licença na fonte); [Scikit-Learn: prevenção de vazamento e pipelines](https://scikit-learn.org/stable/common_pitfalls.html); [PyTest: assertions](https://docs.pytest.org/en/stable/how-to/assert.html). Preparação, código, figuras e análise deste notebook são elaboração do projeto. Não reutiliza Iris nem diabetes.

Projeto acadêmico de Dandara Gatinho.''')
nb={'cells':cells,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},
                            'language_info':{'name':'python','version':'3.12'},'colab':{'name':'Entrega_no_Prazo.ipynb','provenance':[]}},
    'nbformat':4,'nbformat_minor':5}
for i,c in enumerate(cells): c['id']=f'cell-{i:03}'
(ROOT/'notebooks').mkdir(exist_ok=True)
(ROOT/'notebooks/Entrega_no_Prazo.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding='utf-8')
print('Notebook autossuficiente gerado:',len(cells),'células')
