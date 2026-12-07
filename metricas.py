def concluidos(vendas):
    return vendas.loc[vendas["status"].eq("concluido")]


def receita_total(vendas):
    return round(float(concluidos(vendas)["receita"].sum()), 2)


def pedidos(vendas):
    return int(concluidos(vendas)["pedido_id"].nunique())


def clientes_unicos(vendas):
    return int(concluidos(vendas)["cliente_id"].nunique())


def ticket_medio(vendas):
    quantidade = pedidos(vendas)
    return round(receita_total(vendas) / quantidade, 2) if quantidade else None


def receita_por_cliente(vendas):
    clientes = clientes_unicos(vendas)
    return round(receita_total(vendas) / clientes, 2) if clientes else None


def taxa_cancelamento(vendas):
    total = vendas["pedido_id"].nunique()
    cancelados = vendas.loc[vendas["status"].eq("cancelado"), "pedido_id"].nunique()
    return round(100 * cancelados / total, 2) if total else None


def receita_mensal(vendas):
    meses = sorted(vendas["data"].dt.strftime("%Y-%m").unique())
    compras = concluidos(vendas)
    totais = compras.groupby(compras["data"].dt.strftime("%Y-%m"))["receita"].sum()
    return totais.reindex(meses, fill_value=0).round(2).to_dict()


def numero(valor):
    return f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))


def moeda(valor):
    return "—" if valor is None else f"R$ {numero(valor)}"
