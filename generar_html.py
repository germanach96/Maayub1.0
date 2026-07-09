"""
generar_html.py — Crea un HTML autocontenido con los datos ya dentro.

Por qué existe: la API de Aviasales NO permite llamadas desde un navegador
(no envía cabeceras CORS), así que un HTML no puede consultarla en vivo. La
solución: ejecutamos la búsqueda aquí (en Python, que sí puede) y "horneamos"
los resultados dentro de un archivo HTML que se abre con doble clic.

Uso:
    python generar_html.py

Genera 'radar_vuelos.html'. Es una FOTO del momento en que se ejecuta.
Para datos frescos, se vuelve a ejecutar.
"""

import datetime
import json

import api
import buscador
import config


def _dias(vuelo):
    salida = (vuelo.get("departure_at") or "")[:10]
    vuelta = (vuelo.get("return_at") or "")[:10]
    if not salida or not vuelta:
        return None
    try:
        d1 = datetime.date.fromisoformat(salida)
        d2 = datetime.date.fromisoformat(vuelta)
        return (d2 - d1).days
    except ValueError:
        return None


def _registro(vuelo, bloque, modo):
    """Convierte un vuelo de la API en un registro compacto para la tabla."""
    return {
        "bloque": bloque,
        "modo": modo,
        "origen": vuelo.get("origin"),
        "destino": vuelo.get("destination"),
        "precio": vuelo.get("price"),
        "salida": (vuelo.get("departure_at") or "")[:16].replace("T", " "),
        "vuelta": (vuelo.get("return_at") or "")[:16].replace("T", " "),
        "dias": _dias(vuelo),
        "escalas": vuelo.get("transfers"),
        "aerolinea": vuelo.get("airline"),
        "frescura": vuelo.get("expires_at") or vuelo.get("found_at") or "",
        "enlace": api.enlace_completo(vuelo),
    }


def recolectar(origen):
    """Ejecuta el buscador completo y aplana todo en una lista de registros."""
    def progreso(hecho, total, texto):
        print(f"  [{hecho}/{total}] {texto}")

    print(f"Buscando desde {origen} (12 meses, todos los bloques)...")
    resultado = buscador.buscar(
        origen=origen, formato=None, tipo=None, mes=None,
        presupuesto=None, incluir_potenciales=True, progreso=progreso,
    )

    registros = []
    for nombre, bolsas in resultado["bloques"].items():
        for v in bolsas["ida_vuelta"]:
            registros.append(_registro(v, nombre, "Ida y vuelta"))
        for v in bolsas["solo_ida"]:
            registros.append(_registro(v, nombre, "Solo ida"))

    if resultado["potenciales"]:
        for v in resultado["potenciales"]["salientes"]:
            registros.append(_registro(v, "Medias señales", "Saliente (desde origen)"))
        for v in resultado["potenciales"]["entrantes"]:
            registros.append(_registro(v, "Medias señales", "Entrante (hacia origen)"))

    return resultado["meses"], registros


def construir_html(origen, meses, registros):
    generado = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    datos_json = json.dumps(registros, ensure_ascii=False)
    bloques = ["(todos)"] + sorted({r["bloque"] for r in registros})
    modos = ["(todos)"] + sorted({r["modo"] for r in registros})

    # Se rellena la plantilla. Usamos marcadores {{...}} para no chocar con el CSS/JS.
    html = PLANTILLA
    html = html.replace("{{ORIGEN}}", origen)
    html = html.replace("{{GENERADO}}", generado)
    html = html.replace("{{MESES}}", ", ".join(meses))
    html = html.replace("{{TOTAL}}", str(len(registros)))
    html = html.replace("{{OPCIONES_BLOQUE}}",
                        "".join(f"<option>{b}</option>" for b in bloques))
    html = html.replace("{{OPCIONES_MODO}}",
                        "".join(f"<option>{m}</option>" for m in modos))
    html = html.replace("{{DATOS_JSON}}", datos_json)
    return html


