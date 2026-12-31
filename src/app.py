"""Painel do DataPilot — Streamlit com dois menus: Painel e Conversa.

Painel: cards com receita total, pedidos, ticket médio e receita por mês,
filtrável por categoria, com gráfico de receita mensal em Plotly.
Conversa: perguntas em português, respondidas pelo agente com as
métricas que o Python calculou.

Uso:
    streamlit run src/app.py
"""

import sys
from pathlib import Path

# Garante que a raiz do projeto esteja no path, para os imports src.*
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import plotly.express as px
import streamlit as st

from src.llm import ask_openrouter
from src.metrics import (
    clientes_unicos,
    receita_media_por_cliente,
    receita_por_mes,
    receita_total,
    taxa_cancelamento,
    ticket_medio,
    top_cidades,
    total_pedidos,
)


@st.cache_data
def load_data():
    return pd.read_csv("data_processed/sales_clean.csv", sep=";", decimal=",")


def formatar_brl(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main():
    st.set_page_config(page_title="DataPilot", page_icon="📊", layout="wide")
    df = load_data()

    st.sidebar.title("DataPilot")
    menu = st.sidebar.radio("Menu", ["Painel", "Conversa"])

    if menu == "Painel":
        st.title("📊 DataPilot — Painel de vendas")
        st.caption("Visão consolidada das vendas de 2025 por categoria e período")

        categorias = st.sidebar.multiselect(
            "Filtrar por categoria",
            sorted(df["categoria"].unique()),
        )
        filtrado = df[df["categoria"].isin(categorias)] if categorias else df

        col1, col2, col3, col4 = st.columns([1.4, 0.7, 1, 1])
        col1.metric("Receita total", formatar_brl(receita_total(filtrado)))
        col2.metric("Pedidos", total_pedidos(filtrado))
        col3.metric("Ticket médio", formatar_brl(ticket_medio(filtrado)))
        col4.metric("Taxa de cancelamento",
                    f"{taxa_cancelamento(filtrado):.1f}%")

        st.subheader("Receita por mês")
        mensal = receita_por_mes(filtrado)
        fig = px.line(mensal, x="mes", y="receita", markers=True)
        fig.update_layout(height=380, xaxis_title=None, yaxis_title=None)
        fig.update_yaxes(tickprefix="R$ ", tickformat="~s")
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Cinco cidades que mais vendem")
        cidades = top_cidades(filtrado)
        fig_cidades = px.bar(cidades, x="cidade", y="receita")
        fig_cidades.update_layout(height=350, xaxis_title=None, yaxis_title=None)
        fig_cidades.update_yaxes(tickprefix="R$ ", tickformat="~s")
        st.plotly_chart(fig_cidades, use_container_width=True)

        st.caption(
            f"Receita média por cliente: "
            f"{formatar_brl(receita_media_por_cliente(filtrado))} · "
            f"Clientes únicos: {clientes_unicos(filtrado)}"
        )

    else:
        st.title("💬 DataPilot — Conversa com os dados")
        st.caption("Pergunte em português. O Python calcula, a IA só explica.")

        if "mensagens" not in st.session_state:
            st.session_state["mensagens"] = []

        for mensagem in st.session_state["mensagens"]:
            with st.chat_message(mensagem["papel"]):
                st.markdown(mensagem["texto"])

        pergunta = st.chat_input("Ex.: Qual foi a receita total?")
        if pergunta:
            st.session_state["mensagens"].append(
                {"papel": "user", "texto": pergunta}
            )
            with st.chat_message("user"):
                st.markdown(pergunta)
            resposta = ask_openrouter(pergunta, df)
            st.session_state["mensagens"].append(
                {"papel": "assistant", "texto": resposta}
            )
            with st.chat_message("assistant"):
                st.markdown(resposta)


if __name__ == "__main__":
    main()
