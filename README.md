# Entrega no Prazo

MVP de Engenharia de Software — Qualidade de Software, Segurança e Sistemas Inteligentes.

[Repositório público](https://github.com/dandaragatinho/mvp-entrega-no-prazo) · [Abrir no Google Colab](https://colab.research.google.com/github/dandaragatinho/mvp-entrega-no-prazo/blob/codex/mvp-entrega-no-prazo/notebooks/Entrega_no_Prazo.ipynb)

Aplicação web que recebe características conhecidas na compra e classifica um pedido como **possível atraso** ou **sem sinal de atraso**. Não é rastreamento: usa padrões históricos, sem conexão com lojas ou transportadoras.

> **Limitação central:** o modelo gera muitos alertas incorretos. A avaliação nos meses posteriores reprovou o piso de F1. Este trabalho demonstra uma pipeline de software e aprendizado de máquina, não um serviço validado para decisões logísticas atuais.

## Executar a aplicação

Requisito: **Python 3.12**. O arquivo do modelo e os dados de referência já acompanham o projeto; não é necessário treinar ou baixar a base para abrir a aplicação e executar seus testes.

Windows (PowerShell), dentro desta pasta:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m backend.app
```

Linux/macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m backend.app
```

Abra **http://127.0.0.1:5000**. No computador em que o ambiente já está instalado, também é possível abrir `INICIAR_MVP.bat`. Se o servidor já estiver em execução, abra o endereço; não inicie uma segunda cópia na mesma porta.

Use os botões Exemplo 1/2 ou informe origem, destino, valor do produto, frete, prazo em dias corridos desde a compra e dia da compra. O backend carrega `artifacts/model.joblib`; o formulário chama `POST /api/predict`. O estado anterior é invalidado ao editar um campo, para não apresentar uma previsão referente a outros dados.

## Notebook no Colab

Arquivo: **[notebooks/Entrega_no_Prazo.ipynb](notebooks/Entrega_no_Prazo.ipynb)**.

Use o [link direto do Colab](https://colab.research.google.com/github/dandaragatinho/mvp-entrega-no-prazo/blob/codex/mvp-entrega-no-prazo/notebooks/Entrega_no_Prazo.ipynb), ou em https://colab.research.google.com/ use **Arquivo > Fazer upload de notebook** e selecione esse arquivo. Em ambiente novo, execute todas as células. O notebook contém todo o código, baixa os dados por URL pública, instala as versões científicas e executa independentemente da aplicação. Saídas e gráficos reais estão preservados.

**Validação realizada:** Execução completa confirmada no **Google Colab**, com Python 3.13.18 e scikit-learn 1.7.2. As 12 células de código terminaram sem erro. O modelo exportado teve o mesmo SHA-256 do artefato servido pela API. Resultados e evidência: [VALIDACAO_COLAB.json](reports/VALIDACAO_COLAB.json). Também houve execução local independente com Python 3.12. As saídas locais do notebook foram preservadas; o registro separado documenta a execução remota.

## Dados, alvo e divisão

Fonte: [Olist — Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licença **CC BY-NC-SA 4.0**. Consulte [DATA_LICENSE.md](DATA_LICENSE.md). Base diferente de Iris e diabetes. O notebook obtém dados por URL HTTPS sem acesso ao Drive privado ou login no Kaggle.

- Tabelas: pedidos, itens, clientes e vendedores; junções com cardinalidade validada.
- Recorte: pedidos entregues, com exatamente um item, datas essenciais preenchidas e valores nas faixas da interface. Restaram **86,833 pedidos**.
- Alvo: `atrasou=1` quando o **dia** da entrega real é posterior ao dia estimado informado na compra; caso contrário 0. Comparação por dia evita considerar uma entrega no próprio dia como atraso por diferença de horário.
- Entradas: UF de origem/destino, preço, frete, prazo prometido e dia da semana. Data real da entrega, avaliações, status final e identificadores não entram no modelo.
- Treino: **16,000 pedidos** sorteados antes de 2018-05-27, reordenados por data; três folds temporais para validação cruzada.
- Holdout de referência: **20,000 outros pedidos** do mesmo período, nunca usados no treinamento ou seleção. Sem sobreposição de pedidos ou balanceamento artificial.
- Stress test: **17,435 pedidos** posteriores ao corte. Há mudança de distribuição e piora importante de precisão/F1.

**Transparência sobre o protocolo:** a primeira avaliação temporal reprovou F1. Preservamos o modelo (mesmo SHA-256), os parâmetros e os limites; não reduzimos os limites nem retunamos olhando aquele resultado. Acrescentamos o holdout histórico anteriormente não usado para investigar a diferença entre reconhecimento no mesmo período e generalização temporal. A aprovação histórica não apaga a reprovação temporal. A hipótese e a mudança de protocolo são pós-análise e estão explícitas. Nova melhoria guiada por esses testes exigirá nova avaliação independente.

## Experimentos e resultados

Foram comparados **KNN, Árvore de Classificação, Naive Bayes Gaussiano e SVM linear**: 20 configurações, três folds, 60 ajustes. Normalização MinMax e padronização StandardScaler ficam dentro de pipelines; árvore sem escala funciona como controle. A busca varia vizinhos, profundidade/tamanho das folhas, suavização e C. Seleção pelo F1 da classe atraso, somente na validação do treino.

Vencedor: **LinearSVC**, F1 médio de validação **0.248**. A pipeline completa foi exportada e não foi retreinada com o teste.

| Métrica | Holdout histórico | Stress temporal | Sempre no prazo (histórico) |
| --- | ---: | ---: | ---: |
| Acurácia | 0.696 | 0.615 | 0.921 |
| Balanced accuracy | 0.640 | 0.655 | 0.500 |
| Precisão de atraso | 0.143 | 0.064 | 0.000 |
| Recall de atraso | 0.573 | 0.698 | 0.000 |
| F1 de atraso | 0.229 | 0.117 | 0.000 |
| Average precision | 0.164 | 0.077 | 0.079 |

No holdout histórico, somente cerca de **14.3% dos alertas** correspondem a atrasos; o modelo encontra **57.3% dos atrasos**. No stress temporal, a precisão cai para **6.4%**. Acurácia da regra sempre pontual é alta porque atrasos são minoritários, mas ela detecta zero atrasos. Esses resultados não justificam produção. Não exibimos probabilidade individual, pois não foi feita calibração.

Resultados completos: [comparação](reports/comparacao_modelos.csv), [metadados](artifacts/metadata.json), [primeira avaliação temporal](reports/primeira_avaliacao_temporal.json).

## Teste de qualidade do modelo

Windows:

```powershell
.\.venv\Scripts\python.exe -m pytest -v -s
```

Linux/macOS: `.venv/bin/python -m pytest -v -s`.

**26 testes passaram** na verificação local. O teste preditivo usa o **mesmo objeto carregado pela API**, avalia `data/reference/holdout.csv` e exige **F1 >= 0,20, recall >= 0,30 e balanced accuracy >= 0,55**. Pisos exploratórios definidos antes da avaliação, não requisitos numéricos do professor nem SLA de negócio. Um teste separado demonstra que trocar por um modelo que sempre prevê pontualidade seria rejeitado.

Além disso: validação de campos, tipos, limites, JSON malformado, payload excessivo, origem, inferência real, falhas sem saída fictícia e cabeçalhos. Relatórios: [PyTest](reports/pytest.txt) e [JUnit](reports/pytest.xml).

O teste adicional `python scripts/check_temporal_quality.py` **reprova atualmente** com F1 temporal abaixo do mesmo piso. Esse comando baixa a base se necessário e registra uma limitação real, não um erro de instalação. Evidência: [stress_temporal.txt](reports/stress_temporal.txt).

## Reproduzir o treinamento

`python scripts/train.py` baixa quatro arquivos da fonte oficial e executa o experimento. As versões e a semente estão fixadas; o SHA dos dados registra a versão obtida. Se a fonte mudar, resultados e hashes poderão mudar. `scripts/build_notebook.py` gera o notebook a partir do mesmo experimento, removendo suas saídas antigas; `scripts/check_notebook.py` executa-o em uma pasta independente e salva os resultados. O fluxo normal do avaliador é abrir o notebook pronto no Colab.

## Contrato e segurança

Contrato: [docs/openapi.json](docs/openapi.json), também em `/openapi.json` com a aplicação ligada. Saúde: `/health`.

```json
{"uf_origem":"SP","uf_destino":"CE","valor_produto":150,"valor_frete":25,"prazo_dias":12,"dia_semana":0}
```

A resposta contém `classe`, `resultado`, `mensagem` e `aviso`. Entradas inválidas retornam erro e não uma previsão. Detalhes: [SEGURANCA.md](docs/SEGURANCA.md). Não há coleta de nomes, endereços ou rastreio, nem gravação dos dados enviados. Artefatos joblib são locais e confiáveis; nunca carregue arquivos de terceiros indiscriminadamente.

## Vídeo e evidências

[Vídeo de demonstração](video/demonstracao_mvp.mp4), com menos de três minutos e legendas incorporadas. Mostra sequência capturada da aplicação real, respostas após chamada à API, resultados dos testes e limitações. Não há narração de voz pessoal. [Roteiro](docs/ROTEIRO_VIDEO.md).

![Aplicação em funcionamento](reports/interface_resultado.jpg)

## Estrutura

```text
backend/       API Flask, validação e critério de qualidade
frontend/      HTML, CSS e JavaScript, sem dependência de CDN
ml/            Preparação dos dados e busca dos quatro algoritmos
notebooks/     Notebook independente para Colab
artifacts/     Pipeline, metadados e limites do teste
data/reference/ Dados do holdout sem identificadores diretos
tests/         Testes do modelo e da API
reports/       Métricas, comparação e evidências reais
docs/          Contrato, segurança, roteiro e conferência da rubrica
video/         Demonstração de até três minutos
```

## Autoria, finalidade e entrega

Desenvolvido com assistência de IA. O estudante deve revisar, compreender e ser capaz de explicar o projeto e seguir as orientações de autoria da instituição. O código tem licença MIT; os dados seguem a licença da Olist. O notebook não reutiliza as bases Iris ou diabetes.

Repositório público na conta **dandaragatinho**: https://github.com/dandaragatinho/mvp-entrega-no-prazo. Nenhuma atividade foi submetida na plataforma acadêmica. O prazo registrado no enunciado consultado em 12/12/2026 era 20/12/2026 às 23h59, com fuso não explicitado; conferir a atividade vigente antes de enviar.
