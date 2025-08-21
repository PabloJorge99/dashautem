import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from config import DB_PATH
import locale

# Define o locale para português (para nomes de meses)
locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')


def get_start_of_week():
    hoje = datetime.today()
    inicio_semana = hoje - timedelta(days=hoje.weekday())
    return inicio_semana.strftime("%Y-%m-%d")


def pedidos_semana_margem():
    inicio_semana = get_start_of_week()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # ========================
    # Pedidos da semana
    # ========================
    query = """
        SELECT 
            o.account_name AS razao_social_nome,
            i.product_name AS produto,
            o.subject AS assunto,
            SUM(i.quantity) AS quantidade_total
        FROM sales_order_items i
        JOIN sales_orders o
        ON i.sales_order_subject = o.subject
        WHERE date(o.created_time) >= date(?)
        AND o.status IN ('Pedido Liberado', 'Enviado')
        GROUP BY o.account_name, i.product_name, o.subject
        ORDER BY o.account_name, o.subject, i.product_name
    """
    cur.execute(query, (inicio_semana,))
    rows = cur.fetchall()
    df_pedidos = pd.DataFrame(rows, columns=[
        "Razão Social/Nome", "Produtos", "Assunto", "Soma de Quantidade Total Pedido"
    ])

    # Soma total
    total_quantidade = df_pedidos["Soma de Quantidade Total Pedido"].sum()

    # Adiciona linha de total
    df_pedidos = pd.concat([
        df_pedidos,
        pd.DataFrame([["Total", "", "", total_quantidade]], columns=df_pedidos.columns)
    ], ignore_index=True)

    # ========================
    # Margem por produto
    # ========================
    margin_query = """
        SELECT 
            i.product_name AS produto,
            AVG(o.Margem_USD) AS margem_media,
            SUM(o.Margem_USD) AS margem_total
        FROM sales_order_items i
        JOIN sales_orders o
        ON i.sales_order_subject = o.subject
        WHERE o.Margem_USD IS NOT NULL
        GROUP BY i.product_name
        ORDER BY i.product_name
    """
    cur.execute(margin_query)
    rows_margin = cur.fetchall()
    df_margem = pd.DataFrame(rows_margin, columns=["Produto", "Margem Média", "Margem Total"])

    # Adiciona linha TOTAL
    if not df_margem.empty:
        total_margem_media = df_margem["Margem Média"].sum()
        total_margem_total = df_margem["Margem Total"].sum()
        total_row = pd.DataFrame([["TOTAL", total_margem_media, total_margem_total]], columns=df_margem.columns)
        df_margem = pd.concat([df_margem, total_row], ignore_index=True)

    conn.close()
    return df_pedidos, df_margem


def carregamentos_por_mes():
    conn = sqlite3.connect(DB_PATH)
    query = """
        SELECT 
            strftime('%Y-%m', created_time) AS mes,
            SUM(quantidade_carregada) AS quantidade
        FROM gestao_carregamentos
        WHERE date(created_time) >= '2025-01-01'
          AND status = 'Carregados'
        GROUP BY mes
        ORDER BY mes
    """
    df = pd.read_sql_query(query, conn)
    
    # Calcula o total geral antes de formatar
    total_geral = df['quantidade'].sum()
    
    # Converte o mês para nome em português
    df['mes'] = pd.to_datetime(df['mes'], format='%Y-%m').dt.strftime('%B/%Y')
    
    # Formata a coluna quantidade 
    df['quantidade'] = df['quantidade'].apply(lambda x: f"{x:,.4f}".replace(",", "X").replace(".", ",").replace("X", "."))
    
    # Formata o total geral
    total_geral_formatado = f"{total_geral:,.4f}".replace(",", "X").replace(".", ",").replace("X", ".")
    
    # Adiciona linha de total
    df = pd.concat([df, pd.DataFrame([['Total', total_geral_formatado]], columns=df.columns)], ignore_index=True)
    
    conn.close()
    return df

def get_carregamentos_liberados():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    query = """
        SELECT 
            produto_name AS Produto,
            SUM(quantidade) AS Quantidade_Carregada
        FROM gestao_carregamentos 
        WHERE status = 'Liberados'
        GROUP BY produto_name
        ORDER BY produto_name
    """
    
    cur.execute(query)
    rows = cur.fetchall()
    conn.close()

    # Criar DataFrame
    df = pd.DataFrame(rows, columns=["Produto", "Quantidade Carregada"])

    # Adicionar linha de total
    if not df.empty:
        total = df["Quantidade Carregada"].sum()
        df.loc[len(df)] = ["TOTAL", total]

    print("\n📊 Carregamentos Liberados:")
    print(df)

    return df

