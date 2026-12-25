import re
import uuid
from html import escape
from urllib.parse import quote

import streamlit as st

LINK_DO_APP = ""  # cole aqui o link do app para ele ir junto na mensagem

ESTILO = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&display=swap');
header[data-testid="stHeader"] { display: none; }
.block-container { max-width: 34rem; padding: 1rem 1rem 4rem; }
.rj { font-family: 'Bricolage Grotesque', system-ui, sans-serif; color: #15171C; }
.topo { background: #FFE14D; border-radius: 28px; padding: 26px 22px; }
.marca { font-size: 2.8rem; line-height: 1; font-weight: 800; margin-bottom: 10px; }
.item { display: flex; justify-content: space-between; gap: 12px; padding: 12px 16px;
  background: #F6F5FB; border-radius: 16px; margin-bottom: 8px; overflow-wrap: anywhere; }
.item small { display: block; opacity: .65; }
.item strong { white-space: nowrap; }
.nota { background: #F1EEFF; padding: 24px 20px 38px; border-radius: 20px 20px 0 0;
  mask: conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) 50% / 20px 100%; }
.total { font-size: 2.8rem; font-weight: 800; line-height: 1.15; }
.nota hr { border: 0; border-top: 2px dashed #5B3DF555; margin: 16px 0 6px; }
.pix { display: flex; justify-content: space-between; gap: 12px; padding: 10px 0; }
.pix strong { font-size: 1.3rem; color: #5B3DF5; white-space: nowrap; }
button, div[data-testid="stLinkButton"] a { border-radius: 14px !important; min-height: 46px; }
</style>
"""


def reais(centavos):
    texto = f"{centavos / 100:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def para_centavos(texto):
    """Aceita 150, 150,50, 1.250 ou R$ 20. Devolve None se não entender."""
    limpo = texto.replace("R$", "").replace(" ", "")
    if "," in limpo or re.fullmatch(r"\d{1,3}(\.\d{3})+", limpo):
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        valor = float(limpo)
    except ValueError:
        return None
    return round(valor * 100) if 0 < valor <= 1_000_000 else None


def calcular(pessoas, gastos):
    """Devolve a parte de cada um e a lista de pagamentos."""
    parte = {p: 0 for p in pessoas}
    saldo = {p: 0 for p in pessoas}
    for g in gastos:
        cota, sobra = divmod(g["valor"], len(g["dividiu"]))
        saldo[g["pagou"]] += g["valor"]
        for i, p in enumerate(g["dividiu"]):
            valor = cota + (1 if i < sobra else 0)
            parte[p] += valor
            saldo[p] -= valor
    devem = [[p, -s] for p, s in saldo.items() if s < 0]
    recebem = [[p, s] for p, s in saldo.items() if s > 0]
    pagamentos = []
    while devem and recebem:
        valor = min(devem[0][1], recebem[0][1])
        pagamentos.append((devem[0][0], recebem[0][0], valor))
        devem[0][1] -= valor
        recebem[0][1] -= valor
        if devem[0][1] == 0:
            devem.pop(0)
        if recebem[0][1] == 0:
            recebem.pop(0)
    return parte, pagamentos


def novo_gasto(nome, valor, pagou, dividiu):
    return {"id": uuid.uuid4().hex, "nome": nome, "valor": valor,
            "pagou": pagou, "dividiu": dividiu}


def exemplo():
    st.session_state.pessoas = ["Ana", "Bruno", "Caio"]
    st.session_state.gastos = [
        novo_gasto("Carne", 15000, "Ana", ["Ana", "Bruno", "Caio"]),
        novo_gasto("Cerveja", 6000, "Bruno", ["Ana", "Bruno"]),
    ]


def limpar():
    st.session_state.pessoas = []
    st.session_state.gastos = []


def tirar_pessoa():
    nome = st.session_state.tirar_pessoa
    if not nome:
        return
    st.session_state.pessoas.remove(nome)
    restantes = []
    for g in st.session_state.gastos:
        g["dividiu"] = [p for p in g["dividiu"] if p != nome]
        if g["pagou"] != nome and g["dividiu"]:
            restantes.append(g)
    st.session_state.gastos = restantes
    st.session_state.tirar_pessoa = None


def tirar_gasto():
    escolhido = st.session_state.tirar_gasto
    st.session_state.gastos = [g for g in st.session_state.gastos if g["id"] != escolhido]
    st.session_state.tirar_gasto = None


def cartao(titulo, detalhe, valor):
    return (f'<div class="item"><div><b>{escape(titulo)}</b><small>{escape(detalhe)}</small></div>'
            f"<strong>{valor}</strong></div>")


st.set_page_config(page_title="Racha Justo", page_icon="🤝")
st.html(ESTILO)
st.session_state.setdefault("pessoas", [])
st.session_state.setdefault("gastos", [])
pessoas = st.session_state.pessoas

st.html('<div class="rj topo"><div class="marca">Racha Justo</div>'
        "Cada um paga só o que é seu. Quem não bebeu, não paga cerveja.</div>")
st.button("✨ Ver um exemplo", on_click=exemplo, width="stretch")
galera, contas, acerto = st.tabs(["👥 Galera", "🧾 Gastos", "💸 Acerto"])

with galera:
    with st.form("pessoas_form", clear_on_submit=True):
        nomes = st.text_input("Quem foi?", placeholder="Ana, Bruno, Caio")
        if st.form_submit_button("Adicionar", type="primary", width="stretch"):
            for nome in nomes.split(","):
                nome = " ".join(nome.split())[:30]
                nome = nome[:1].upper() + nome[1:]
                if nome and nome.lower() not in [p.lower() for p in pessoas]:
                    pessoas.append(nome)
    if pessoas:
        st.pills("Toque para tirar alguém", pessoas, key="tirar_pessoa", on_change=tirar_pessoa)
    else:
        st.info("Escreva os nomes separados por vírgula.")

with contas:
    if len(pessoas) < 2:
        st.info("Primeiro adicione pelo menos 2 pessoas na aba Galera.")
    else:
        with st.form("gasto_form", clear_on_submit=True):
            oque = st.text_input("O que foi?", placeholder="Carne, gelo, Uber...", max_chars=40)
            quanto = st.text_input("Quanto custou?", placeholder="150,00")
            pagou = st.selectbox("Quem pagou?", pessoas)
            dividiu = st.pills("Quem divide?", pessoas, selection_mode="multi", default=pessoas)
            if st.form_submit_button("Lançar gasto", type="primary", width="stretch"):
                valor = para_centavos(quanto)
                if valor is None:
                    st.error("Escreva um valor, como 150 ou 150,50.")
                elif not dividiu:
                    st.error("Marque quem divide esse gasto.")
                else:
                    st.session_state.gastos.append(
                        novo_gasto(oque.strip() or "Gasto", valor, pagou, list(dividiu)))
    gastos = st.session_state.gastos
    if gastos:
        st.html('<div class="rj">' + "".join(
            cartao(g["nome"], f'{g["pagou"]} pagou. Divide: {", ".join(g["dividiu"])}',
                   reais(g["valor"])) for g in gastos) + "</div>")
        rotulos = {g["id"]: f'{g["nome"]} ({reais(g["valor"])})' for g in gastos}
        st.pills("Toque para apagar um gasto", list(rotulos), format_func=rotulos.get,
                 key="tirar_gasto", on_change=tirar_gasto)

with acerto:
    gastos = st.session_state.gastos
    if not gastos:
        st.info("Lance um gasto para ver o acerto.")
    else:
        parte, pagamentos = calcular(pessoas, gastos)
        total = sum(g["valor"] for g in gastos)
        linhas = "".join(
            f'<div class="pix"><span><b>{escape(de)}</b> paga para <b>{escape(para)}</b></span>'
            f"<strong>{reais(v)}</strong></div>" for de, para, v in pagamentos
        ) or '<div class="pix">Tudo certo, ninguém deve nada 🎉</div>'
        st.html(f'<div class="rj nota">Total do rolê<div class="total">{reais(total)}</div>'
                f"<hr>{linhas}</div>")

        with st.expander("Quanto ficou a parte de cada um"):
            st.html('<div class="rj">' + "".join(
                cartao(p, "consumiu", reais(v)) for p, v in parte.items()) + "</div>")

        mensagem = ["*Racha Justo*", f"Total: {reais(total)}", ""]
        mensagem += [f"{de} paga {reais(v)} para {para}" for de, para, v in pagamentos]
        for nome in dict.fromkeys(para for _, para, _ in pagamentos):
            chave = st.text_input(f"Chave Pix de {nome} (opcional)", key=f"pix_{nome}")
            if chave:
                mensagem.append(f"Pix de {nome}: {chave}")
        if LINK_DO_APP:
            mensagem += ["", f"Faça o seu: {LINK_DO_APP}"]
        st.link_button("Mandar no WhatsApp", "https://wa.me/?text=" + quote("\n".join(mensagem)),
                       type="primary", width="stretch")
        st.button("Começar de novo", on_click=limpar, width="stretch")

with st.expander("📲 Como instalar no celular"):
    st.markdown(
        "Se abriu pelo Instagram ou TikTok, primeiro escolha **abrir no navegador**.\n\n"
        "**Android (Chrome):** toque nos três pontinhos, role o menu e escolha **Instalar e criar atalho** (ou **Adicionar à tela inicial**).\n\n"
        "**iPhone (Safari):** toque em compartilhar (pode estar dentro do ⋯) e em **Adicionar à Tela de Início**."
    )
