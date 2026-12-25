import re
from html import escape
from urllib.parse import quote

import streamlit as st

LINK_DO_APP = ""  # cole aqui o link do app para ele ir junto na mensagem

ESTILO = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,800&display=swap');
header[data-testid="stHeader"] { display: none; }
.block-container { max-width: 34rem; padding: 1rem 1rem 4rem; }
.rj { font-family: 'Bricolage Grotesque', system-ui, sans-serif; }
.topo { background: #0B6B4F; color: #fff; border-radius: 24px; padding: 28px 24px; }
.marca { font-size: 2.7rem; line-height: 1; font-weight: 800; margin-bottom: 12px; color: #C8F169; }
.passo { font-size: 1.35rem; font-weight: 800; margin-top: 14px; }
.dica { opacity: .7; font-size: .95rem; }
.pessoa { display: flex; align-items: center; gap: 12px; padding: 12px 0;
  border-bottom: 1px solid rgba(128,128,128,.25); }
.bolinha { width: 40px; height: 40px; border-radius: 50%; background: #C8F169; color: #16211D;
  display: grid; place-items: center; font-weight: 800; flex: none; }
.nome { flex: 1; font-weight: 600; overflow-wrap: anywhere; }
.nota { background: #FFFDF6; color: #16211D; padding: 24px 20px 36px; border-radius: 16px 16px 0 0;
  mask: conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) 50% / 20px 100%; }
.total { font-size: 2.8rem; font-weight: 800; line-height: 1.15; }
.nota hr { border: 0; border-top: 2px dashed #16211D44; margin: 16px 0 4px; }
.pix { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 0; }
.pix strong { font-size: 1.3rem; white-space: nowrap; color: #0B6B4F; }
div[data-testid="stFormSubmitButton"] button, div[data-testid="stLinkButton"] a {
  background: #0B6B4F; color: #fff; border: 0; border-radius: 14px; min-height: 52px; font-weight: 700; }
</style>
"""


def reais(centavos):
    texto = f"{centavos / 100:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def para_centavos(texto):
    """Aceita 150, 150,50, 1.250 ou R$ 20. Devolve None se não entender."""
    limpo = texto.replace("R$", "").replace(" ", "")
    if not limpo:
        return 0
    if "," in limpo or re.fullmatch(r"\d{1,3}(\.\d{3})+", limpo):
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        valor = float(limpo)
    except ValueError:
        return None
    return round(valor * 100) if 0 <= valor <= 1_000_000 else None


def acertar(gastos):
    """Recebe {nome: centavos pagos} e devolve [(quem paga, quem recebe, valor)]."""
    cota, sobra = divmod(sum(gastos.values()), len(gastos))
    saldos = {
        nome: pago - cota - (1 if i < sobra else 0)
        for i, (nome, pago) in enumerate(gastos.items())
    }
    devem = [[n, -s] for n, s in saldos.items() if s < 0]
    recebem = [[n, s] for n, s in saldos.items() if s > 0]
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
    return pagamentos


def exemplo():
    st.session_state.gastos = {"Ana": 15000, "Bruno": 6000, "Caio": 0}


def limpar():
    st.session_state.gastos = {}


def remover():
    st.session_state.gastos.pop(st.session_state.tirar, None)
    st.session_state.tirar = None


def titulo(texto, dica=""):
    st.html(f'<div class="rj passo">{texto}</div><div class="rj dica">{dica}</div>')


st.set_page_config(page_title="Racha Justo", page_icon="🤝")
st.html(ESTILO)
st.session_state.setdefault("gastos", {})
gastos = st.session_state.gastos

st.html(
    '<div class="rj topo"><div class="marca">Racha Justo</div>'
    "Acabou o rolê e ninguém sabe quem deve pra quem? "
    "Diga quanto cada um gastou que a gente faz a conta.</div>"
)

titulo("1. Quem participou?", "Uma pessoa por vez, inclusive quem não pagou nada.")
with st.form("nova", clear_on_submit=True):
    nome = st.text_input("Nome", placeholder="Ex.: Ana", max_chars=30)
    gasto = st.text_input("Quanto gastou (R$)", placeholder="Ex.: 150 (vazio = nada)")
    enviado = st.form_submit_button("Adicionar pessoa", width="stretch")

if enviado:
    nome = " ".join(nome.split())
    nome = nome[:1].upper() + nome[1:]
    centavos = para_centavos(gasto)
    if not nome:
        st.error("Escreva o nome da pessoa.")
    elif centavos is None:
        st.error("Não entendi o valor. Use números, como 150 ou 150,50.")
    else:
        gastos[nome] = gastos.get(nome, 0) + centavos

if not gastos:
    st.button("Ver um exemplo", on_click=exemplo, width="stretch")
    st.stop()

titulo("2. Confira os gastos")
st.html('<div class="rj">' + "".join(
    f'<div class="pessoa"><div class="bolinha">{escape(n[0].upper())}</div>'
    f'<div class="nome">{escape(n)}</div><div>{reais(v)}</div></div>'
    for n, v in gastos.items()
) + "</div>")
st.pills("Errou? Toque no nome para tirar", list(gastos), key="tirar", on_change=remover)

total = sum(gastos.values())
if len(gastos) < 2 or total == 0:
    st.info("Precisa de pelo menos 2 pessoas e de algum gasto para fazer o acerto.")
    st.stop()

pagamentos = acertar(gastos)
cota = reais(round(total / len(gastos)))
linhas = "".join(
    f'<div class="pix"><span><b>{escape(de)}</b> paga para <b>{escape(para)}</b></span>'
    f"<strong>{reais(v)}</strong></div>"
    for de, para, v in pagamentos
) or '<div class="pix">Tudo certo, ninguém deve nada 🎉</div>'

titulo("3. Acerto feito")
st.html(
    f'<div class="rj nota"><div class="dica">Total do rolê</div>'
    f'<div class="total">{reais(total)}</div>'
    f'<div class="dica">{cota} para cada uma das {len(gastos)} pessoas</div><hr>{linhas}</div>'
)

mensagem = ["*Racha Justo*", f"Total: {reais(total)} ({cota} por pessoa)", ""]
mensagem += [f"{de} paga {reais(v)} para {para}" for de, para, v in pagamentos]
if LINK_DO_APP:
    mensagem += ["", f"Faça o seu: {LINK_DO_APP}"]
st.link_button(
    "Mandar no grupo do WhatsApp",
    "https://wa.me/?text=" + quote("\n".join(mensagem)),
    width="stretch",
)
st.button("Começar de novo", on_click=limpar, width="stretch")
