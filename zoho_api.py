# zoho_api.py
import requests
from config import API_BASE_URL
from auth import get_access_token

def fetch_module_data(module_name, per_page=200):
    """
    Busca todos os registros de um módulo do Zoho CRM com paginação.
    Retorna uma lista de dicionários.
    """
    access_token = get_access_token()
    if not access_token:
        print("Não foi possível obter access token.")
        return []

    headers = {"Authorization": f"Zoho-oauthtoken {access_token}"}
    all_records = []
    page = 1

    while True:
        url = f"{API_BASE_URL}/{module_name}?page={page}&per_page={per_page}"
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
        except requests.RequestException as e:
            print(f"Erro ao buscar módulo {module_name}, página {page}: {e}")
            break

        data = response.json().get("data", [])
        if not data:
            break  # não há mais registros

        all_records.extend(data)
        page += 1

    return all_records


def fetch_module_data_incremental(module_name, last_modified_time, per_page=200):
    """
    Busca registros do módulo modificados após last_modified_time.
    last_modified_time deve estar no formato 'YYYY-MM-DDTHH:MM:SS+0000'.
    Retorna uma lista de dicionários.
    """
    access_token = get_access_token()
    if not access_token:
        print("Não foi possível obter access token.")
        return []

    headers = {"Authorization": f"Zoho-oauthtoken {access_token}"}
    all_records = []
    page = 1

    while True:
        # Ajuste no formato da data para Zoho
        # Zoho costuma aceitar 'YYYY-MM-DDTHH:MM:SS+0000' (UTC)
        # Se você tem '-03:00', converta para UTC ou remova o ':' no fuso
        url = (
            f"{API_BASE_URL}/{module_name}"
            f"?page={page}&per_page={per_page}"
            f"&criteria=(Modified_Time:after:{last_modified_time})"
        )
        response = requests.get(url, headers=headers)

        if response.status_code != 200:
            print(f"Erro ao buscar módulo {module_name}, página {page}: {response.status_code} | {response.text}")
            break

        try:
            data = response.json().get("data", [])
        except ValueError:
            print(f"Resposta não é JSON. Conteúdo retornado: {response.text}")
            break

        if not data:
            break  # não há mais registros

        all_records.extend(data)
        page += 1

    return all_records



def fetch_record_by_id(module_name, record_id):
    """
    Busca um registro específico pelo ID em qualquer módulo.
    """
    access_token = get_access_token()
    if not access_token:
        print("Não foi possível obter access token.")
        return None

    headers = {"Authorization": f"Zoho-oauthtoken {access_token}"}
    url = f"{API_BASE_URL}/{module_name}/{record_id}"

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Erro ao buscar registro {record_id} em {module_name}: {e}")
        return None

    data = response.json().get("data", [])
    return data[0] if data else None
