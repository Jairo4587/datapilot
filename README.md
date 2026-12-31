# DataPilot — Análise Inteligente de Dados com Agentes de IA

Projeto final do bootcamp **Santander Dados com Python e IA (DIO)**,
módulo 9: um painel de vendas em Python que também conversa. Você
pergunta em português e um agente de IA responde com as métricas que
o seu código calculou.

A regra que segura tudo: **o Python calcula, a IA só explica.** Por
isso o modelo pode ser gratuito e não inventa número.

## O que o DataPilot faz, e de onde vêm os dados

- **Painel:** cards com receita total, pedidos, ticket médio e taxa
  de cancelamento, filtrável por categoria, com gráfico de receita
  mensal e gráfico das cinco cidades que mais vendem.
- **Conversa:** perguntas em linguagem natural sobre as vendas. O
  modelo escolhe sozinho qual ferramenta chamar para responder.
- **Dados:** `data/sales.csv` — 500 pedidos de vendas de 2025
  (12 cidades, 4 canais, 5 categorias, 14 produtos). A base original
  do projeto DataPilot estava incompleta e foi completada com IA
  (repositório `namaca/data-pilot`).

## Como instalar, configurar o .env e rodar o app

```bash
pip install -r requirements.txt
python -m src.preprocess        # prepara a base e gera data_processed/sales_clean.csv
streamlit run src/app.py        # abre o painel no navegador
```

Para o chat com o modelo, o arquivo `.env` já vem pronto neste
pacote, com a sua chave. Se for montar o projeto do zero, crie uma
conta no [OpenRouter](https://openrouter.ai), copie o `.env.example`
para `.env` e coloque a sua chave:

```bash
cp .env.example .env
# edite o .env com a sua OPENROUTER_API_KEY
```

O modelo configurado é o gratuito `openrouter/free`. Se ele não
suportar chamada de ferramentas, troque o `OPENROUTER_MODEL` no
`.env` por outro modelo gratuito que suporte. **Sem chave no `.env`,
o chat continua funcionando:** o agente escolhe a ferramenta
localmente, pelas palavras da pergunta, e responde com os mesmos
números do painel — os números do chat batem com os do painel.

## As ferramentas que o modelo pode chamar

Cada ferramenta é uma função Python, descrita com nome, descrição e
parâmetros. O modelo recebe a lista, escolhe a ferramenta e o Python
a executa pelo nome.

| Ferramenta | O que retorna |
|---|---|
| `sales_summary` | Indicadores consolidados: pedidos, receita, unidades, clientes, ticket médio, receita média por cliente e taxa de cancelamento |
| `monthly_revenue` | Receita de pedidos concluídos por mês |
| `cancellation_rate` | Taxa de cancelamento dos pedidos, em percentual |
| `receita_media_por_cliente` | Receita média por cliente único |
| `top_cidades` | As cinco cidades com maior receita |

Todas as métricas são calculadas sempre sobre **pedidos concluídos**.

## A melhoria que escolhi

Duas, das ideias do enunciado:

1. **Métrica nova — receita média por cliente:** quanto cada cliente
   representa, em média, para a loja. Em 2025 foi de R$ 6.951,24
   (receita de R$ 653.416,96 para 94 clientes com pedidos concluídos).
2. **Gráfico novo — cinco cidades que mais vendem:** Porto Alegre
   lidera, com R$ 74.048,64, seguida de Salvador e Brasília.

## Resultados (2025)

| Indicador | Valor |
|---|---|
| Receita (pedidos concluídos) | R$ 653.416,96 |
| Pedidos | 500 (295 concluídos, 205 cancelados) |
| Taxa de cancelamento | 41,0% |
| Unidades vendidas | 890 |
| Clientes únicos (concluídos) | 94 |
| Ticket médio | R$ 2.214,97 |
| Receita média por cliente | R$ 6.951,24 |
| Melhor mês | 2025-12 (R$ 85.634,82) |
| Pior mês | 2025-11 (R$ 39.114,24) |

A taxa de cancelamento de 41% é o ponto que mais chama a atenção:
quase metade dos pedidos não se concretizou.

## Prints

Painel do app:

![Painel](prints/painel.png)

Receita por mês:

![Receita por mês](prints/receita-por-mes.png)

Cinco cidades que mais vendem:

![Top 5 cidades](prints/top-5-cidades.png)

Conversa respondida pelo agente, no app:

![Conversa](prints/conversa.png)

Exemplo de conversa respondida (sem chave de API, com a escolha
local da ferramenta):

```
Você: Qual foi a receita total?
Agente: Em 2025 foram 295 pedidos concluídos, com receita de
R$ 653.416,96. Foram 890 unidades vendidas para 94 clientes únicos,
com ticket médio de R$ 2.214,97 e receita média por cliente de
R$ 6.951,24. A taxa de cancelamento foi de 41.0%.
```

## Arquivos

- `src/preprocess.py` — ETL: lê `data/sales.csv` e gera o arquivo limpo.
- `src/metrics.py` — uma função por pergunta de negócio.
- `src/llm.py` — chat com o modelo (OpenRouter) e ferramentas.
- `src/app.py` — painel Streamlit (dois menus: Painel e Conversa).
- `main.py` — prepara os dados e imprime o resumo das métricas.
- `data/sales.csv` — base original.
- `data_processed/sales_clean.csv` — base tratada (`;` como separador).
- `.env.example` — exemplo de configuração da IA.
- `prints/` — gráficos do painel.
