import streamlit as st
import sqlite3
import pandas as pd
import re
from datetime import datetime
from streamlit_autorefresh import st_autorefresh
import streamlit.components.v1 as components

# -------------------------
# BANCO DE DADOS
# -------------------------

conn = sqlite3.connect("pedidos.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER,
    nome TEXT,
    telefone TEXT,
    endereco TEXT,
    lanche TEXT,
    bebida TEXT,
    batata TEXT,
    preco REAL,
    pagamento TEXT,
    status TEXT,
    data TEXT,
    tipo TEXT
)
""")

# -------------------------
# MODO DEV
# -------------------------

st.sidebar.markdown("---")

senha_dev = st.sidebar.text_input("🔐 Senha modo dev", type="password")
modo_dev = senha_dev == "1234"

if modo_dev:
    st.sidebar.success("Modo desenvolvedor ativado")
    if st.sidebar.button("🗑️ Limpar banco"):
        cursor.execute("DELETE FROM pedidos")
        cursor.execute("DELETE FROM sqlite_sequence WHERE name='pedidos'")
        conn.commit()
        st.sidebar.success("Banco limpo!")

# -------------------------
# CONTROLE DE ACESSO
# -------------------------

modo = st.sidebar.selectbox(
    "Modo de acesso",
    ["Cliente", "Cozinha", "Relatório"]
)

senha = ""
if modo in ["Cozinha", "Relatório"]:
    senha = st.sidebar.text_input("🔐 Senha", type="password")

# -------------------------
# CARRINHO
# -------------------------

if "carrinho" not in st.session_state:
    st.session_state.carrinho = []

# -------------------------
# CARDÁPIO
# -------------------------

menu_lanches = {
    "X-Burger": 15,
    "X-Salada": 18,
    "X-Bacon": 20,
    "X-Tudo": 25
}

menu_bebidas = {
    "Coca-Cola": 6,
    "Guaraná": 5,
    "Suco": 7,
    "Água": 4
}

menu_batatas = {
    "Batata P": 8,
    "Batata G": 12
}

# -------------------------
# FUNÇÕES
# -------------------------

def formatar_telefone(telefone):
    numeros = re.sub(r"\D", "", telefone)
    if len(numeros) == 11:
        return f"({numeros[:2]}) {numeros[2:7]}-{numeros[7:]}"
    return telefone

# -------------------------
# CLIENTE
# -------------------------

if modo == "Cliente":

    st.title("🍔 Hamburgueria Univesp")

    tipo_pedido = st.radio("Tipo de pedido", ["Entrega", "Retirada"])

    nome = st.text_input("Nome do cliente")
    telefone_input = st.text_input("Telefone")

    if tipo_pedido == "Entrega":
        endereco = st.text_area("Endereço de entrega")
    else:
        endereco = "Retirada no local"

    telefone = formatar_telefone(telefone_input)

    pagamento = st.selectbox(
        "Forma de pagamento",
        ["Dinheiro", "Cartão de Crédito", "Cartão de Débito", "Pix"]
    )

    lanche = st.selectbox(
        "Hambúrguer",
        list(menu_lanches.keys()),
        format_func=lambda x: f"{x} - R$ {menu_lanches[x]:.2f}"
    )

    bebida = st.selectbox(
        "Bebida",
        ["Sem bebida"] + list(menu_bebidas.keys()),
        format_func=lambda x: "Sem bebida" if x == "Sem bebida" else f"{x} - R$ {menu_bebidas[x]:.2f}"
    )
    preco_bebida = 0 if bebida == "Sem bebida" else menu_bebidas[bebida]

    batata = st.selectbox(
        "Batata",
        ["Sem batata"] + list(menu_batatas.keys()),
        format_func=lambda x: "Sem batata" if x == "Sem batata" else f"{x} - R$ {menu_batatas[x]:.2f}"
    )
    preco_batata = 0 if batata == "Sem batata" else menu_batatas[batata]

    taxa_entrega = 0
    tempo_entrega = ""

    if tipo_pedido == "Entrega":
        endereco_lower = endereco.lower()

        if "centro" in endereco_lower:
            taxa_entrega = 3
        elif "zona sul" in endereco_lower:
            taxa_entrega = 5
        else:
            taxa_entrega = 7

        tempo_entrega = "30 a 50 minutos"

    preco_total = menu_lanches[lanche] + preco_bebida + preco_batata

    if preco_total >= 120 and tipo_pedido == "Entrega":
        taxa_entrega = 0

    preco_total += taxa_entrega

    st.write(f"💰 Total: R$ {preco_total:.2f}")

    if tipo_pedido == "Entrega":
        if taxa_entrega == 0:
            st.success("🎁 Frete grátis!")
        else:
            st.write(f"🚚 Taxa: R$ {taxa_entrega:.2f}")
        st.write(f"⏱️ Tempo: {tempo_entrega}")

    if st.button("Adicionar ao carrinho"):
        st.session_state.carrinho.append({
            "lanche": lanche,
            "bebida": bebida,
            "batata": batata,
            "preco": preco_total
        })
        st.success("Adicionado!")

    st.subheader("Carrinho")

    total = 0
    for i, item in enumerate(st.session_state.carrinho):
        st.write(f"""
