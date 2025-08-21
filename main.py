import time
from datetime import datetime, timezone
from db import (
    create_pagamentos_table,
    create_purchase_orders_table,
    create_purchase_order_items_table,
    insert_pagamento,
    insert_purchase_order,
    create_sales_orders_table,
    insert_sales_order, 
    create_gestao_carregamentos_table,
    insert_gestao_carregamento,
    get_last_modified_time,
    update_last_modified_time,      # <- importante
    create_sales_order_items_table,
    ensure_controle_cargas_table,   # <- opcional: garante tabela antes de começar
)
from zoho_api import fetch_module_data_incremental

# Config: intervalo em segundos entre execuções do loop
POLL_SECONDS = 300  # 5 minutos (ajuste conforme desejar)

MODULE_TABLE_MAP = {
    "Pagamentos": {"insert_func": insert_pagamento, "table_name": "pagamentos"},
    "Purchase_Orders": {"insert_func": insert_purchase_order, "table_name": "purchase_orders"},
    "Sales_Orders": {"insert_func": insert_sales_order, "table_name": "sales_orders"},
    "Gest_o_de_Carregamentos": {"insert_func": insert_gestao_carregamento, "table_name": "gestao_carregamentos"},
}

# utilitário robusto para extrair e parsear o Modified_Time de um record
def parse_modified_time_from_record(rec):
    """
    Tenta extrair as chaves mais comuns de modified time e converter para datetime.
    Retorna None se não encontrar/parsear.
    """
    possible_keys = ["Modified_Time", "modified_time", "ModifiedTime", "modifiedTime", "Modified"]
    for k in possible_keys:
        val = rec.get(k)
        if val:
            dt = try_parse_datetime(val)
            if dt:
                return dt
    return None

def try_parse_datetime(s):
    """Tenta parsear formatos ISO/variantes retornando datetime com tzinfo ou None."""
    if s is None:
        return None
    # se já for datetime
    if isinstance(s, datetime):
        return s
    # try fromisoformat (suporta offsets com ":" -> e.g. -03:00)
    try:
        return datetime.fromisoformat(s)
    except Exception:
        pass
    # try common strptime patterns, incluindo timezone sem colon (+0000)
    patterns = [
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%d %H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
    ]
    for p in patterns:
        try:
            return datetime.strptime(s, p)
        except Exception:
            continue
    # último recurso: strip timezone colon (e.g. -03:00 -> -0300) and try again
    try:
        if s[-3] == ":" and (s[-6] == "+" or s[-6] == "-"):
            s2 = s[:-3] + s[-2:]
            return datetime.strptime(s2, "%Y-%m-%dT%H:%M:%S%z")
    except Exception:
        pass
    return None

def iso_string_for_storage(dt: datetime):
    """Normaliza datetime para string ISO com offset sem microsegundos."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()

def process_module(module_name, insert_func, table_name, last_modified_param):
    """
    Busca registros incrementalmente e insere.
    Retorna novo_last_modified (string) ou None se não houve atualização.
    """
    print(f"  -> Buscando {module_name} desde {last_modified_param}")
    records = fetch_module_data_incremental(module_name, last_modified_time=last_modified_param)
    print(f"     Encontrados {len(records)} registros")

    if not records:
        return None

    max_dt = None
    count = 0
    for rec in records:
        try:
            insert_func(rec)
            count += 1
        except Exception as e:
            print(f"     Erro inserindo registro (continuando): {e}")
            continue

        # tenta extrair Modified_Time do registro
        dt = parse_modified_time_from_record(rec)
        if dt:
            # normalize to aware dt
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            if (max_dt is None) or (dt > max_dt):
                max_dt = dt

    print(f"     Inseridos {count} registros de {module_name}")

    if max_dt:
        new_last = iso_string_for_storage(max_dt)
        return new_last
    else:
        # se nenhum registro tiver Modified_Time, opcionalmente atualizar para now()
        return None

def main_loop():
    # Cria tabelas necessárias
    create_pagamentos_table()
    create_purchase_orders_table()
    create_purchase_order_items_table()
    create_sales_orders_table()
    create_gestao_carregamentos_table()
    create_sales_order_items_table()
    ensure_controle_cargas_table()


    print("Iniciando loop de extração incremental. Pressione Ctrl+C para parar.")
    try:
        while True:
            start_loop = datetime.now(timezone.utc)
            for module_name, config in MODULE_TABLE_MAP.items():
                table_name = config["table_name"]
                insert_func = config["insert_func"]

                # pega última modificação conhecida (string)
                last_modified = get_last_modified_time(table_name) or '2025-01-01T00:00:00+0000'
                print(f"\nProcessando {module_name} (última modificação armazenada: {last_modified})")

                try:
                    new_last = process_module(module_name, insert_func, table_name, last_modified)
                    # se retornou uma nova data (maior), atualiza o controle
                    if new_last:
                        update_last_modified_time(table_name, new_last)
                        print(f"  -> updated {table_name} last_modified_time => {new_last}")
                    else:
                        # se não houve modified_time nos registros, opcionalmente atualiza para agora
                        print(f"  -> Nenhuma Modified_Time encontrada nos registros de {module_name}; last_modified não alterado.")
                except Exception as e:
                    print(f"Erro ao processar {module_name}: {e}")
                    continue

            elapsed = (datetime.now(timezone.utc) - start_loop).total_seconds()
            sleep_for = max(0, POLL_SECONDS - elapsed)
            print(f"\nLoop concluído. Dormindo por {int(sleep_for)}s...\n")
            time.sleep(sleep_for)
    except KeyboardInterrupt:
        print("\nExecução interrompida pelo usuário (KeyboardInterrupt). Saindo...")

if __name__ == "__main__":
    main_loop()
