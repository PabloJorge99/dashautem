import requests
import time
from config import CLIENT_ID, CLIENT_SECRET, REFRESH_TOKEN, TOKEN_URL

ACCESS_TOKEN = None
EXPIRES_AT = 0  # Timestamp de expiração

def get_access_token():
    global ACCESS_TOKEN, EXPIRES_AT

    # Se o token existe e ainda não expirou, retorna ele
    if ACCESS_TOKEN and time.time() < EXPIRES_AT:
        return ACCESS_TOKEN

    # Caso contrário, gera novo token
    params = {
        "refresh_token": REFRESH_TOKEN,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "refresh_token"
    }

    response = requests.post(TOKEN_URL, params=params)
    response.raise_for_status()
    data = response.json()

    ACCESS_TOKEN = data.get("access_token")
    expires_in = int(data.get("expires_in", 3600))  # padrão 1 hora
    EXPIRES_AT = time.time() + expires_in - 60  # renova 1 minuto antes

    return ACCESS_TOKEN