🍔 {item['lanche']}  
🥤 {item['bebida']}  
🍟 {item['batata']}  
💰 Total item: R$ {item['preco']:.2f}
""")
        if st.button("❌", key=f"remover_{i}"):
            st.session_state.carrinho.pop(i)
            st.rerun()
        total += item["preco"]

    if total > 0:
        st.write(f"Total carrinho: R$ {total:.2f}")
    else:
        st.info("Seu carrinho está vazio 🛒")

    if "pedido_enviado" not in st.session_state:
        st.session_state.pedido_enviado = False

    if st.button("Finalizar pedido"):

        numeros_tel = re.sub(r"\D", "", telefone_input)

        if nome.strip() == "" or telefone_input.strip() == "":
            st.warning("Preencha os dados")

        elif not re.fullmatch(r"\d{11}", numeros_tel):
            st.warning("Telefone inválido!")

        elif tipo_pedido == "Entrega" and len(endereco.strip()) < 10:
            st.warning("Endereço muito curto!")

        elif len(st.session_state.carrinho) == 0:
            st.warning("Carrinho vazio!")

        else:
            pedido_id = int(datetime.now().timestamp())

            for item in st.session_state.carrinho:
                cursor.execute(
                    """INSERT INTO pedidos 
                    (pedido_id, nome, telefone, endereco, lanche, bebida, batata, preco, pagamento, status, data, tipo)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        pedido_id,
                        nome,
                        telefone,
                        endereco,
                        item["lanche"],
                        item["bebida"],
                        item["batata"],
                        item["preco"],
                        pagamento,
                        "Em preparo",
                        datetime.now().strftime("%d/%m/%Y"),
                        tipo_pedido
                    )
                )

            conn.commit()
            st.session_state.carrinho = []
            st.session_state.pedido_enviado = True

    if st.session_state.get("pedido_enviado"):
        components.html("""
        <div id="popup" style="
            position: fixed;
            top: -100px;
            right: 20px;
            background-color: #4CAF50;
            color: white;
            padding: 20px;
            border-radius: 10px;
            font-size: 18px;
            transition: top 0.5s ease;
            z-index: 1000;">
            ✅ Pedido enviado com sucesso!
        </div>

        <script>
        let popup = document.getElementById("popup");

        setTimeout(() => {
            popup.style.top = "20px";
        }, 100);

        setTimeout(() => {
            popup.style.top = "-100px";
        }, 3000);
        </script>
        """, height=120)

        st.session_state.pedido_enviado = False

# -------------------------
# COZINHA
# -------------------------

if modo == "Cozinha":

    if senha != "1234":
        st.warning("Acesso restrito")
        st.stop()

    st.title("👨‍🍳 Cozinha")

    st_autorefresh(interval=5000, key="refresh")

    df = pd.read_sql_query("SELECT * FROM pedidos", conn)

    pedidos_agrupados = df.groupby("pedido_id")

    for pedido_id, grupo in pedidos_agrupados:

        st.markdown("---")

        col1, col2, col3 = st.columns([3,1,1])

        with col1:
            st.write(f"📦 Pedido #{pedido_id}")
            st.write(f"👤 Cliente: {grupo.iloc[0]['nome']}")
            st.write(f"📍 {grupo.iloc[0]['endereco']}")

            for _, item in grupo.iterrows():
                st.write(f"🍔 {item['lanche']} | 🥤 {item['bebida']} | 🍟 {item['batata']}")

            total = grupo["preco"].sum()
            st.write(f"💰 Total: R$ {total:.2f}")

        with col2:
            status = grupo.iloc[0]["status"]
            st.write(f"📌 {status}")

        with col3:
            if status == "Em preparo":
                if st.button("✅ Pronto", key=f"pronto_{pedido_id}"):
                    cursor.execute("UPDATE pedidos SET status=? WHERE pedido_id=?", ("Pronto", pedido_id))
                    conn.commit()
                    st.rerun()

            elif status == "Pronto":
                if st.button("🚚 Entregue", key=f"entregue_{pedido_id}"):
                    cursor.execute("UPDATE pedidos SET status=? WHERE pedido_id=?", ("Entregue", pedido_id))
                    conn.commit()
                    st.rerun()

# -------------------------
# RELATÓRIO
# -------------------------

if modo == "Relatório":

    if senha != "1234":
        st.warning("Acesso restrito")
        st.stop()

    st.title("📊 Relatório")

    df = pd.read_sql_query("SELECT * FROM pedidos", conn)
    df["preco"] = pd.to_numeric(df["preco"], errors="coerce")

    st.dataframe(df)

    resumo = df.groupby("data").agg(
        total_vendas=("preco", "sum"),
        quantidade_pedidos=("pedido_id", "nunique")
    ).reset_index()

    resumo.columns = ["Data", "Total de Vendas", "Quantidade de Pedidos"]

    st.subheader("Resumo por dia")
    st.write(resumo)

    st.subheader("📈 Vendas por dia")
    st.bar_chart(resumo.set_index("Data")["Total de Vendas"])

    st.subheader("📦 Quantidade de pedidos por dia")
    st.bar_chart(resumo.set_index("Data")["Quantidade de Pedidos"])

    col1, col2 = st.columns(2)

    with col1:
        st.metric("💰 Faturamento total", f"R$ {df['preco'].sum():.2f}")

    with col2:
        st.metric("📦 Total de pedidos", df["pedido_id"].nunique())