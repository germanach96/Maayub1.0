"""
api.py — El "motor" de llamadas a la API de Aviasales.

Es el ÚNICO archivo que habla con internet. Los bloques de búsqueda le piden
los datos a él; así, si algo de la API cambia, solo tocamos aquí.

Recuerda: son datos de CACHÉ (aproximados, pueden estar caducados). Esto es un
RADAR: siempre hay que confirmar el precio abriendo el enlace del vuelo.
"""

import time
from pathlib import Path

import requests

import config


def leer_token():
    """
    Lee el token del archivo 'token'. Si falta o está vacío, avisa con un
    mensaje claro en vez de reventar con un error críptico.
    """
    ruta = Path(config.ARCHIVO_TOKEN)
    if not ruta.exists():
        raise RuntimeError(
            f"No encuentro el archivo '{config.ARCHIVO_TOKEN}'. "
            "Créalo en la carpeta del proyecto y pega dentro tu token de Travelpayouts."
        )
    token = ruta.read_text().strip()
    if not token:
        raise RuntimeError(
            f"El archivo '{config.ARCHIVO_TOKEN}' está vacío. "
            "Pega dentro tu token de Travelpayouts."
        )
    return token


def buscar_vuelos(origen=None, destino=None, mes=None, one_way=True, limite=100, token=None):
    """
    Hace UNA llamada a la API y devuelve la lista de vuelos SIN RECORTAR
    (cada vuelo es un diccionario con todos los campos que da la API).

    Parámetros:
      - origen: código IATA (ej. 'BCN') o None para DESCUBRIR orígenes.
      - destino: código IATA (ej. 'AMS') o None para DESCUBRIR destinos.
        (Hay que dar al menos uno de los dos: origen o destino.)
      - mes: 'YYYY-MM' (mes entero) o 'YYYY-MM-DD' (día). None = la API decide.
      - one_way: True  -> solo ida (sin fecha de vuelta).
                 False -> ida y vuelta EMPAREJADA por la API (trae 'return_at').
      - limite: nº máximo de resultados.
      - token: si no se pasa, se lee del archivo.

    Devuelve: lista de vuelos (puede estar vacía; vacío casi nunca es un error,
    suele ser que la caché no tiene esa combinación).
    """
    if not origen and not destino:
        raise ValueError("Hay que indicar al menos un origen o un destino.")
    if token is None:
        token = leer_token()

    parametros = {
        "currency": config.MONEDA,
        "market": config.MERCADO,
        "one_way": "true" if one_way else "false",
        "limit": limite,
        "token": token,
    }
    if origen:
        parametros["origin"] = origen
    if destino:
        parametros["destination"] = destino
    if mes:
        parametros["departure_at"] = mes

    # A veces la API da errores TEMPORALES (502/503/504) o se corta la conexión.
    # No queremos que un bache tumbe todo un barrido de 12 meses: reintentamos
    # unas cuantas veces con esperas crecientes (1s, 2s, 4s...).
    ultimo_error = None
    for intento in range(config.MAX_REINTENTOS):
        try:
            respuesta = requests.get(config.URL_API, params=parametros, timeout=30)
            if respuesta.status_code in (429, 502, 503, 504):
                raise requests.exceptions.HTTPError(
                    f"{respuesta.status_code} temporal", response=respuesta
                )
            respuesta.raise_for_status()
            datos = respuesta.json()
            if not datos.get("success", False):
                raise RuntimeError(f"La API respondió sin éxito: {datos}")
            time.sleep(config.PAUSA_ENTRE_LLAMADAS)
            return datos.get("data", [])
        except (requests.exceptions.RequestException, RuntimeError) as e:
            ultimo_error = e
            if intento < config.MAX_REINTENTOS - 1:
                time.sleep(2 ** intento)  # 1s, 2s, 4s...

    # Si tras todos los reintentos sigue fallando, avisamos con claridad.
    raise RuntimeError(
        f"La API falló repetidamente ({origen or '???'}->{destino or '???'}, "
        f"{mes or 'sin mes'}) tras {config.MAX_REINTENTOS} intentos: {ultimo_error}"
    )


def enlace_completo(vuelo):
    """
    Convierte el 'link' PARCIAL que da la API en una URL que funciona,
    anteponiéndole https://www.aviasales.com.
    """
    parcial = vuelo.get("link", "")
    if parcial.startswith("http"):
        return parcial
    return config.BASE_AVIASALES + parcial
