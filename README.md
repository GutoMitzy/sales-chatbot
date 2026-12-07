# Data Pilot 🌿

Painel de vendas em português com duas formas de consultar o mesmo conjunto de pedidos. No **Painel**, selecione categorias para acompanhar receita, pedidos, ticket médio e evolução mensal. Em **Conversa**, pergunte sobre esses indicadores em linguagem natural. O filtro acompanha a navegação e cada seleção tem seu próprio histórico de conversa.

## Executar no Windows

Com Python 3.11 ou superior e PowerShell, execute na pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Abra o endereço local indicado no terminal, normalmente [localhost:8501](http://localhost:8501). O painel funciona assim que as dependências estiverem instaladas.

Para ativar a conversa, crie uma chave na sua conta do [OpenRouter](https://openrouter.ai/settings/keys), preencha o arquivo local `.env` e reinicie o Streamlit:

```dotenv
OPENROUTER_API_KEY=sua_chave_aqui
OPENROUTER_MODEL=openrouter/free
```

O Git ignora o arquivo de credenciais. O chat envia ao OpenRouter a pergunta, o histórico recente daquela seleção, as categorias disponíveis e os resultados das ferramentas. Se atingir o limite de uso, aguarde e envie a pergunta novamente. Para usar outro modelo, escolha um com suporte a chamadas de ferramentas.

## Origem e preparação

[sales.csv](data/sales.csv) é a base fornecida com o desafio. Ela contém 500 pedidos de 2025, com identificadores de pedido e cliente, produto, categoria, cidade, canal, quantidade, preço unitário e status. Cada linha representa um pedido.

[dados.py](dados.py) converte as datas, uniformiza o status, remove linhas duplicadas e calcula a receita de cada linha multiplicando quantidade por preço unitário em centavos. Registros divergentes com o mesmo identificador interrompem a preparação. A [base limpa](data/sales_limpo.csv) já vem pronta, em UTF-8, com separador `;` e vírgula decimal. Para regenerá-la após atualizar o CSV bruto:

```powershell
.\.venv\Scripts\python.exe dados.py
```

## Indicadores e ferramentas

[metricas.py](metricas.py) concentra os cálculos usados pelo [painel](app.py) e pelo [chat](conversa.py). O modelo escolhe a função e pode indicar uma categoria dentro da seleção ativa. Python executa a função e escreve os valores exibidos na resposta. Uma segunda chamada ao modelo explica o indicador. Se essa explicação falhar, a aplicação exibe o resultado já calculado.

| Ferramenta | Pergunta de exemplo | Cálculo |
| --- | --- | --- |
| `receita_total` | Quanto faturamos? | Soma da receita concluída |
| `pedidos` | Quantos pedidos foram concluídos? | Pedidos distintos concluídos |
| `ticket_medio` | Qual foi o ticket médio? | Receita dividida pelos pedidos concluídos |
| `clientes_unicos` | Quantos clientes compraram? | Clientes distintos com compra concluída |
| `taxa_cancelamento` | Qual foi a taxa de cancelamento? | Pedidos cancelados divididos pelo total do filtro, em percentual |
| `receita_mensal` | Como variou a receita por mês? | Receita concluída agrupada por ano e mês |
| `receita_por_cliente` | Quanto faturamos em média por cliente de Acessórios? | Receita dividida pelos clientes distintos com compra concluída |

**Melhoria escolhida:** receita média por cliente, disponível como card e ferramenta. Um cliente pode fazer vários pedidos, por isso essa métrica e o ticket médio respondem a perguntas diferentes.

## Conferir os resultados

Com todas as categorias selecionadas, os 295 pedidos concluídos somam **R$ 653.416,96**. O ticket médio é **R$ 2.214,97**. Os **94 clientes** que compraram geram uma receita média de **R$ 6.951,24** por cliente. Os outros 205 pedidos foram cancelados, o que corresponde a **41,00%** da base.

Para conferir a integração entre as telas, selecione apenas **Acessórios**, observe o card de receita e pergunte na conversa “Qual foi a receita?”. O resultado esperado nos dois lugares é **R$ 149.505,11**.
