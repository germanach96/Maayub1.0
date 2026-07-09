"""
config.py — Ajustes fijos del proyecto.

Aquí viven las "constantes": valores que casi nunca cambian y que usan todos
los demás archivos. Tenerlos juntos en un sitio evita repetirlos por el código.
"""

# Aeropuerto de origen por defecto (código IATA). El usuario podrá cambiarlo.
ORIGEN_POR_DEFECTO = "BCN"

# Moneda: OBLIGATORIO pedir 'eur'. Si no, la API responde en RUBLOS.
MONEDA = "eur"

# Mercado / caché a consultar. 'es' = caché de España (más rica para rutas
# europeas que la rusa, que es la de por defecto). Cada llamada bebe de UNA.
MERCADO = "es"

# Dirección de la API de datos de Aviasales (precios por fechas, de caché).
URL_API = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"

# El 'link' que da la API es PARCIAL. Hay que anteponerle esto para que abra.
BASE_AVIASALES = "https://www.aviasales.com"

# Cuántos meses hacia delante barremos cuando el usuario NO elige mes.
HORIZONTE_MESES = 12

# Nombre del archivo que contiene el token (en la raíz del proyecto).
# Está en .gitignore: nunca se sube a git.
ARCHIVO_TOKEN = "token"

# Pausa (segundos) entre llamadas, para no acercarnos al límite de la API
# (600 peticiones por minuto). Con 0.1s vamos muy holgados.
PAUSA_ENTRE_LLAMADAS = 0.1

# Cuántas veces reintentar una llamada si la API da un error TEMPORAL
# (502/503/504/429 o corte de conexión). Con esperas crecientes (1s, 2s, 4s...).
MAX_REINTENTOS = 4
