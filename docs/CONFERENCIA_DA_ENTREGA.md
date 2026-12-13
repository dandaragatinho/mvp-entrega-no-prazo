# Conferência da entrega e rubrica

Base: requisitos da disciplina MVP, sprint Qualidade de Software, Segurança e Sistemas Inteligentes, consultados em 12/12/2026.
https://pucrio.grupoa.education/plataforma/course/3385978/content/93285337

| Requisito | Evidência do projeto | Estado |
| --- | --- | --- |
| Classificação com outra base | Olist; alvo atraso binário; não utiliza Iris ou diabetes | Implementado |
| Carga por URL, execução independente | Notebook inclui download público, preparação e treinamento completos | Executado localmente em kernel isolado; conferir no serviço Colab |
| Python e Scikit-Learn | requirements.txt, imports e pipelines do notebook | Implementado |
| Holdout | 20 mil pedidos históricos fora do treino e stress temporal de 17.435 pedidos | Implementado e limites explicados |
| Normalização e padronização | MinMaxScaler e StandardScaler dentro da busca; árvore sem escala como controle | Implementado |
| Quatro algoritmos e otimização | KNN, árvore, Naive Bayes e SVM linear; 20 configurações, 60 ajustes | Executado |
| Avaliação, comparação e conclusão | CSV, matriz de confusão, baseline, métricas e discussão temporal | Incluído, sem ocultar resultados ruins |
| Exportação | Pipeline joblib com scaler/codificação; mesma versão na API | Verificado |
| Frontend integrado ao backend | Formulário real, fetch, Flask e classe calculada pelo modelo | Conferido no navegador |
| Teste preditivo com PyTest | Mesmo modelo da API, dados de referência, F1/recall/balanced accuracy e pisos | Aprovado na referência histórica |
| Rejeitar substituto inadequado | DummyClassifier sempre pontual é rejeitado pelo gate | Verificado |
| Software seguro | Validação, minimização, CSP, logs, artefato confiável e reflexão | Documentado e testes aplicáveis executados |
| Qualidade e organização | Módulos por responsabilidade, README, OpenAPI, dependências | Incluído |
| Vídeo <= 3 minutos | video/demonstracao_mvp.mp4, 90 s, legendado | Produzido e inspecionado |
| Repositório público GitHub | https://github.com/dandaragatinho/mvp-entrega-no-prazo | Conta escolhida; publicação autorizada |
| Link direto para Colab | Disponível no README | Link preparado; execução remota ainda precisa ser conferida |
| Envio oficial | Link deve ser informado na atividade da plataforma | Não realizado; permanece com o estudante |

## Como interpretar o teste e seus limites

Os pisos de aceitação são exploratórios, escolhidos pelo projeto, não pelo professor. A regra sempre pontual teria boa acurácia e zero recall: é por isso que o teste mede outras métricas. O modelo atende aos pisos no conjunto histórico de referência, mas **reprova F1 nos meses posteriores**. Seu uso é acadêmico. A mudança de protocolo após a primeira avaliação é registrada, inclusive a invariância do hash do modelo e dos limites.

O fato de os testes de software passarem não valida a utilidade em produção. Os dados são antigos; há muitos falsos alertas; pedidos cancelados, não entregues e com vários itens não são cobertos. Mudanças futuras guiadas pelos conjuntos já observados exigirão outro conjunto de avaliação.

## Antes de enviar

1. Revisar a autoria e as decisões; explicar o código e as limitações em palavras próprias.
2. Conferir o acesso público ao projeto na conta dandaragatinho.
3. Abrir o notebook no Colab em ambiente novo e executar todas as células.
4. Conferir o vídeo, áudio quando houver, legibilidade e duração.
5. Confirmar o enunciado e o prazo vigente na plataforma; o registro anterior indicava 20/12/2026 às 23h59, sem fuso explícito.
6. Enviar o link na atividade correta e verificar o comprovante da plataforma.

Não se promete nota nem aprovação. Os arquivos demonstram o que foi implementado e testado, com as pendências externas explicitadas.
