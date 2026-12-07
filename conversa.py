import json
import os
import re

import requests

import metricas as m


FERRAMENTAS = {
    "receita_total": (m.receita_total, "Receita total dos pedidos concluídos", m.moeda),
    "pedidos": (m.pedidos, "Quantidade de pedidos concluídos", str),
    "ticket_medio": (m.ticket_medio, "Valor médio por pedido concluído", m.moeda),
    "clientes_unicos": (m.clientes_unicos, "Clientes distintos com compra concluída", str),
    "receita_por_cliente": (m.receita_por_cliente, "Receita média por cliente que comprou", m.moeda),
    "taxa_cancelamento": (m.taxa_cancelamento, "Percentual de pedidos cancelados sobre todos os pedidos",
                         lambda v: f"{m.numero(v)}%"),
    "receita_mensal": (m.receita_mensal, "Receita dos pedidos concluídos por mês",
                       lambda meses: "\n".join(f"- {mes}: {m.moeda(v)}" for mes, v in meses.items())),
}


def esquemas(categorias):
    parametros = {"type": "object", "properties": {"categoria": {
        "type": "string", "enum": categorias,
        "description": "Informe apenas se a pergunta especificar uma categoria do filtro ativo."
    }}, "additionalProperties": False}
    return [{"type": "function", "function": {"name": nome, "description": descricao,
            "parameters": parametros}} for nome, (_, descricao, _) in FERRAMENTAS.items()]


def executar(vendas, chamada):
    funcao = chamada["function"]
    argumentos = json.loads(funcao["arguments"])
    if not isinstance(argumentos, dict) or argumentos.keys() - {"categoria"}:
        raise ValueError("Parâmetros inválidos")
    categoria = argumentos.get("categoria")
    if categoria is not None:
        if categoria not in vendas["categoria"].unique():
            raise ValueError("Categoria fora do filtro")
        vendas = vendas.loc[vendas["categoria"].eq(categoria)]
    calcular, descricao, formatar = FERRAMENTAS[funcao["name"]]
    valor = calcular(vendas)
    escopo = f" ({categoria})" if categoria else ""
    resultado = formatar(valor) if valor is not None else "sem base para calcular"
    return f"{descricao}{escopo}: {resultado}"


def consultar(mensagens, **opcoes):
    resposta = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"},
        json={"model": os.getenv("OPENROUTER_MODEL") or "openrouter/free",
              "messages": mensagens, **opcoes}, timeout=(10, 60),
    )
    if resposta.status_code in (401, 403):
        raise RuntimeError("Confira a chave do OpenRouter no arquivo .env.")
    if resposta.status_code == 429:
        raise RuntimeError("O OpenRouter atingiu o limite de uso. Tente novamente mais tarde.")
    resposta.raise_for_status()
    return resposta.json()["choices"][0]["message"]


def responder(vendas, historico):
    categorias = sorted(vendas["categoria"].unique().tolist())
    mensagens = [{"role": "system", "content":
        "Responda em português. Consulte ferramentas para cada indicador solicitado. "
        "Só há dados para as categorias ativas: " + ", ".join(categorias) +
        ". Se a pergunta exigir cálculo, período ou filtro indisponível, peça outra pergunta. "
        "Jamais estime valores. Use o histórico para entender referências."}, *historico[-12:]]
    try:
        escolha = consultar(mensagens, tools=esquemas(categorias), tool_choice="auto")
        chamadas = escolha.get("tool_calls") or []
        if not chamadas:
            return "Posso consultar receita, pedidos, ticket médio, clientes e cancelamentos. Qual indicador você quer ver?"
        resultados = [executar(vendas, chamada) for chamada in chamadas]
    except (ValueError, TypeError, KeyError, IndexError, requests.RequestException) as erro:
        raise RuntimeError("Não foi possível consultar o indicador. Tente novamente ou reformule a pergunta.") from erro

    evidencia = "\n\n".join(resultados)
    mensagens.append({"role": "assistant", "content": None, "tool_calls": chamadas})
    mensagens.extend({"role": "tool", "tool_call_id": chamada["id"], "content": resultado}
                     for chamada, resultado in zip(chamadas, resultados))
    mensagens.append({"role": "user", "content":
        "Resuma em uma frase curta o significado dos indicadores consultados, sem quantificá-los. "
        "Os resultados numéricos já serão exibidos pelo aplicativo."})
    try:
        frase = consultar(mensagens).get("content")
        if isinstance(frase, str) and frase.strip() and not re.search(r"\d", frase):
            return evidencia + "\n\n" + frase.strip()
    except (RuntimeError, requests.RequestException, ValueError, KeyError, IndexError):
        pass  # Os resultados locais continuam disponíveis se a explicação falhar.
    return evidencia
