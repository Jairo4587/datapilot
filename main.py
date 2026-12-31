"""Ponto de entrada alternativo do DataPilot.

Prepara os dados e imprime o resumo das métricas. Para o painel
interativo, use: streamlit run src/app.py
"""

from src.metrics import resumo_geral
from src.preprocess import preparar

if __name__ == "__main__":
    df = preparar()
    resumo = resumo_geral(df)
    for chave, valor in resumo.items():
        print(f"{chave}: {valor}")
