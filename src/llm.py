"""Chat do DataPilot — o agente conversa com os dados.

A regra que segura tudo: o Python calcula, a IA só explica. O modelo
nunca inventa números: ele escolhe qual ferramenta chamar, o Python
executa a ferramenta e devolve as métricas, e o modelo escreve a
resposta com esses números.

Com chave no .env, o chat usa o modelo gratuito do OpenRouter.
Sem chave, o agente escolhe a ferramenta localmente, pelas
palavras-chave da pergunta, e responde com os mesmos números —
o painel e o chat sempre batem.
"""

import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

# Garante que a raiz do projeto esteja no path, para os imports src.*
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from dotenv import load_dotenv

from src.metrics import (
    clientes_unicos,
    pedidos_concluidos,
    receita_media_por_cliente,
    receita_por_mes,
    receita_total,
    resumo_geral,
    taxa_cancelamento,
    ticket_medio,
    top_cidades,
    total_pedidos,
    produtos_vendidos,
)

load_dotenv()

DEFAULT_MODEL = "openrouter/free"
MAX_TOOL_ROUNDS = 3

# Ferramentas que o modelo pode chamar: cada uma com nome, descrição
# e parâmetros. O modelo escolhe sozinho qual chamar para responder.
TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "sales_summary",
            "description": "Retorna os principais indicadores consolidados das vendas.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "monthly_revenue",
            "description": "Retorna a receita de pedidos concluídos agrupada por mês.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancellation_rate",
            "description": "Retorna a taxa de cancelamento dos pedidos, em percentual.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "receita_media_por_cliente",
            "description": "Retorna a receita média por cliente único, em reais.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "top_cidades",
            "description": "Retorna as cinco cidades com maior receita de pedidos concluídos.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


def brl(valor: float) -> str:
    """Formata um número como moeda brasileira (R$ 1.234,56)."""
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def execute_tool(name: str, df: pd.DataFrame) -> dict[str, object]:
    """Executa uma ferramenta pelo nome e devolve as métricas."""
    tools = {
        "sales_summary": lambda: resumo_geral(df),
        "monthly_revenue": lambda: {
            "receita_mensal": receita_por_mes(df).to_dict(orient="records")
        },
        "cancellation_rate": lambda: {
            "taxa_cancelamento": taxa_cancelamento(df)
        },
        "receita_media_por_cliente": lambda: {
            "receita_media_por_cliente": receita_media_por_cliente(df)
        },
        "top_cidades": lambda: {
            "top_cidades": top_cidades(df).to_dict(orient="records")
        },
    }
    tool = tools.get(name)
    return tool() if tool else {"erro": f"Ferramenta desconhecida: {name}"}


def _formatar_resultado(name: str, resultado: dict) -> str:
    """Transforma o resultado de uma ferramenta numa resposta em português."""
    if name == "sales_summary":
        return (
            f"Em 2025 foram {resultado['pedidos_concluidos']} pedidos concluídos, "
            f"com receita de {brl(resultado['receita_total'])}. "
            f"Foram {resultado['produtos_vendidos']} unidades vendidas para "
            f"{resultado['clientes_unicos']} clientes únicos, com ticket médio de "
            f"{brl(resultado['ticket_medio'])} e receita média por cliente de "
            f"{brl(resultado['receita_media_por_cliente'])}. "
            f"A taxa de cancelamento foi de {resultado['taxa_cancelamento']:.1f}%."
        )
    if name == "monthly_revenue":
        linhas = ["Receita por mês (pedidos concluídos):"]
        for item in resultado["receita_mensal"]:
            linhas.append(f"  {item['mes']}: {brl(item['receita'])}")
        return "\n".join(linhas)
    if name == "cancellation_rate":
        return (f"A taxa de cancelamento foi de "
                f"{resultado['taxa_cancelamento']:.1f}%.")
    if name == "receita_media_por_cliente":
        return (f"A receita média por cliente foi de "
                f"{brl(resultado['receita_media_por_cliente'])}.")
    if name == "top_cidades":
        linhas = ["As cinco cidades com maior receita:"]
        for i, item in enumerate(resultado["top_cidades"], 1):
            linhas.append(f"  {i}. {item['cidade']}: {brl(item['receita'])}")
        return "\n".join(linhas)
    return str(resultado)


def _escolher_ferramenta_local(pergunta: str) -> str:
    """Escolhe a ferramenta pelas palavras-chave, quando não há chave de API."""
    p = unicodedata.normalize("NFD", pergunta.lower())
    p = "".join(c for c in p if unicodedata.category(c) != "Mn")
    p = re.sub(r"[^a-z0-9 ]", " ", p)
    if "cancel" in p:
        return "cancellation_rate"
    if "mes" in p or "mensal" in p:
        return "monthly_revenue"
    if "cidade" in p:
        return "top_cidades"
    if "cliente" in p and "media" in p:
        return "receita_media_por_cliente"
    return "sales_summary"


def _responder_local(pergunta: str, df: pd.DataFrame) -> str:
    """Responde sem modelo: escolhe a ferramenta e formata o resultado."""
    nome = _escolher_ferramenta_local(pergunta)
    return _formatar_resultado(nome, execute_tool(nome, df))


def _campo(obj: Any, nome: str, padrao: Any = None) -> Any:
    """Lê um campo de um objeto do SDK ou de um dict, sem quebrar."""
    if isinstance(obj, dict):
        return obj.get(nome, padrao)
    return getattr(obj, nome, padrao)


def run_agent(client, question: str, df: pd.DataFrame) -> str:
    """Conversa com o modelo: ele escolhe a ferramenta, o Python calcula."""
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "Você é um agente de análise de vendas. Responda em português "
                "do Brasil, sem inventar dados. Use as ferramentas quando "
                "precisar de dados; elas são a única fonte permitida."
            ),
        },
        {"role": "user", "content": question},
    ]

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.chat.send(
            model=os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL),
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        message = response.choices[0].message
        tool_calls = getattr(message, "tool_calls", None) or []
        if not tool_calls:
            return getattr(message, "content", "") or ""

        messages.append(message)
        for call in tool_calls:
            function = _campo(call, "function", call)
            nome = _campo(function, "name")
            args_raw = _campo(function, "arguments", "{}")
            args = json.loads(args_raw) if isinstance(args_raw, str) else (args_raw or {})
            resultado = execute_tool(nome, df)
            messages.append({
                "role": "tool",
                "tool_call_id": getattr(call, "id", ""),
                "name": nome,
                "content": json.dumps(resultado, ensure_ascii=False, default=str),
            })

    return "Não consegui responder com as ferramentas disponíveis. Tente outra pergunta."


def ask_openrouter(question: str, df: pd.DataFrame) -> str:
    """Responde a uma pergunta sobre as vendas.

    Com OPENROUTER_API_KEY no .env, usa o modelo gratuito do OpenRouter.
    Sem a chave, escolhe a ferramenta localmente e responde com os
    mesmos números calculados pelo Python.
    """
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return _responder_local(question, df)

    from openrouter import OpenRouter

    client = OpenRouter(api_key=api_key)
    return run_agent(client, question, df)
