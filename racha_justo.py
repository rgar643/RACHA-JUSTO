from urllib.parse import quote

import streamlit as st


def reais(centavos):
    texto = f"{centavos / 100:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def acertar(gastos):
    """Recebe {nome: centavos pagos} e devolve [(quem paga, quem recebe, valor)]."""
    cota, sobra = divmod(sum(gastos.values()), len(gastos))

    # Quando a divisão não é exata, os primeiros da lista pagam 1 centavo a mais
    saldos = {
        nome: pago - cota - (1 if i < sobra else 0)
        for i, (nome, pago) in enumerate(gastos.items())
    }
    devem = [[nome, -s] for nome, s in saldos.items() if s < 0]
    recebem = [[nome, s] for nome, s in saldos.items() if s > 0]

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


st.set_page_config(page_title="Racha Justo", page_icon="🍖")
st.title("🍖 Racha Justo")
st.write("Coloque todo mundo que participou, mesmo quem não gastou nada.")

tabela = st.data_editor(
    [
        {"Nome": "Ana", "Gastou": 150.0},
        {"Nome": "Bruno", "Gastou": 60.0},
        {"Nome": "Caio", "Gastou": 0.0},
    ],
    num_rows="dynamic",
    column_config={
        "Nome": st.column_config.TextColumn("Nome"),
        "Gastou": st.column_config.NumberColumn(
            "Gastou (R$)", min_value=0.0, default=0.0, format="%.2f"
        ),
    },
)

# Nomes repetidos são somados (a mesma pessoa pagou mais de uma coisa)
gastos = {}
for linha in tabela:
    nome = str(linha.get("Nome") or "").strip()
    valor = linha.get("Gastou") or 0
    if valor != valor:  # célula vazia pode vir como NaN
        valor = 0
    if nome:
        gastos[nome] = gastos.get(nome, 0) + round(valor * 100)

if len(gastos) < 2:
    st.info("Coloque pelo menos 2 pessoas.")
    st.stop()

total = sum(gastos.values())
col1, col2 = st.columns(2)
col1.metric("Total do rolê", reais(total))
col2.metric("Cada um", reais(round(total / len(gastos))))

pagamentos = acertar(gastos)
if not pagamentos:
    st.success("Tudo certo, ninguém deve nada! 🎉")
    st.stop()

st.subheader("Quem paga quem")
linhas = [f"{de} paga {reais(v)} pra {para}" for de, para, v in pagamentos]
for linha in linhas:
    st.write("💸 " + linha)

mensagem = "\n".join(["🍖 Racha Justo", f"Total: {reais(total)}", *linhas])
st.link_button("Mandar no WhatsApp", "https://wa.me/?text=" + quote(mensagem))
