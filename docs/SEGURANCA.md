# Segurança e tratamento dos dados

## Fronteiras e ameaças concretas

1. **Exposição de compradores:** o formulário não pede nome, endereço, CEP, identificador ou código de rastreio. A referência exportada contém seis atributos operacionais e a classe. Não salvamos histórico de entradas da aplicação. Remover identificadores não demonstra anonimização irreversível: combinação de valores pode continuar vinculável a outras fontes. A reflexão reconhece esse risco e limita distribuição e finalidade.
2. **Entrada malformada e custo de processamento:** JSON tem teto de 4 KiB, campos fechados, UFs permitidas, tipos numéricos, finitude e faixas. Booleanos não são aceitos como inteiros; dias precisam ser inteiros. Validação do servidor funciona mesmo quando o formulário é contornado.
3. **Injeção no navegador:** mensagens e dados são inseridos com `textContent`. Não há `innerHTML` com dados externos, scripts remotos nem CDN. CSP restringe origem, scripts, estilos e enquadramento. O back-end não fornece CORS irrestrito e rejeita Origin diferente. A origem não substitui autenticação se a aplicação for evoluída para guardar dados privados.
4. **Exceções e logs:** a API não devolve stack trace, caminhos ou detalhes internos. Erro de inferência retorna 503, sem previsão fictícia. Entradas não são registradas em logs pelo código. O servidor web pode registrar rota e IP; qualquer implantação futura precisa tratar retenção desses logs.
5. **Artefato malicioso:** joblib pode executar código ao abrir um arquivo. Só carregamos o artefato local do projeto, sem uploads. Conferimos hash SHA-256 e versão de scikit-learn. Hash na mesma distribuição detecta alteração acidental, não autentica contra um invasor que controle ambos os arquivos.
6. **Dependências e ambiente:** versões diretas são fixadas e o lock local está registrado. Não incluímos tokens, senhas ou dados de conta. Debug permanece desligado e o serviço escuta apenas 127.0.0.1.
7. **Uso inadequado do resultado:** a interface informa tratar-se de estudo histórico com muitos falsos alertas, não de rastreamento ou garantia. O teste temporal reprovou F1 e está exposto no relatório. Não há base para usar o protótipo em decisões logísticas reais sem dados atuais e nova validação.

## Limites da entrega local

O servidor de desenvolvimento Flask atende à demonstração local, não a uma implantação pública de produção. Publicar o código no GitHub não equivale a hospedar o serviço. Uma implantação real exigiria HTTPS, servidor WSGI apropriado, configuração de hosts/origens, limites de requisição, monitoramento, gestão de atualizações e revisão dos dados permitidos.

Os testes cobrem entradas, falhas e cabeçalhos; isso não equivale a pentest ou certificação de segurança. Não houve submissão de atividade nem alteração de conta na plataforma acadêmica.
