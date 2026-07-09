# CLAUDE.md — Radar de vuelos (Maayub 1.0)

Cuaderno de bitácora del proyecto. Aquí apuntamos lo que vamos **verificando**
sobre la API a medida que probamos. Nada entra aquí "de oídas": solo lo que
hemos visto con una respuesta real.

## Qué es este proyecto

Herramienta PERSONAL (solo para el autor, uso local, sin usuarios ni seguridad
de producción) para DESCUBRIR oportunidades de vuelo desde un aeropuerto de
origen (por defecto BCN). No busca una ruta concreta (para eso está Skyscanner):
rastrea la caché de Aviasales para decir A DÓNDE y CUÁNDO se puede volar barato.

## Qué es una OPORTUNIDAD (definición vigente, simplificada)

Una oportunidad es, sin más: **un viaje que existe + encaja con el formato
buscado + cabe en el presupuesto** (si se puso uno). La herramienta ENCUENTRA y
MUESTRA; si algo es "ganga" lo juzga el autor con lo que ya sabe.

⚠️ DESCARTADO (antes se planteaba, ya NO se hace): comparar con la mediana/media
histórica de la ruta, umbrales de "-X %", mínimos de muestras. La caché es
irregular y no da para estadística fiable. Nada de rankings por "anomalía".

Lo que genera oportunidades sin necesidad de medias:
- No fijar destino → descubrir a dónde se puede ir.
- Poner presupuesto → "enséñame todo lo que baje de 60 €".
- No fijar mes → barrer varios meses buscando dónde cae barato.

## La fuente de datos

- **API**: Travelpayouts / Aviasales **Data API** (datos de CACHÉ, gratuita,
  no precios en vivo). Los precios son APROXIMADOS y hay que confirmarlos
  abriendo el enlace. Esto es un RADAR, no una agencia.
- **Endpoint principal**: `https://api.travelpayouts.com/aviasales/v3/prices_for_dates`
- **NO usar** la Search API en tiempo real (requiere 50.000 usuarios/mes y
  firmas md5; no cualificamos y no hace falta).

## El token

- Está en el archivo `token` (solo la cadena, 32 caracteres en nuestro caso).
- El código SIEMPRE lo lee de ahí. Nunca escribir el token en el código.
- `token` está en `.gitignore` y **des-rastreado** de git (`git rm --cached`).
- ⚠️ El token se había subido en el commit `e956d17` antes de protegerlo, así
  que está en el historial de GitHub. Recomendación pendiente: regenerar el
  token en el panel de Travelpayouts para invalidar el viejo.

## Cosas VERIFICADAS con respuestas reales

### Autenticación y conexión
- Auth con el parámetro `token=...` en la URL. Funciona (HTTP 200).
- Respuesta envuelta en `{"data":[...], "currency":"eur", "success":true}`.
- **Límite de peticiones**: cabecera `x-rate-limit: 600` con
  `x-rate-limit-reset: 60`. Es decir, **600 peticiones por minuto**. Generoso,
  pero conviene meter pausas si recorremos muchos meses × bloques.

### Parámetros que usamos
- `origin` / `destination`: códigos IATA de aeropuerto (ej. BCN, OPO, AMS).
- `departure_at`: `YYYY-MM` (mes entero) o `YYYY-MM-DD`. Fechas pasadas no dan
  error: devuelven vacío.
- `currency=eur`: OBLIGATORIO. Por defecto la API devuelve RUBLOS.
- `market=es`: mercado/caché de España (para rutas europeas suele ser más rica
  que la rusa, que es la de por defecto). Cada petición bebe de UNA sola caché.
- `one_way=true`: solo ida.
- `limit`: nº máximo de resultados.
- `one_way`: `true` = solo ida (respuestas con `duration_back: 0`, sin
  `return_at`). `false` = **ida y vuelta EMPAREJADA por la API** (trae
  `return_at` y `duration_back` != 0). ✅ VERIFICADO. Por defecto parece
  comportarse como `one_way=true`.
