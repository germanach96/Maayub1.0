"""
cazadores.py — Los 5 cazadores (bloques) de oportunidades.

Cada "cazador" es una forma de escapada. Todos comparten el mismo motor
(`buscar_por_rango`) salvo el Bloque 5, que busca "medias señales".

Recuerda dos cosas verificadas:
  - La API IGNORA min/max_trip_duration -> el filtro de duración lo hacemos aquí.
  - one_way=False -> la API empareja ida y vuelta (trae 'return_at').

Los cazadores 1-4 devuelven SIEMPRE un diccionario con dos bolsas:
    {"ida_vuelta": [...], "solo_ida": [...]}
El cazador 5 devuelve:
    {"salientes": [...], "entrantes": [...]}
Todo ordenado por precio de menor a mayor. Nada se recorta.
"""

from datetime import date

import api

# Números de día de la semana en Python (lunes=0 ... domingo=6).
JUEVES, VIERNES, DOMINGO = 3, 4, 6


# ----------------------- utilidades internas -----------------------

def _dias_de_viaje(vuelo):
    """Días entre salida y vuelta. None si falta alguna fecha (p. ej. una ida)."""
    salida = (vuelo.get("departure_at") or "")[:10]
    vuelta = (vuelo.get("return_at") or "")[:10]
    if not salida or not vuelta:
        return None
    try:
        return (date.fromisoformat(vuelta) - date.fromisoformat(salida)).days
    except ValueError:
        return None


def _dia_semana(fecha_iso):
    """Día de la semana (0=lunes..6=domingo) de una fecha 'YYYY-MM-DD...'. None si vacía."""
    fecha = (fecha_iso or "")[:10]
    if not fecha:
        return None
    try:
        return date.fromisoformat(fecha).weekday()
    except ValueError:
        return None


def _filtrar_presupuesto(vuelos, presupuesto):
    """Quita los vuelos que pasen del presupuesto. Si es None, no filtra."""
    if presupuesto is None:
        return vuelos
    return [v for v in vuelos if v.get("price", 0) <= presupuesto]


def _ordenar_por_precio(vuelos):
    """Ordena de menor a mayor precio (modifica y devuelve la lista)."""
    vuelos.sort(key=lambda v: v.get("price", 0))
    return vuelos


# ----------------------- motor común (bloques 1-4) -----------------------

def buscar_por_rango(origen, dias_min, dias_max, destino=None, mes=None,
                     presupuesto=None, dias_salida=None, dia_vuelta=None, token=None):
    """
    Motor reutilizable de los bloques 1-4.

    - dias_min / dias_max: rango de duración del viaje (para la bolsa ida y vuelta).
    - dias_salida: conjunto de días de la semana permitidos para SALIR
        (ej. {JUEVES, VIERNES} en el finde). None = cualquier día.
    - dia_vuelta: día de la semana OBLIGATORIO para la vuelta
        (ej. DOMINGO en el finde). None = cualquier día.

    Los filtros de días de la semana también se aplican a la bolsa de solo ida
    (por su fecha de salida), porque un finde de solo ida también sale jue/vie.
    """
    if token is None:
        token = api.leer_token()

    # 1) IDA Y VUELTA: pedimos round trips y filtramos NOSOTROS.
    round_trips = api.buscar_vuelos(origen, destino, mes, one_way=False, token=token)
    ida_vuelta = []
    for v in round_trips:
        dias = _dias_de_viaje(v)
        if dias is None or not (dias_min <= dias <= dias_max):
            continue
        if dias_salida is not None and _dia_semana(v.get("departure_at")) not in dias_salida:
            continue
        if dia_vuelta is not None and _dia_semana(v.get("return_at")) != dia_vuelta:
            continue
        ida_vuelta.append(v)

    # 2) SOLO IDA: bolsa de idas (no se empareja). Filtro de día de salida si aplica.
    idas = api.buscar_vuelos(origen, destino, mes, one_way=True, token=token)
    solo_ida = []
    for v in idas:
        if dias_salida is not None and _dia_semana(v.get("departure_at")) not in dias_salida:
            continue
        solo_ida.append(v)

    # 3) Presupuesto + 4) orden por precio, en ambas bolsas.
    ida_vuelta = _ordenar_por_precio(_filtrar_presupuesto(ida_vuelta, presupuesto))
    solo_ida = _ordenar_por_precio(_filtrar_presupuesto(solo_ida, presupuesto))

    return {"ida_vuelta": ida_vuelta, "solo_ida": solo_ida}


# ----------------------- los cazadores con nombre -----------------------

def fin_de_semana(origen, destino=None, mes=None, presupuesto=None, token=None):
    """Bloque 1 — Weekend Hunter: salir jueves/viernes, volver el domingo (2-3 días)."""
    return buscar_por_rango(
        origen, dias_min=2, dias_max=3, destino=destino, mes=mes,
        presupuesto=presupuesto, dias_salida={JUEVES, VIERNES}, dia_vuelta=DOMINGO,
        token=token,
    )


def una_semana(origen, destino=None, mes=None, presupuesto=None, token=None):
    """Bloque 2 — One Week Hunter: viajes de 6 a 8 días."""
    return buscar_por_rango(origen, 6, 8, destino, mes, presupuesto, token=token)


def dos_semanas(origen, destino=None, mes=None, presupuesto=None, token=None):
    """Bloque 3 — Two Weeks Hunter: viajes de 13 a 15 días."""
    return buscar_por_rango(origen, 13, 15, destino, mes, presupuesto, token=token)


def tres_semanas(origen, destino=None, mes=None, presupuesto=None, token=None):
    """Bloque 4 — Three Weeks Hunter: viajes de 20 a 22 días."""
    return buscar_por_rango(origen, 20, 22, destino, mes, presupuesto, token=token)


# ----------------------- Bloque 5: medias señales -----------------------

def oportunidades_potenciales(origen, mes=None, presupuesto=None, limite=100, token=None):
    """
    Bloque 5 — Potential Opportunities: "medias señales".

    Trae one-ways en las DOS direcciones, SIN emparejar nada:
      - salientes: desde mi origen hacia cualquier destino.
      - entrantes: desde cualquier origen hacia mi origen.
    Sirve para ver señales sueltas (ej. una ida barata a Nápoles) aunque la
    caché no tenga el viaje completo.
    """
    if token is None:
        token = api.leer_token()

    salientes = api.buscar_vuelos(origen=origen, mes=mes, one_way=True, limite=limite, token=token)
    entrantes = api.buscar_vuelos(destino=origen, mes=mes, one_way=True, limite=limite, token=token)

    salientes = _ordenar_por_precio(_filtrar_presupuesto(salientes, presupuesto))
    entrantes = _ordenar_por_precio(_filtrar_presupuesto(entrantes, presupuesto))

    return {"salientes": salientes, "entrantes": entrantes}
