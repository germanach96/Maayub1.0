"""
buscador.py — El "director de orquesta".

Junta todo: decide QUÉ bloques ejecutar y en QUÉ meses, los llama, aplica el
tipo de viaje (ida y vuelta / solo ida) y el presupuesto, y devuelve los
resultados organizados por bloque para que la web solo tenga que pintarlos.

Reglas de la sección 4 (cuanto menos filtras, más ancha es la red):
  - formato vacío  -> se ejecutan los bloques 1-4 (y el 5, las medias señales).
  - formato con valor -> solo ese bloque.
  - tipo vacío -> ida y vuelta Y solo ida. Con valor -> solo ese.
  - mes vacío -> barre los próximos HORIZONTE_MESES meses. Con valor -> ese mes.
  - presupuesto vacío -> sin límite.
"""

from datetime import date

import api
import cazadores
import config

# Los 4 cazadores por "tiempo de viaje". Clave = código que usa el usuario.
BLOQUES = {
    "WE": ("Fin de semana", cazadores.fin_de_semana),
    "1W": ("Una semana", cazadores.una_semana),
    "2W": ("Dos semanas", cazadores.dos_semanas),
    "3W": ("Tres semanas", cazadores.tres_semanas),
}


def _meses_horizonte(n):
    """Lista de los próximos n meses como 'YYYY-MM', empezando por el actual."""
    hoy = date.today()
    anio, mes = hoy.year, hoy.month
    meses = []
    for _ in range(n):
        meses.append(f"{anio:04d}-{mes:02d}")
        mes += 1
        if mes > 12:
            mes = 1
            anio += 1
    return meses


def _aplicar_tipo(bolsas, tipo):
    """
    Según el tipo elegido, vacía la bolsa que no interese.
    - 'RD' -> solo ida y vuelta.  - 'OW' -> solo ida.  - None -> ambas.
    """
    if tipo == "RD":
        return {"ida_vuelta": bolsas["ida_vuelta"], "solo_ida": []}
    if tipo == "OW":
        return {"ida_vuelta": [], "solo_ida": bolsas["solo_ida"]}
    return bolsas


def buscar(origen=None, formato=None, tipo=None, mes=None, presupuesto=None,
           incluir_potenciales=None, token=None, progreso=None):
    """
    Ejecuta la búsqueda completa.

    Parámetros (todos opcionales salvo el origen, que cae a BCN):
      - origen: código IATA (por defecto BCN).
      - formato: 'WE' | '1W' | '2W' | '3W' | None (None = los cuatro).
      - tipo: 'RD' | 'OW' | None (None = ambos).
      - mes: 'YYYY-MM' | None (None = barrer HORIZONTE_MESES meses).
      - presupuesto: número (euros) | None (None = sin límite).
      - incluir_potenciales: True/False para el Bloque 5. None = automático
        (se incluye solo cuando no se elige formato).
      - progreso: función opcional progreso(hecho, total, texto) para la barra.

    Devuelve un diccionario:
      {
        "meses": [...],
        "bloques": { "Una semana": {"ida_vuelta":[...], "solo_ida":[...]}, ... },
        "potenciales": {"salientes":[...], "entrantes":[...]} | None,
      }
    """
    if token is None:
        token = api.leer_token()

    origen = (origen or config.ORIGEN_POR_DEFECTO).upper()
    formato = formato.upper() if formato else None
    tipo = tipo.upper() if tipo else None

    if formato and formato not in BLOQUES:
        raise ValueError(f"Formato desconocido: {formato}. Usa WE, 1W, 2W o 3W.")

    meses = [mes] if mes else _meses_horizonte(config.HORIZONTE_MESES)
    claves = [formato] if formato else list(BLOQUES.keys())

    if incluir_potenciales is None:
        incluir_potenciales = formato is None

    # Cuántos pasos hará (para la barra de progreso).
    total = len(claves) * len(meses) + (len(meses) if incluir_potenciales else 0)
    hecho = 0

    def avanzar(texto):
        nonlocal hecho
        hecho += 1
        if progreso:
            progreso(hecho, total, texto)

    # --- Bloques 1-4: acumulamos por bloque a lo largo de los meses ---
    resultado_bloques = {}
    for clave in claves:
        nombre, funcion = BLOQUES[clave]
        acumulado = {"ida_vuelta": [], "solo_ida": []}
        for m in meses:
            avanzar(f"{nombre} · {m}")
            try:
                bolsas = funcion(origen, mes=m, presupuesto=presupuesto, token=token)
            except RuntimeError as e:
                # Un mes que falla no debe tumbar todo el barrido: lo saltamos.
                print(f"    (aviso) salto {nombre} {m}: {e}")
                continue
            acumulado["ida_vuelta"].extend(bolsas["ida_vuelta"])
            acumulado["solo_ida"].extend(bolsas["solo_ida"])
        # Aplicar tipo y reordenar por precio (ya vienen de varios meses juntos).
        acumulado = _aplicar_tipo(acumulado, tipo)
        acumulado["ida_vuelta"].sort(key=lambda v: v.get("price", 0))
        acumulado["solo_ida"].sort(key=lambda v: v.get("price", 0))
        resultado_bloques[nombre] = acumulado

    # --- Bloque 5: medias señales (si toca) ---
    potenciales = None
    if incluir_potenciales:
        potenciales = {"salientes": [], "entrantes": []}
        for m in meses:
            avanzar(f"Medias señales · {m}")
            try:
                p = cazadores.oportunidades_potenciales(
                    origen, mes=m, presupuesto=presupuesto, token=token
                )
            except RuntimeError as e:
                print(f"    (aviso) salto Medias señales {m}: {e}")
                continue
            potenciales["salientes"].extend(p["salientes"])
            potenciales["entrantes"].extend(p["entrantes"])
        potenciales["salientes"].sort(key=lambda v: v.get("price", 0))
        potenciales["entrantes"].sort(key=lambda v: v.get("price", 0))

    return {"meses": meses, "bloques": resultado_bloques, "potenciales": potenciales}
