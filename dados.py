from pathlib import Path

import pandas as pd


PASTA = Path(__file__).resolve().parent / "data"
BRUTO = PASTA / "sales.csv"
LIMPO = PASTA / "sales_limpo.csv"


def preparar(origem=BRUTO, destino=LIMPO):
    vendas = pd.read_csv(origem)
    vendas["data"] = pd.to_datetime(vendas["data"], format="%Y-%m-%d")
    vendas["status"] = (vendas["status"].str.strip().str.casefold()
                        .str.normalize("NFKD").str.encode("ascii", "ignore").str.decode("ascii"))
    vendas = vendas.drop_duplicates().copy()
    if not vendas["status"].isin(["concluido", "cancelado"]).all():
        raise ValueError("A base contém status de pedido desconhecido.")
    if vendas["pedido_id"].duplicated().any():
        raise ValueError("Há registros diferentes para o mesmo pedido.")
    centavos = (vendas["preco_unitario"] * 100).round().astype("int64")
    vendas["receita"] = centavos * vendas["quantidade"] / 100
    vendas.to_csv(destino, sep=";", decimal=",", float_format="%.2f", index=False)


def carregar():
    return pd.read_csv(LIMPO, sep=";", decimal=",", parse_dates=["data"])


if __name__ == "__main__":
    preparar()
    print(f"Base preparada em {LIMPO}")
