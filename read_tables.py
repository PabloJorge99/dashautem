import sqlite3
from config import DB_PATH
import pandas as pd



def print_pagamentos_all():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Pega todas as colunas da tabela pagamentos
    cur.execute("PRAGMA table_info(purchase_orders)")
    colunas = [info[1] for info in cur.fetchall()]

    # Pega todos os registros
    cur.execute("SELECT * FROM purchase_orders")
    rows = cur.fetchall()
    conn.close()

    if not rows:
        print("⚠️ Nenhum registro encontrado na tabela pagamentos")
        return

    for i, row in enumerate(rows, start=1):
        print(f"\n📌 Registro {i} da tabela pagamentos:")
        for col, val in zip(colunas, row):
            print(f"pagamentos -> {col}: {val}")

print_pagamentos_all()
