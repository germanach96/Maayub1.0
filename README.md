# 🛫 Radar de vuelos (Maayub 1.0)

Herramienta **personal y local** para descubrir oportunidades de vuelo desde un
aeropuerto de origen (por defecto **BCN**). No busca una ruta concreta (para eso
está Skyscanner): rastrea la **caché de Aviasales** para decir **a dónde** y
**cuándo** se puede volar barato.

Es un **RADAR**, no una agencia: los precios son de caché (aproximados y pueden
estar caducados). Siempre hay que **confirmarlos abriendo el enlace**.

## Qué es una "oportunidad"

Un viaje que **existe**, **encaja con el formato** que buscas y **cabe en tu
presupuesto**. La herramienta encuentra y muestra; si algo es una ganga, lo
juzgas tú. (No compara con medias históricas ni detecta "anomalías".)

## Instalación

Necesitas Python 3. Desde la carpeta del proyecto:

```bash
pip install -r requirements.txt
```

Además, tiene que existir un archivo llamado `token` en la carpeta, con tu token
de Travelpayouts dentro (solo la cadena). **Ese archivo no se sube a git.**

## Cómo usarla (la web)

```bash
streamlit run app.py
```

Se abre sola en el navegador. Rellenas el formulario:

- **Origen** (obligatorio, por defecto BCN).
- **Tiempo de viaje** (opcional): Fin de semana / 1 / 2 / 3 semanas. Vacío = todos.
- **Tipo** (opcional): ida y vuelta / solo ida. Vacío = ambos.
- **Mes** (opcional, `YYYY-MM`). Vacío = barre los próximos 12 meses.
- **Presupuesto** (opcional). 0 = sin límite.
- **Medias señales** (Bloque 5): one-ways sueltos en ambas direcciones.

Le das a *Buscar*, esperas (hace muchas llamadas) y ves los resultados por
bloque, con enlace a Aviasales y opción de exportar a CSV.

## Los 5 cazadores (bloques)

1. **Weekend Hunter** — salir jueves/viernes, volver el domingo (2-3 días).
2. **One Week Hunter** — 6-8 días.
3. **Two Weeks Hunter** — 13-15 días.
4. **Three Weeks Hunter** — 20-22 días.
5. **Potential Opportunities** — "medias señales": one-ways sueltos (origen →
   cualquier sitio, y cualquier sitio → origen), sin emparejar.

## Estructura del proyecto

| Archivo | Qué hace |
|---|---|
| `token` | Tu token de la API (ignorado por git). |
| `config.py` | Ajustes fijos (origen, moneda, mercado, URL, horizonte). |
| `api.py` | El motor: lee el token y llama a la API de Aviasales. |
| `cazadores.py` | Los 5 bloques de búsqueda. |
| `buscador.py` | El orquestador: junta bloques y meses. |
| `app.py` | La web (Streamlit). |
| `CLAUDE.md` | Cuaderno con lo aprendido de la API. |

## Aviso importante

Los precios vienen de una caché gratuita: son **aproximados** y pueden estar
**caducados**. Esta herramienta te da la **dirección** ("ahí puede haber algo
barato"), no el precio exacto. **Confirma siempre en el enlace.**
