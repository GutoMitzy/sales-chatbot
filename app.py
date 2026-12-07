import os

import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

import metricas as m
from conversa import responder
from dados import LIMPO, carregar


load_dotenv()
st.set_page_config(page_title="Data Pilot · Vendas", page_icon="🌿", layout="wide")


@st.cache_data
def base(modificacao):
    return carregar()


def painel(vendas):
    st.header("Visão das vendas")
    cards = st.columns(4)
    for coluna, (rotulo, valor) in zip(cards, [
        ("Receita total", m.moeda(m.receita_total(vendas))),
        ("Pedidos concluídos", m.pedidos(vendas)),
        ("Ticket médio", m.moeda(m.ticket_medio(vendas))),
        ("Receita por cliente", m.moeda(m.receita_por_cliente(vendas))),
    ]):
        coluna.metric(rotulo, valor, border=True)

    with st.container(border=True):
        st.subheader("Receita por mês")
        serie = m.receita_mensal(vendas)
        fig = go.Figure(go.Bar(x=list(serie), y=list(serie.values()),
                        marker_color="#16845D", marker_cornerradius=6,
                        customdata=[m.moeda(v) for v in serie.values()],
                        hovertemplate="%{x}<br>%{customdata}<extra></extra>"))
        fig.update_layout(height=330, margin=dict(l=8, r=8, t=12, b=8),
                          bargap=0.36, xaxis_type="category", yaxis_title="Receita (R$)")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption(f"{m.clientes_unicos(vendas)} clientes com compras concluídas · "
               f"{m.numero(m.taxa_cancelamento(vendas))}% de pedidos cancelados")


def chat(vendas, filtro):
    st.header("Converse com os dados")
    st.caption("Experimente perguntar “Qual foi a receita média por cliente?”")
    historico = st.session_state.setdefault("conversas", {}).setdefault(filtro, [])
    for mensagem in historico:
        st.chat_message(mensagem["role"]).write(mensagem["content"])

    habilitado = bool(os.getenv("OPENROUTER_API_KEY"))
    if not habilitado:
        st.info("Para conversar, configure OPENROUTER_API_KEY no .env e reinicie o Streamlit.")
    pergunta = st.chat_input("Pergunte sobre as vendas…", disabled=not habilitado)
    if pergunta:
        atual = {"role": "user", "content": pergunta}
        st.chat_message("user").write(pergunta)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Consultando os indicadores…"):
                    resposta = responder(vendas, [*historico, atual])
            except RuntimeError as erro:
                st.error(str(erro))
                return
            st.write(resposta)
        historico.extend([atual, {"role": "assistant", "content": resposta}])


st.title("🌿 Data Pilot")
vendas = base(LIMPO.stat().st_mtime_ns)
menu, filtros = st.columns([1, 2])
pagina = menu.radio("Navegação", ["Painel", "Conversa"], horizontal=True)
categorias = filtros.multiselect("Categorias", sorted(vendas["categoria"].unique()),
                                 placeholder="Todas as categorias")
if categorias:
    vendas = vendas[vendas["categoria"].isin(categorias)]
st.divider()
if pagina == "Painel":
    painel(vendas)
else:
    chat(vendas, tuple(sorted(categorias)))
