"""ETL do DataPilot — prepara a base de vendas.

Lê data/sales.csv, converte as datas, padroniza o status, remove
duplicados e cria a coluna de receita. Salva o arquivo limpo em
data_processed/sales_clean.csv, com ';' como separador e ',' como
decimal, e lê o arquivo do mesmo jeito no resto do projeto.

Uso:
    python -m src.preprocess
"""

from pathlib import Path

import pandas as pd

ARQUIVO_ORIGEM = Path("data/sales.csv")
PASTA_SAIDA = Path("data_processed")
ARQUIVO_TRATADO = PASTA_SAIDA / "sales_clean.csv"


def preparar(arquivo_origem=ARQUIVO_ORIGEM):
    df = pd.read_csv(arquivo_origem)
    print(f"Extração concluída: {len(df)} registros e {len(df.columns)} colunas")

    # Remove pedidos duplicados.
    df = df.drop_duplicates().copy()

    # Limpa os textos e converte os tipos.
    colunas_texto = ["pedido_id", "produto", "categoria", "cliente_id",
                     "cidade", "canal", "status"]
    for coluna in colunas_texto:
        df[coluna] = df[coluna].astype("string").str.strip()

    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce")
    df["preco_unitario"] = pd.to_numeric(df["preco_unitario"], errors="coerce")

    # Descarta linhas sem os campos essenciais ou com valores inválidos.
    linhas_antes = len(df)
    df = df.dropna(subset=["pedido_id", "data", "quantidade", "preco_unitario"])
    df = df[(df["quantidade"] > 0) & (df["preco_unitario"] > 0)].copy()
    print(f"Registros removidos por campos inválidos: {linhas_antes - len(df)}")

    # Padroniza o status: a base traz 'concluido', 'CONCLUIDO', 'Concluido',
    # 'cancelado' e 'Cancelado' para o mesmo significado.
    df["status"] = df["status"].str.casefold().replace(
        {"concluído": "concluido"}
    )

    # Colunas derivadas: mês e receita do pedido.
    df["mes"] = df["data"].dt.to_period("M").astype("string")
    df["receita"] = df["quantidade"] * df["preco_unitario"]

    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    df.to_csv(ARQUIVO_TRATADO, index=False, sep=";",
              decimal=",", date_format="%Y-%m-%d")
    print(f"Carga concluída: {ARQUIVO_TRATADO} ({len(df)} registros)")
    return df


if __name__ == "__main__":
    preparar()
