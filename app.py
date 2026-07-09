"""
app.py — La web local del radar de vuelos (Streamlit).

Cómo se abre (en tu ordenador):
    pip install -r requirements.txt
    streamlit run app.py

Se abre sola en el navegador. Es LOCAL: solo la ves tú.

Esta capa NO tiene lógica de búsqueda: solo pinta el formulario, llama al
orquestador (buscador.buscar) y muestra los resultados. Todo el "cerebro" vive
en buscador.py / cazadores.py / api.py.
"""

import io

import pandas as pd
import streamlit as st

import api
import buscador
import config

st.set_page_config(page_title="Radar de vuelos", page_icon="🛫", layout="wide")

st.title("🛫 Radar de vuelos")
st.caption(
    "¿A dónde y cuándo puedo irme desde mi origen, y por cuánto? "
    "Datos de CACHÉ de Aviasales: **precios aproximados, confírmalos en el enlace.**"
)

# --- Aviso si falta el token, sin reventar ---
try:
    api.leer_token()
except RuntimeError as e:
    st.error(f"⚠️ {e}")
    st.stop()


# ------------------------- FORMULARIO -------------------------
with st.form("busqueda"):
    col1, col2, col3 = st.columns(3)

    with col1:
        origen = st.text_input("Origen (obligatorio)", value=config.ORIGEN_POR_DEFECTO,
                               help="Código IATA del aeropuerto, ej. BCN.")
        formato_label = st.selectbox(
            "Tiempo de viaje",
            ["Todos", "Fin de semana (WE)", "Una semana (1W)",
             "Dos semanas (2W)", "Tres semanas (3W)"],
            help="Vacío = 'Todos' ejecuta los cuatro cazadores.",
        )

    with col2:
        tipo_label = st.selectbox(
            "Tipo de viaje",
            ["Ambos", "Ida y vuelta (RD)", "Solo ida (OW)"],
            help="Vacío = 'Ambos'.",
        )
        mes = st.text_input(
            "Mes de salida (YYYY-MM, opcional)", value="",
            help=f"Vacío = barre los próximos {config.HORIZONTE_MESES} meses.",
        )

    with col3:
        presupuesto = st.number_input(
            "Presupuesto máximo (€, opcional)", min_value=0, value=0, step=10,
            help="0 = sin límite.",
        )
        incluir_pot = st.checkbox(
            "Incluir medias señales (Bloque 5)", value=True,
            help="One-ways sueltos en ambas direcciones, aunque no formen viaje completo.",
        )

    lanzar = st.form_submit_button("🔎 Buscar oportunidades")


# ------------------------- TRADUCIR INPUTS -------------------------
FORMATOS = {
    "Todos": None, "Fin de semana (WE)": "WE", "Una semana (1W)": "1W",
    "Dos semanas (2W)": "2W", "Tres semanas (3W)": "3W",
}
TIPOS = {"Ambos": None, "Ida y vuelta (RD)": "RD", "Solo ida (OW)": "OW"}


def vuelos_a_tabla(vuelos):
    """Convierte la lista de vuelos en una tabla (DataFrame) legible, con enlace."""
    filas = []
    for v in vuelos:
        filas.append({
            "Origen": v.get("origin"),
            "Destino": v.get("destination"),
            "Precio (€)": v.get("price"),
            "Salida": (v.get("departure_at") or "")[:16].replace("T", " "),
            "Vuelta": (v.get("return_at") or "")[:16].replace("T", " "),
            "Escalas": v.get("transfers"),
            "Aerolínea": v.get("airline"),
            "Frescura": (v.get("expires_at") or v.get("found_at") or "—"),
            "Enlace": api.enlace_completo(v),
        })
    return pd.DataFrame(filas)


def mostrar_bolsa(titulo, vuelos):
    st.markdown(f"**{titulo}** — {len(vuelos)} vuelos")
    if not vuelos:
        st.caption("Sin resultados en la caché para esta combinación.")
        return
    tabla = vuelos_a_tabla(vuelos)
    st.dataframe(
        tabla,
        use_container_width=True,
        hide_index=True,
        column_config={"Enlace": st.column_config.LinkColumn("Enlace", display_text="Abrir ✈")},
    )


# ------------------------- EJECUTAR -------------------------
if lanzar:
    if not origen.strip():
        st.error("El origen es obligatorio.")
        st.stop()

    barra = st.progress(0.0, text="Empezando…")

    def progreso(hecho, total, texto):
        barra.progress(hecho / total, text=f"[{hecho}/{total}] {texto}")

    with st.spinner("Rastreando la caché de Aviasales… puede tardar."):
        resultado = buscador.buscar(
            origen=origen.strip(),
            formato=FORMATOS[formato_label],
            tipo=TIPOS[tipo_label],
            mes=mes.strip() or None,
            presupuesto=(presupuesto or None),
            incluir_potenciales=incluir_pot,
            progreso=progreso,
        )
    barra.empty()

    st.success(f"Listo. Meses barridos: {', '.join(resultado['meses'])}")
    st.info("Recuerda: los precios son de caché y pueden estar caducados. "
            "Ábrelos en el enlace para confirmar.")

    # Guardamos todo junto para poder exportarlo a CSV al final.
    todo_para_csv = []

    for nombre, bolsas in resultado["bloques"].items():
        st.header(nombre)
        mostrar_bolsa("Ida y vuelta", bolsas["ida_vuelta"])
        mostrar_bolsa("Solo ida", bolsas["solo_ida"])
        for tipo_nombre, bolsa in [("ida_vuelta", bolsas["ida_vuelta"]),
                                   ("solo_ida", bolsas["solo_ida"])]:
            for v in bolsa:
                fila = vuelos_a_tabla([v]).iloc[0].to_dict()
                fila = {"Bloque": nombre, "Modo": tipo_nombre, **fila}
                todo_para_csv.append(fila)

    if resultado["potenciales"] is not None:
        st.header("Medias señales (Bloque 5)")
        mostrar_bolsa("Salientes (desde el origen)", resultado["potenciales"]["salientes"])
        mostrar_bolsa("Entrantes (hacia el origen)", resultado["potenciales"]["entrantes"])
        for tipo_nombre, bolsa in [("salientes", resultado["potenciales"]["salientes"]),
                                   ("entrantes", resultado["potenciales"]["entrantes"])]:
            for v in bolsa:
                fila = vuelos_a_tabla([v]).iloc[0].to_dict()
                fila = {"Bloque": "Medias señales", "Modo": tipo_nombre, **fila}
                todo_para_csv.append(fila)

    # --- Exportar a CSV ---
    if todo_para_csv:
        buffer = io.StringIO()
        pd.DataFrame(todo_para_csv).to_csv(buffer, index=False)
        st.download_button(
            "⬇️ Exportar todo a CSV",
            data=buffer.getvalue(),
            file_name="oportunidades_vuelos.csv",
            mime="text/csv",
        )
    else:
        st.warning("No se han encontrado vuelos con esos filtros.")
