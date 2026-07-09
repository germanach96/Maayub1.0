# CLAUDE.md — Radar de vuelos (Maayub 1.0)

Cuaderno de bitácora del proyecto. Aquí apuntamos lo que vamos **verificando**
sobre la API a medida que probamos. Nada entra aquí "de oídas": solo lo que
hemos visto con una respuesta real.

## Qué es este proyecto

Herramienta PERSONAL (solo para el autor, uso local, sin usuarios ni seguridad
de producción) para DESCUBRIR oportunidades de vuelo desde un aeropuerto de
origen (por defecto BCN). No busca una ruta concreta (para eso está Skyscanner):
rastrea la caché de Aviasales para decir A DÓNDE y CUÁNDO se puede volar barato.

El corazón del proyecto NO es listar vuelos baratos, sino detectar precios
**anormalmente bajos** respecto a lo normal de cada ruta (ver sección Bloques).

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
- `min_trip_duration` / `max_trip_duration` (en días): la API empareja ida y
  vuelta respetando la duración. (Pendiente de re-verificar en este proyecto.)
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

## Pendiente de decidir / investigar
- Lógica de detección de oportunidades (mediana por ruta, umbral de descuento,
  mínimo de muestras). A DISCUTIR antes de implementar.
- Endpoint `get_special_offers` (precios anormalmente bajos): investigar si
  conviene usarlo, combinarlo o ignorarlo.
- Emparejamiento ida/vuelta en modo one-way: de momento NO se empareja; se
  traen las dos bolsas por separado. Se definirá al ver los datos.
- Consultar varios `market` y combinar: para más adelante.

## Estructura del proyecto (se irá construyendo paso a paso)
- `token` — el token (ignorado por git).
- `.gitignore`
- `CLAUDE.md` — este cuaderno.
- (pendiente) config, motor de API, un archivo por bloque, la web (Streamlit).
