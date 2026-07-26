import streamlit as st
import pandas as pd
import sqlite3
import pdfplumber
from datetime import datetime

# --- CONFIGURAÇÃO DA BASE DE DADOS ---
def criar_conexao():
    conexao = sqlite3.connect("financas.db")
    return conexao

def inicializar_banco():
    conexao = criar_conexao()
    cursor = conexao.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT NOT NULL,
            descricao TEXT NOT NULL,
            valor REAL NOT NULL,
            categoria TEXT NOT NULL,
            pagamento TEXT NOT NULL,
            cartao_usado TEXT,
            data_compra DATE NOT NULL,
            mes_vencimento TEXT NOT NULL
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cartoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            limite REAL NOT NULL,
            dia_fecho INTEGER NOT NULL,
            dia_vencimento INTEGER NOT NULL
        )
    """)
    
    conexao.commit()
    conexao.close()

inicializar_banco()

# --- INTERFACE GRÁFICA (MOBILE-FIRST) ---
st.set_page_config(page_title="Meu Bolso", layout="centered")

st.title("💰 Meu Bolso - Finanças Pessoais")
st.write("Sistema de controlo financeiro pessoal.")

# Menu de navegação completo
menu = st.radio("Navegação", ["Registar Transação", "Importar PDF", "Gerir Cartões", "Resumo e Relatório"], horizontal=True)

# --- SECÇÃO 1: REGISTAR TRANSAÇÃO ---
if menu == "Registar Transação":
    st.subheader("Nova Transação")
    
    st.write("📸 **Registo Inteligente por Foto**")
    foto_cupom = st.file_uploader("Carregar foto do cupom fiscal", type=["jpg", "jpeg", "png"])
    
    if foto_cupom is not None:
        st.success("Foto carregada com sucesso!")
        st.image(foto_cupom, caption="Cupom Fiscal Enviado", use_container_width=True)

    conexao = criar_conexao()
    df_cartoes = pd.read_sql_query("SELECT nome FROM cartoes", conexao)
    conexao.close()
    
    lista_cartoes = df_cartoes["nome"].tolist() if not df_cartoes.empty else ["Nenhum cartão registado"]

    with st.form("form_transacao", clear_on_submit=True):
        tipo = st.selectbox("Tipo", ["Despesa", "Receita"])
        descricao = st.text_input("Descrição (ex: Supermercado, Salário)")
        valor = st.number_input("Valor", min_value=0.01, format="%.2f")
        categoria = st.selectbox("Categoria", ["Alimentação", "Transporte", "Moradia", "Lazer", "Salário", "Outros"])
        pagamento = st.selectbox("Forma de Pagamento", ["Dinheiro / Pix", "Cartão de Crédito"])
        
        cartao_usado = "-"
        if pagamento == "Cartão de Crédito":
            cartao_usado = st.selectbox("Selecionar Cartão", lista_cartoes)
            
        data_compra = st.date_input("Data da Compra / Movimento", datetime.today())
        mes_vencimento = st.text_input("Mês de Vencimento (ex: 2026-08 para Agosto)", datetime.today().strftime("%Y-%m"))
        
        submitted = st.form_submit_button("Guardar Transação")
        
        if submitted:
            conexao = criar_conexao()
            cursor = conexao.cursor()
            cursor.execute("""
                INSERT INTO transacoes (tipo, descricao, valor, categoria, pagamento, cartao_usado, data_compra, mes_vencimento)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (tipo, descricao, valor, categoria, pagamento, cartao_usado, data_compra, mes_vencimento))
            conexao.commit()
            conexao.close()
            
            st.success("Transação guardada com sucesso!")

# --- SECÇÃO 2: IMPORTAR PDF ---
elif menu == "Importar PDF":
    st.subheader("📄 Importar Fatura ou Extrato em PDF")
    uploaded_file = st.file_uploader("Escolher ficheiro PDF", type=["pdf"])
    
    if uploaded_file is not None:
        st.success("Ficheiro carregado com sucesso!")
        dados_extraidos = []
        with pdfplumber.open(uploaded_file) as pdf:
            for num_pagina, pagina in enumerate(pdf.pages):
                texto = pagina.extract_text()
                if texto:
                    for linha in texto.split("\n"):
                        dados_extraidos.append({"Página": num_pagina + 1, "Texto da Linha": linha})
                        
        if dados_extraidos:
            st.dataframe(pd.DataFrame(dados_extraidos), use_container_width=True)

# --- SECÇÃO 3: GERIR CARTÕES ---
elif menu == "Gerir Cartões":
    st.subheader("💳 Gestão de Cartões de Crédito")
    
    with st.form("form_cartao", clear_on_submit=True):
        nome_cartao = st.text_input("Nome do Cartão (ex: Nubank, Visa)")
        limite_cartao = st.number_input("Limite do Cartão", min_value=0.0, format="%.2f")
        dia_fecho = st.number_input("Dia de Fecho da Fatura", min_value=1, max_value=31, step=1)
        dia_vencimento = st.number_input("Dia de Vencimento da Fatura", min_value=1, max_value=31, step=1)
        
        btn_cartao = st.form_submit_button("Registar Cartão")
        
        if btn_cartao:
            if nome_cartao.strip() != "":
                conexao = criar_conexao()
                cursor = conexao.cursor()
                cursor.execute("""
                    INSERT INTO cartoes (nome, limite, dia_fecho, dia_vencimento)
                    VALUES (?, ?, ?, ?)
                """, (nome_cartao, limite_cartao, dia_fecho, dia_vencimento))
                conexao.commit()
                conexao.close()
                st.success(f"Cartão '{nome_cartao}' registado com sucesso!")
            else:
                st.error("Por favor, insere um nome válido para o cartão.")
                
    conexao = criar_conexao()
    df_c = pd.read_sql_query("SELECT * FROM cartoes", conexao)
    conexao.close()
    if not df_c.empty:
        st.dataframe(df_c, use_container_width=True)

# --- SECÇÃO 4: RESUMO E RELATÓRIO (Com Filtro por Mês e Gráfico) ---
elif menu == "Resumo e Relatório":
    st.subheader("Resumo Financeiro por Mês")
    
    conexao = criar_conexao()
    df = pd.read_sql_query("SELECT * FROM transacoes", conexao)
    conexao.close()
    
    if not df.empty:
        meses_disponiveis = sorted(df["mes_vencimento"].unique(), reverse=True)
        mes_selecionado = st.selectbox("Selecionar Mês de Vencimento", meses_disponiveis)
        
        df_filtrado = df[df["mes_vencimento"] == mes_selecionado]
        
        receitas = df_filtrado[df_filtrado["tipo"] == "Receita"]["valor"].sum()
        despesas = df_filtrado[df_filtrado["tipo"] == "Despesa"]["valor"].sum()
        saldo = receitas - despesas
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Receitas", f"R$ {receitas:.2f}")
        col2.metric("Despesas", f"R$ {despesas:.2f}")
        col3.metric("Saldo", f"R$ {saldo:.2f}")
        
        st.markdown("---")
        st.write(f"### Despesas por Categoria ({mes_selecionado})")
        
        df_despesas = df_filtrado[df_filtrado["tipo"] == "Despesa"]
        if not df_despesas.empty:
            df_cat = df_despesas.groupby("categoria")["valor"].sum()
            st.bar_chart(df_cat)
        else:
            st.info("Sem despesas registadas para gerar o gráfico neste mês.")
        
        st.markdown("---")
        st.write(f"### Histórico de Transações do Mês")
        st.dataframe(df_filtrado, use_container_width=True)
    else:
        st.info("Ainda não tens transações registadas.")