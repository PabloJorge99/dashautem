# db.py (revisado)
import sqlite3
import json
from config import DB_PATH

def get_connection():
    # se futuramente precisar multi-thread, adicione check_same_thread=False
    return sqlite3.connect(DB_PATH)

# -------------------------
# Controle de extração (schema-safe)
# -------------------------
def ensure_controle_cargas_table():
    """
    Garante que a tabela controle_cargas exista e que tenha a coluna
    last_modified_time. Se a coluna estiver ausente, adiciona-a.
    """
    conn = get_connection()
    cur = conn.cursor()

    # cria a tabela com esquema mínimo (table_name)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS controle_cargas (
            table_name TEXT PRIMARY KEY
        )
    """)
    conn.commit()

    # verifica colunas atuais
    cur.execute("PRAGMA table_info(controle_cargas)")
    cols = [row[1] for row in cur.fetchall()]

    if 'last_modified_time' not in cols:
        cur.execute("ALTER TABLE controle_cargas ADD COLUMN last_modified_time TEXT")
        conn.commit()

    conn.close()

# alias compatível
def create_controle_cargas_table():
    ensure_controle_cargas_table()

def get_last_modified_time(table_name):
    """
    Retorna a última data armazenada (string) para table_name ou None.
    """
    ensure_controle_cargas_table()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT last_modified_time FROM controle_cargas WHERE table_name = ?", (table_name,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

def update_last_modified_time(table_name, last_modified_time):
    """
    Insere ou atualiza a última modified_time para um módulo.
    """
    ensure_controle_cargas_table()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO controle_cargas (table_name, last_modified_time)
        VALUES (?, ?)
        ON CONFLICT(table_name) DO UPDATE SET
            last_modified_time = excluded.last_modified_time
    """, (table_name, last_modified_time))
    conn.commit()
    conn.close()

# =====================
# CRIAÇÃO DE TABELAS
# =====================

def create_purchase_orders_table():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS purchase_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT UNIQUE,
                produto_name TEXT,
                produto_id TEXT,
                vendor_name TEXT,
                vendor_id TEXT,
                status TEXT,
                created_time TEXT,
                modified_time TEXT,
                due_date TEXT,
                data_compra TEXT,
                sub_total REAL,
                product_code TEXT,
                currency TEXT,
                quantity REAL
            )
        """)
        # commit automático on with

def create_purchase_order_items_table():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS purchase_order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                po_subject TEXT,
                po_number TEXT,
                vendor_name TEXT,
                product_name TEXT,
                product_id TEXT,
                quantity REAL,
                created_time TEXT,
                modified_time TEXT,
                UNIQUE(po_subject, product_id, product_name)
            )
        """)

def create_sales_orders_table():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT UNIQUE,
                so_number TEXT,
                numero_pedido TEXT,
                account_name TEXT,
                account_id TEXT,
                status TEXT,
                created_time TEXT,
                modified_time TEXT,
                sub_total REAL,
                total REAL,
                currency TEXT,
                materia_prima_usd REAL,
                margem_usd REAL,
                custo_usd REAL,
                valor_frete_tonelada_usd REAL,
                embalagem_usd REAL,
                ptax TEXT,
                tipo_frete TEXT,
                data_vencimento TEXT,
                data_retirada TEXT,
                data_fim TEXT,
                representantes_pdf TEXT,
                comissao_representante REAL,
                embalagens TEXT,
                product_details TEXT
            )
        """)

def create_sales_order_items_table():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales_order_items (
                id TEXT PRIMARY KEY,
                sales_order_subject TEXT,
                product_id TEXT,
                product_code TEXT,
                product_name TEXT,
                currency TEXT,
                quantity REAL,
                unit_price REAL,
                total REAL,
                net_total REAL,
                discount REAL,
                FOREIGN KEY(sales_order_subject) REFERENCES sales_orders(subject)
            )
        """)

def create_gestao_carregamentos_table():
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS gestao_carregamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                carregamento_id TEXT UNIQUE,
                pedido_name TEXT,
                pedido_id TEXT,
                produto_name TEXT,
                quantidade REAL,
                status TEXT,
                created_time TEXT,
                modified_time TEXT,
                quantidade_carregada REAL
               
            )
        """)

def create_pagamentos_table():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pagamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pagamento_id TEXT UNIQUE,
                order_number TEXT,
                account_name TEXT,
                account_id TEXT,
                status TEXT,
                created_time TEXT,
                modified_time TEXT,
                amount REAL,
                currency TEXT,
                exchange_rate REAL,
                desmembramento_ov TEXT,
                quantidade_disp REAL,
                quantidade_solicitada REAL,
                quantidade_provisionada REAL,
                quantidade_disponivel REAL,
                pedido_name TEXT,
                pedido_id TEXT,
                fornecedor_name TEXT,
                fornecedor_id TEXT,
                total REAL
            )
        """)

# =====================
# INSERÇÕES (USANDO CONTEXT MANAGERS)
# =====================