def get_saldo_em_carteira():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    query = """
        SELECT 
            o.subject AS Pedido,
            o.vendor_name AS Fornecedor,
            o.produto_name AS Produto,
            CASE 
                WHEN o.status = 'Pedido Pago' 
                     THEN o.quantity
                WHEN o.status = 'Parcialmente Pago' 
                     THEN IFNULL(SUM(p.quantidade_disp), 0)
            END AS SaldoCarteira
        FROM purchase_orders o
        LEFT JOIN pagamentos p 
               ON p.pedido_name = o.subject
        WHERE o.status IN ('Pedido Pago', 'Parcialmente Pago')
        GROUP BY o.subject, o.vendor_name, o.produto_name, o.status, o.quantity
        ORDER BY o.vendor_name, o.produto_name;
    """
    
    cur.execute(query)
    rows = cur.fetchall()
    conn.close()

    df = pd.DataFrame(rows, columns=["Pedido", "Fornecedor", "Produto", "Saldo em Carteira"])

    print("\n📊 Saldo em Carteira:")
    print(df)

    return df


import sqlite3
import pandas as pd

def get_carregamentos_liberados_mes(mes=8, ano=2025):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    query = f"""
        SELECT 
            produto_name AS Produto,
            SUM(quantidade_carregada) AS Quantidade_Carregada
        FROM gestao_carregamentos
        WHERE status = 'Carregados'
          AND strftime('%m', created_time) = '{mes:02d}'
          AND strftime('%Y', created_time) = '{ano}'
        GROUP BY produto_name
        ORDER BY produto_name
    """
    
    cur.execute(query)
    rows = cur.fetchall()
    conn.close()

    # Criar DataFrame
    df = pd.DataFrame(rows, columns=["Produto", "Quantidade Carregada"])

    # Adicionar linha de total
    if not df.empty:
        total = df["Quantidade Carregada"].sum()
        df.loc[len(df)] = ["TOTAL", total]

    print(f"\n📊 Carregamentos Liberados - {mes:02d}/{ano}:")
    print(df)

    return df

def get_compras_por_mes():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    query = """
        SELECT 
            strftime('%m', data_compra) AS Mes,
            produto_name AS Produto,
            SUM(quantity) AS Quantidade
        FROM purchase_orders
        WHERE date(data_compra) >= '2025-01-01'
        GROUP BY Mes, Produto
        ORDER BY Mes, Produto
    """

    cur.execute(query)
    rows = cur.fetchall()
    conn.close()

    # Criar DataFrame
    df = pd.DataFrame(rows, columns=["Mês", "Produto", "Quantidade"])

    # Mapear número do mês para nome em português
    meses_pt = {
        "01": "Janeiro",
        "02": "Fevereiro",
        "03": "Março",
        "04": "Abril",
        "05": "Maio",
        "06": "Junho",
        "07": "Julho",
        "08": "Agosto",
        "09": "Setembro",
        "10": "Outubro",
        "11": "Novembro",
        "12": "Dezembro"
    }

    df["Mês"] = df["Mês"].map(meses_pt)

    # Adicionar linha de total
    if not df.empty:
        total = df["Quantidade"].sum()
        df.loc[len(df)] = ["TOTAL", "", total]

    print("\n📊 Compras por mês a partir de janeiro de 2025:")
    print(df)

    return df



def pedidos_semana_por_mes():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Calcula segunda-feira da semana atual
    hoje = datetime.today()
    inicio_semana = hoje - timedelta(days=hoje.weekday())
    inicio_semana_str = inicio_semana.strftime("%Y-%m-%d")

    # Query para pedidos da semana
    query = """
        SELECT 
            o.account_name AS Razao_Social,
            i.product_name AS Produto,
            o.subject AS Assunto,
            SUM(i.quantity) AS Quantidade
        FROM sales_order_items i
        JOIN sales_orders o
          ON i.sales_order_subject = o.subject
        WHERE date(o.created_time) >= date(?)
          AND o.status IN ('Pedido Liberado', 'Enviado')
        GROUP BY o.account_name, i.product_name, o.subject
        ORDER BY o.account_name, i.product_name, o.subject
    """

    cur.execute(query, (inicio_semana_str,))
    rows = cur.fetchall()
    conn.close()

    # Criar DataFrame
    df = pd.DataFrame(rows, columns=["Razão Social/Nome", "Produto", "Assunto", "Quantidade Total"])

    # Adicionar linha de total
    if not df.empty:
        total = df["Quantidade Total"].sum()
        df.loc[len(df)] = ["TOTAL", "", "", total]

    print("\n📊 Pedidos da semana a partir de segunda-feira:")
    print(df)

    return df

# ========================
# Rodar querys
# ========================
if __name__ == "__main__":
    df_carregamentos = carregamentos_por_mes()
    print("=== Carregamentos por Mês ===")
    print(df_carregamentos)

    df_semana, df_margem = pedidos_semana_margem()
    print("\n=== Pedidos da Semana ===")
    print(df_semana)
    print("\n=== Margem por Produto ===")
    print(df_margem)
    df_carregamentos_liberados = get_carregamentos_liberados()
    get_saldo_em_carteira()
    df_carregamentos = get_carregamentos_liberados_mes()
    df_compras = get_compras_por_mes()
    df_pedidos = pedidos_semana_por_mes()