PLANTILLA = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Radar de vuelos — {{ORIGEN}}</title>
<style>
  :root { color-scheme: light dark; }
  * { box-sizing: border-box; }
  body {
    font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    margin: 0; padding: 0 16px 48px; line-height: 1.4;
    background: #fafafa; color: #1a1a1a;
  }
  @media (prefers-color-scheme: dark) {
    body { background: #16181c; color: #e8e8e8; }
    .card, thead th { background: #22252b !important; }
    tbody tr:nth-child(even) { background: #1c1f24; }
    input, select { background: #22252b; color: #e8e8e8; border-color: #3a3f47; }
    a { color: #6db3ff; }
  }
  header { max-width: 1100px; margin: 0 auto; padding: 24px 0 8px; }
  h1 { margin: 0 0 4px; font-size: 1.5rem; }
  .sub { opacity: .75; font-size: .9rem; }
  .aviso {
    max-width: 1100px; margin: 12px auto; padding: 10px 14px; border-radius: 8px;
    background: #fff6d6; color: #6b5300; font-size: .88rem;
  }
  @media (prefers-color-scheme: dark) { .aviso { background: #3a3413; color: #f0dd8a; } }
  .card {
    max-width: 1100px; margin: 16px auto; background: #fff; border-radius: 12px;
    padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,.08);
  }
  .filtros { display: flex; flex-wrap: wrap; gap: 12px; align-items: end; }
  .campo { display: flex; flex-direction: column; gap: 4px; }
  .campo label { font-size: .78rem; opacity: .8; }
  input, select {
    padding: 7px 9px; border: 1px solid #d0d0d0; border-radius: 7px; font-size: .9rem;
  }
  .contador { max-width: 1100px; margin: 8px auto; font-size: .9rem; opacity: .8; }
  .tabla-wrap { max-width: 1100px; margin: 0 auto; overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-size: .88rem; }
  thead th {
    position: sticky; top: 0; background: #f0f0f0; text-align: left;
    padding: 9px 10px; border-bottom: 2px solid #ddd; cursor: pointer; white-space: nowrap;
  }
  tbody td { padding: 8px 10px; border-bottom: 1px solid #eee; white-space: nowrap; }
  @media (prefers-color-scheme: dark) { tbody td { border-bottom-color: #2a2e35; } }
  .precio { font-weight: 700; }
  .directo { color: #1a9e5a; font-weight: 600; }
  .badge { font-size: .72rem; padding: 1px 7px; border-radius: 20px; background: #eef; color: #335; }
  @media (prefers-color-scheme: dark) { .badge { background: #26303f; color: #9cc2ff; } }
  a.abrir { text-decoration: none; font-weight: 600; }
  .vacio { text-align: center; padding: 30px; opacity: .6; }
</style>
</head>
<body>
<header>
  <h1>🛫 Radar de vuelos — {{ORIGEN}}</h1>
  <div class="sub">Foto generada el {{GENERADO}} · Meses: {{MESES}} · {{TOTAL}} vuelos</div>
</header>

<div class="aviso">
  ⚠️ Precios de <strong>caché</strong> (aproximados y pueden estar caducados). Esto es un
  <strong>radar</strong>: confirma siempre abriendo el enlace del vuelo.
</div>

<div class="card">
  <div class="filtros">
    <div class="campo">
      <label>Bloque</label>
      <select id="f-bloque">{{OPCIONES_BLOQUE}}</select>
    </div>
    <div class="campo">
      <label>Tipo</label>
      <select id="f-modo">{{OPCIONES_MODO}}</select>
    </div>
    <div class="campo">
      <label>Presupuesto máx (€)</label>
      <input id="f-precio" type="number" min="0" placeholder="sin límite" style="width:130px">
    </div>
    <div class="campo">
      <label>Buscar destino</label>
      <input id="f-destino" type="text" placeholder="ej. AMS" style="width:130px">
    </div>
    <div class="campo">
      <label><input type="checkbox" id="f-directo"> Solo directos</label>
    </div>
  </div>
</div>

<div class="contador" id="contador"></div>
<div class="tabla-wrap">
  <table>
    <thead>
      <tr>
        <th data-col="bloque">Bloque</th>
        <th data-col="modo">Tipo</th>
        <th data-col="destino">Destino</th>
        <th data-col="precio">Precio €</th>
        <th data-col="salida">Salida</th>
        <th data-col="vuelta">Vuelta</th>
        <th data-col="dias">Días</th>
        <th data-col="escalas">Escalas</th>
        <th data-col="aerolinea">Aerolínea</th>
        <th>Enlace</th>
      </tr>
    </thead>
    <tbody id="cuerpo"></tbody>
  </table>
</div>

<script>
const DATOS = {{DATOS_JSON}};
let ordenCol = "precio", ordenAsc = true;

const $ = id => document.getElementById(id);

function filtrar() {
  const bloque = $("f-bloque").value;
  const modo = $("f-modo").value;
  const precioMax = parseFloat($("f-precio").value);
  const destino = $("f-destino").value.trim().toUpperCase();
  const soloDirectos = $("f-directo").checked;

  let filas = DATOS.filter(r => {
    if (bloque !== "(todos)" && r.bloque !== bloque) return false;
    if (modo !== "(todos)" && r.modo !== modo) return false;
    if (!isNaN(precioMax) && r.precio > precioMax) return false;
    if (destino && !(r.destino || "").includes(destino) && !(r.origen || "").includes(destino)) return false;
    if (soloDirectos && r.escalas !== 0) return false;
    return true;
  });

  filas.sort((a, b) => {
    let x = a[ordenCol], y = b[ordenCol];
    if (x == null) x = ""; if (y == null) y = "";
    if (typeof x === "number" && typeof y === "number") return ordenAsc ? x - y : y - x;
    return ordenAsc ? String(x).localeCompare(String(y)) : String(y).localeCompare(String(x));
  });

  pintar(filas);
}

function pintar(filas) {
  $("contador").textContent = filas.length + " vuelos mostrados";
  const cuerpo = $("cuerpo");
  if (!filas.length) {
    cuerpo.innerHTML = '<tr><td colspan="10" class="vacio">Sin resultados con estos filtros.</td></tr>';
    return;
  }
  cuerpo.innerHTML = filas.map(r => `
    <tr>
      <td><span class="badge">${r.bloque}</span></td>
      <td>${r.modo}</td>
      <td><strong>${r.origen} → ${r.destino}</strong></td>
      <td class="precio">${r.precio} €</td>
      <td>${r.salida || "—"}</td>
      <td>${r.vuelta || "—"}</td>
      <td>${r.dias == null ? "—" : r.dias}</td>
      <td>${r.escalas === 0 ? '<span class="directo">directo</span>' : r.escalas}</td>
      <td>${r.aerolinea || "—"}</td>
      <td><a class="abrir" href="${r.enlace}" target="_blank" rel="noopener">Abrir ✈</a></td>
    </tr>`).join("");
}

// Ordenar al pulsar cabeceras
document.querySelectorAll("th[data-col]").forEach(th => {
  th.addEventListener("click", () => {
    const col = th.dataset.col;
    if (ordenCol === col) ordenAsc = !ordenAsc; else { ordenCol = col; ordenAsc = true; }
    filtrar();
  });
});

["f-bloque","f-modo","f-precio","f-destino","f-directo"].forEach(id =>
  $(id).addEventListener("input", filtrar));

filtrar();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    origen = config.ORIGEN_POR_DEFECTO
    meses, registros = recolectar(origen)
    html = construir_html(origen, meses, registros)
    with open("radar_vuelos.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nListo: radar_vuelos.html con {len(registros)} vuelos.")