def insert_purchase_order(po):
    subject = po.get("Subject")

    produto = po.get("Produto") or {}
    produto_name = produto.get("name")
    produto_id = produto.get("id")

    vendor = po.get("Vendor") or po.get("Vendor_Name") or {}
    vendor_name = vendor.get("name")
    vendor_id = vendor.get("id")

    product_details = po.get("Product_Details") or []
    if isinstance(product_details, dict):
        product_details = [product_details]

    product_code = None
    product_currency = None
    quantity = None
    if product_details:
        first_item = product_details[0]
        product_info = first_item.get("product") or {}
        product_code = product_info.get("Product_Code")
        product_currency = product_info.get("Currency")
        quantity = first_item.get("quantity")

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO purchase_orders (
                subject, produto_name, produto_id, vendor_name, vendor_id,
                status, created_time, modified_time, due_date, data_compra,
                sub_total, product_code, currency, quantity
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(subject) DO UPDATE SET
                produto_name=excluded.produto_name,
                produto_id=excluded.produto_id,
                vendor_name=excluded.vendor_name,
                vendor_id=excluded.vendor_id,
                status=excluded.status,
                created_time=excluded.created_time,
                modified_time=excluded.modified_time,
                due_date=excluded.due_date,
                data_compra=excluded.data_compra,
                sub_total=excluded.sub_total,
                product_code=excluded.product_code,
                currency=excluded.currency,
                quantity=excluded.quantity
        """, (
            subject,
            produto_name,
            produto_id,
            vendor_name,
            vendor_id,
            po.get("Status"),
            po.get("Created_Time"),
            po.get("Modified_Time"),
            po.get("Due_Date"),
            po.get("Data_da_Compra"),
            po.get("Sub_Total"),
            product_code,
            product_currency,
            quantity
        ))

def insert_sales_order(so):
    subject = so.get("Subject")

    representantes_pdf = so.get("Representantes_PDF")
    if isinstance(representantes_pdf, (list, dict)):
        representantes_pdf = json.dumps(representantes_pdf, ensure_ascii=False)

    embalagens = so.get("Embalagens")
    if isinstance(embalagens, (list, dict)):
        embalagens = json.dumps(embalagens, ensure_ascii=False)

    # normaliza product_details para string ao inserir na tabela sales_orders
    product_details = so.get("Product_Details")
    if isinstance(product_details, (list, dict)):
        product_details_str = json.dumps(product_details, ensure_ascii=False)
    else:
        product_details_str = product_details  # pode ser None ou string

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO sales_orders (
                subject, so_number, numero_pedido, account_name, account_id, status,
                created_time, modified_time, sub_total, total, currency,
                materia_prima_usd, margem_usd, custo_usd, valor_frete_tonelada_usd,
                embalagem_usd, ptax, tipo_frete, data_vencimento, data_retirada,
                data_fim, representantes_pdf, comissao_representante, embalagens,
                product_details
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(subject) DO UPDATE SET
                so_number=excluded.so_number,
                numero_pedido=excluded.numero_pedido,
                account_name=excluded.account_name,
                account_id=excluded.account_id,
                status=excluded.status,
                created_time=excluded.created_time,
                modified_time=excluded.modified_time,
                sub_total=excluded.sub_total,
                total=excluded.total,
                currency=excluded.currency,
                materia_prima_usd=excluded.materia_prima_usd,
                margem_usd=excluded.margem_usd,
                custo_usd=excluded.custo_usd,
                valor_frete_tonelada_usd=excluded.valor_frete_tonelada_usd,
                embalagem_usd=excluded.embalagem_usd,
                ptax=excluded.ptax,
                tipo_frete=excluded.tipo_frete,
                data_vencimento=excluded.data_vencimento,
                data_retirada=excluded.data_retirada,
                data_fim=excluded.data_fim,
                representantes_pdf=excluded.representantes_pdf,
                comissao_representante=excluded.comissao_representante,
                embalagens=excluded.embalagens,
                product_details=excluded.product_details
        """, (
            subject,
            so.get("SO_Number"),
            so.get("N_mero_do_Pedido"),
            (so.get("Account") or so.get("Account_Name") or {}).get("name"),
            (so.get("Account") or so.get("Account_Name") or {}).get("id"),
            so.get("Status"),
            so.get("Created_Time"),
            so.get("Modified_Time"),
            so.get("Sub_Total"),
            so.get("Total"),
            so.get("Currency"),
            so.get("Materia_Prima_USD") or so.get("Mat_ria_Prima_USD"),
            so.get("Margem_USD"),
            so.get("Custo_USD"),
            so.get("Valor_Frete_Tonelada_USD") or so.get("Valor_Frete_por_Tonelada_USD"),
            so.get("Embalagem_USD"),
            so.get("PTAX"),
            so.get("Tipo_Frete") or so.get("Tipo_de_Frete"),
            so.get("Data_Vencimento") or so.get("Data_de_Vencimento"),
            so.get("Data_Retirada") or so.get("Data_de_Retirada"),
            so.get("Data_Fim"),
            representantes_pdf,
            so.get("Comissao_Representante") or so.get("Comiss_o_Representante"),
            embalagens,
            product_details_str
        ))

        # insere/atualiza items (se houver)
        items = so.get("Product_Details") or []
        if isinstance(items, str):
            try:
                items = json.loads(items)
            except Exception:
                items = []

        for item in items:
            product = item.get("product") or {}
            cur.execute("""
                INSERT INTO sales_order_items (
                    id, sales_order_subject, product_id, product_code, product_name,
                    currency, quantity, unit_price, total, net_total, discount
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    product_id=excluded.product_id,
                    product_code=excluded.product_code,
                    product_name=excluded.product_name,
                    currency=excluded.currency,
                    quantity=excluded.quantity,
                    unit_price=excluded.unit_price,
                    total=excluded.total,
                    net_total=excluded.net_total,
                    discount=excluded.discount
            """, (
                item.get("id"),
                subject,
                product.get("id"),
                product.get("Product_Code"),
                product.get("name"),
                product.get("Currency"),
                item.get("quantity"),
                item.get("unit_price"),
                item.get("total"),
                item.get("net_total"),
                item.get("Discount"),
            ))

