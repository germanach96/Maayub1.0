"""
bloque2_semana.py — Bloque 2: "One Week Hunter".

Escapadas de una semana. Este bloque busca:
  - IDA Y VUELTA de 6 a 8 días (el rango pesca más que exigir "exactamente 7").
  - SOLO IDA: la bolsa de idas, sin emparejar (decisión: se muestran sueltas).

Importante: la API IGNORA min/max_trip_duration, así que el filtro de duración
lo hacemos NOSOTROS aquí, calculando los días entre salida y vuelta.
"""

from datetime import date

import api

# Rango de días que DEFINE este bloque.
DIAS_MIN = 6
DIAS_MAX = 8


def dias_de_viaje(vuelo):
    """
    Días entre la salida ('departure_at') y la vuelta ('return_at').
    Devuelve None si al vuelo le falta alguna de las dos fechas (p. ej. una ida).
    """
    salida = vuelo.get("departure_at", "")[:10]   # nos quedamos con 'YYYY-MM-DD'
    vuelta = (vuelo.get("return_at") or "")[:10]
    if not salida or not vuelta:
        return None
    try:
        return (date.fromisoformat(vuelta) - date.fromisoformat(salida)).days
    except ValueError:
        return None


def buscar(origen, destino=None, mes=None, presupuesto=None, token=None):
    """
    Ejecuta el bloque 2 para UN mes (o para lo que la API decida si mes=None).

    Devuelve un diccionario con dos listas de vuelos (sin recortar), ya
    ordenadas por precio de menor a mayor:
        {"ida_vuelta": [...], "solo_ida": [...]}
    """
    if token is None:
        token = api.leer_token()

    # 1) IDA Y VUELTA: pedimos round trips (one_way=False) y filtramos por
    #    duración nosotros mismos (la API no lo hace).
    round_trips = api.buscar_vuelos(origen, destino, mes, one_way=False, token=token)
    ida_vuelta = []
    for v in round_trips:
        dias = dias_de_viaje(v)
        if dias is not None and DIAS_MIN <= dias <= DIAS_MAX:
            ida_vuelta.append(v)

    # 2) SOLO IDA: la bolsa de idas, tal cual (no se empareja con nada).
    solo_ida = api.buscar_vuelos(origen, destino, mes, one_way=True, token=token)

    # 3) PRESUPUESTO (si se puso): quitamos lo que pase del límite.
    if presupuesto is not None:
        ida_vuelta = [v for v in ida_vuelta if v.get("price", 0) <= presupuesto]
        solo_ida = [v for v in solo_ida if v.get("price", 0) <= presupuesto]

    # 4) ORDEN: por precio, de menor a mayor.
    ida_vuelta.sort(key=lambda v: v.get("price", 0))
    solo_ida.sort(key=lambda v: v.get("price", 0))

    return {"ida_vuelta": ida_vuelta, "solo_ida": solo_ida}


# --- Modo de prueba: se ejecuta solo si lanzas este archivo directamente ---
if __name__ == "__main__":
    import config

    print(f"Bloque 2 (One Week Hunter) — origen {config.ORIGEN_POR_DEFECTO}\n")

    resultado = buscar(config.ORIGEN_POR_DEFECTO, destino="AMS", mes="2026-08")

    print(f"IDA Y VUELTA de {DIAS_MIN}-{DIAS_MAX} días: {len(resultado['ida_vuelta'])} vuelos")
    for v in resultado["ida_vuelta"][:5]:
        print(
            f"  {v['origin']}->{v['destination']}  {v['price']}€  "
            f"salida {v['departure_at'][:10]}  vuelta {(v.get('return_at') or '')[:10]}  "
            f"({dias_de_viaje(v)} días)  escalas={v['transfers']}  {v['airline']}"
        )

    print(f"\nSOLO IDA: {len(resultado['solo_ida'])} vuelos")
    for v in resultado["solo_ida"][:5]:
        print(
            f"  {v['origin']}->{v['destination']}  {v['price']}€  "
            f"salida {v['departure_at'][:10]}  escalas={v['transfers']}  {v['airline']}"
        )