- ⚠️ `min_trip_duration` / `max_trip_duration` (en días): **NO FUNCIONAN en este
  endpoint. La API los IGNORA.** ✅ VERIFICADO 2026-07: misma consulta con 6-8,
  con 1-2 y sin filtro devolvió la MISMA lista de duraciones
  `[0,1,2,2,2,2,3,3,5,5,5,5,6,7,7,7,13,14]`. → Conclusión: el filtro de duración
  (y de días de la semana en el Weekend) lo hacemos NOSOTROS en nuestro código,
  calculando los días entre `departure_at` y `return_at`.
- `direct=true`: solo vuelos directos. (Pendiente de re-verificar.)

### Campos que devuelve cada vuelo (visto en BCN→OPO, 2026-08, one_way)
- `price`: precio aproximado (en la moneda pedida, eur).
- `origin`, `destination` (y `origin_airport`, `destination_airport`).
- `departure_at`: fecha-hora de salida con zona horaria (ej. `2026-08-21T07:00:00+02:00`).
- `airline`: código de aerolínea (VY = Vueling, FR = Ryanair).
- `flight_number`: número de vuelo.
- `transfers`: número de escalas (**0 = directo**). La API NO dice en qué
  aeropuerto es la escala; eso solo se ve abriendo el `link`.
- `return_transfers`: escalas de la vuelta.
- `duration`: duración total en MINUTOS. `duration_to` / `duration_back`:
  ida / vuelta en minutos (vuelta 0 => es solo ida).
- `link`: enlace **PARCIAL**. Hay que anteponer `https://www.aviasales.com`.
- `gate`: proveedor que dio el precio (a veces en ruso, ej. "Авиасейлс"). No
  nos afecta.
- ⚠️ En prices_for_dates a menudo **NO viene `expires_at`** (frescura del dato
  a tener en cuenta). En esta respuesta no vino.

### Sobre resultados vacíos
- Un `data: []` casi nunca es un bug: es que la caché no tiene esa combinación.
  Cuanto más específica la consulta (día exacto, ruta poco transitada), más
  probable el vacío. Se ensancha (mes entero, ruta popular) para comprobar.
- Ejemplo real: BCN→OPO one_way en 2026-08 devolvió 2 vuelos (25€ y 30€).

## Decisiones YA TOMADAS (2026-07)
- **Sin detección de anomalías.** Una oportunidad = viaje que existe + encaja +
  cabe en presupuesto. La herramienta muestra; el autor juzga.
- **Idas sueltas**: en modo one-way NO se emparejan; se muestran por separado.
- **Orden en pantalla**: por precio, de menor a mayor (provisional, revisable).
- **Horizonte sin mes**: barrer **12 meses** hacia delante. (Muchas llamadas →
  meter pausas para respetar el límite de 600/min.)
- **Frescura**: mostrar `expires_at`/`found_at` cuando venga; si no, aviso
  general de "confirma en el enlace".
- **Filtro de duración**: lo hace NUESTRO código (la API ignora
  min/max_trip_duration), calculando días entre `departure_at` y `return_at`.

## Pendiente de investigar (para más adelante)
- Endpoint `get_special_offers`: de momento IGNORADO (encaja con "sin anomalías").
- Consultar varios `market` y combinar.
- Definir el emparejamiento ida/vuelta (hoy: no se empareja).

## Estructura del proyecto (construida)
- `token` — el token (ignorado por git).
- `.gitignore`
- `config.py` — ajustes fijos (origen, moneda, mercado, URL, horizonte 12 meses).
- `api.py` — motor: `leer_token()`, `buscar_vuelos()`, `enlace_completo()`.
- `cazadores.py` — los 5 bloques (motor común `buscar_por_rango` + Bloque 5).
- `buscador.py` — orquestador: junta bloques × meses, aplica tipo/presupuesto.
- `app.py` — la web (Streamlit): formulario, progreso, tablas, export CSV.
- `requirements.txt` — requests, streamlit, pandas.
- `README.md` — cómo instalar y usar.
- `CLAUDE.md` — este cuaderno.

### Cómo se abre la web
`pip install -r requirements.txt` y luego `streamlit run app.py`.