def insert_gestao_carregamento(record):
    carregamento_id = record.get("id")
    pedido = record.get("Pedido") or {}
    produto = record.get("Nome_Produto") or {}

    pedido_name = pedido.get("name") if isinstance(pedido, dict) else pedido
    pedido_id = pedido.get("id") if isinstance(pedido, dict) else None
    produto_name = produto.get("name") if isinstance(produto, dict) else produto
    quantidade = record.get("Quantidade") or record.get("Quantidade_Toneladas")
    status = record.get("Status")
    created_time = record.get("Created_Time")
    modified_time = record.get("Modified_Time")
    quantidade_carregada = record.get("Quantidade_Carregada")

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO gestao_carregamentos 
            (carregamento_id, pedido_name, pedido_id, produto_name, quantidade, status, created_time, modified_time, quantidade_carregada)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?,?)
            ON CONFLICT(carregamento_id) DO UPDATE SET
                pedido_name = excluded.pedido_name,
                pedido_id = excluded.pedido_id,
                produto_name = excluded.produto_name,
                quantidade = excluded.quantidade,
                status = excluded.status,
                created_time = excluded.created_time,
                modified_time = excluded.modified_time,
                quantidade_carregada = excluded.quantidade_carregada
        """, (
            carregamento_id, pedido_name, pedido_id, produto_name, quantidade, status, created_time, modified_time, quantidade_carregada
        ))

def insert_pagamento(pag):
    pagamento_id = pag.get("id") or pag.get("Name")

    pedido = pag.get("Pedido") or {}
    fornecedor = pag.get("Fornecedor") or {}

    pedido_name = pedido.get("name")
    pedido_id = pedido.get("id")
    fornecedor_name = fornecedor.get("name")
    fornecedor_id = fornecedor.get("id")

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO pagamentos (
                pagamento_id, desmembramento_ov, quantidade_disp, quantidade_solicitada,
                quantidade_provisionada, quantidade_disponivel, currency, status,
                modified_time, created_time, pedido_name, pedido_id,
                fornecedor_name, fornecedor_id, total, exchange_rate
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(pagamento_id) DO UPDATE SET
                desmembramento_ov=excluded.desmembramento_ov,
                quantidade_disp=excluded.quantidade_disp,
                quantidade_solicitada=excluded.quantidade_solicitada,
                quantidade_provisionada=excluded.quantidade_provisionada,
                quantidade_disponivel=excluded.quantidade_disponivel,
                currency=excluded.currency,
                status=excluded.status,
                modified_time=excluded.modified_time,
                created_time=excluded.created_time,
                pedido_name=excluded.pedido_name,
                pedido_id=excluded.pedido_id,
                fornecedor_name=excluded.fornecedor_name,
                fornecedor_id=excluded.fornecedor_id,
                total=excluded.total,
                exchange_rate=excluded.exchange_rate
        """, (
            pagamento_id,
            pag.get("Desmembramento_OV"),
            pag.get("Quantidade_Disponivel") or pag.get("Quantidade_disp"),
            pag.get("Quantidade_Solicitada"),
            pag.get("Quantidade_Provisionada"),
            pag.get("Quantidade_Disponivel"),
            pag.get("Currency"),
            pag.get("Status"),
            pag.get("Modified_Time"),
            pag.get("Created_Time"),
            pedido_name,
            pedido_id,
            fornecedor_name,
            fornecedor_id,
            pag.get("Total"),
            pag.get("Exchange_Rate")
        ))

# =====================
# MAIN (apenas utilitário para criar tabelas quando executado diretamente)
# =====================
def main():
    create_purchase_orders_table()
    create_purchase_order_items_table()
    create_sales_orders_table()
    create_sales_order_items_table()
    create_gestao_carregamentos_table()
    create_pagamentos_table()
    create_controle_cargas_table()

if __name__ == "__main__":
    main()
