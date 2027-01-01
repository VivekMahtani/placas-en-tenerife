"""Genera la web en la carpeta sitio/.

  python generar.py              descarga la predicción de AEMET y genera la web
  python generar.py --guardados  usa la última predicción guardada, sin internet
"""
import itertools
import json
import re
import shutil
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

import aemet
import solar
from municipios import MUNICIPIOS

RAIZ = Path(__file__).parent
SITIO = RAIZ / "sitio"
CACHE = RAIZ / "datos" / "prevision.json"
ARCHIVO = RAIZ / "archivo"
CONFIG = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))
URL = CONFIG["url"].rstrip("/")
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
INICIAL = "santa-cruz-de-tenerife"


def archivar(datos, ahora, carpeta=ARCHIVO):
    """Guarda una vez al día, a partir de las 12, la predicción de mañana. AEMET no conserva las antiguas y
    hacen falta para compararlas con la producción real."""
    manana = str(ahora.date() + timedelta(days=1))
    destino = carpeta / f"{manana}.json"
    if ahora.hour < 12 or destino.exists():
        return
    carpeta.mkdir(exist_ok=True)
    destino.write_text(json.dumps({"elaborado": datos["elaborado"], "municipios": {
        id: [h for h in m["horas"] if h["t"].startswith(manana)] for id, m in datos["municipios"].items()}}, separators=(",", ":")), encoding="utf-8")


def leer_guias(hoy, carpeta=RAIZ / "guias"):
    """Guías de guias/*.md, de la más nueva a la más antigua. Las que tienen fecha futura aún no se publican."""
    guias = []
    for f in carpeta.glob("*.md"):
        cabecera, texto = f.read_text(encoding="utf-8").removeprefix("---\n").split("\n---\n", 1)
        g = {"actualizada": None, **yaml.safe_load(cabecera), "id": f.stem}
        html = markdown.markdown(texto, extensions=["tables", "fenced_code", "sane_lists"])
        n = itertools.count(1)
        html = re.sub("<table>", lambda _: f'<div class="tabla" tabindex="0" role="region" aria-label="Tabla {next(n)}"><table>', html)
        g["html"] = html.replace("<pre>", '<pre tabindex="0" role="region" aria-label="Código">').replace("</table>", "</table></div>")
        if g["fecha"] <= hoy:
            guias.append(g)
    return sorted(guias, key=lambda g: (g["fecha"], g["id"]), reverse=True)


def fecha_larga(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def main():
    if "--guardados" in sys.argv:
        datos = json.loads(CACHE.read_text(encoding="utf-8"))
        ahora = datetime.fromisoformat(datos["generado"]).astimezone(aemet.TZ)
    else:
        datos = aemet.descargar(MUNICIPIOS)
        CACHE.write_text(json.dumps(datos), encoding="utf-8")
        ahora = datetime.fromisoformat(datos["generado"]).astimezone(aemet.TZ)
        archivar(datos, ahora)

    produccion = {m["id"]: solar.prevision(m, datos["municipios"][m["id"]], ahora) for m in MUNICIPIOS}
    if not any(produccion.values()):
        sys.exit("No hay predicción utilizable de AEMET; no se genera la web.")
    shutil.rmtree(SITIO, ignore_errors=True)
    shutil.copytree(RAIZ / "estatico", SITIO / "estatico")
    # Un archivo por municipio, para que la página solo descargue el elegido.
    (SITIO / "datos").mkdir()
    for id, dias in produccion.items():
        (SITIO / "datos" / f"{id}.json").write_text(json.dumps(dias, separators=(",", ":")), encoding="utf-8")

    env = Environment(loader=FileSystemLoader(RAIZ / "plantillas"), autoescape=True, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    shutil.copytree(RAIZ / "datos" / "anual", SITIO / "datos" / "anual")
    comunes = dict(
        web=CONFIG["nombre"], contador=CONFIG["contador"], url=URL, municipios=sorted(MUNICIPIOS, key=lambda m: m["nombre"]),
        inicial=INICIAL, inicial_datos=produccion[INICIAL], inclinaciones=solar.INCLINACIONES, perdidas=round(solar.PERDIDAS * 100),
        elaborado=datetime.fromisoformat(datos["elaborado"]), iso=datos["generado"])
    anuales = {f.stem for f in (RAIZ / "datos" / "anual").glob("*.json")}
    provisional = len(anuales) < len(MUNICIPIOS)
    paginas = {"": "horas.html", "me-compensa/": "compensa.html"}
    # Con datos provisionales, «¿Me compensa?» se puede visitar, pero no se muestra a Google.
    en_google = {"": CONFIG["en_google"], "me-compensa/": CONFIG["en_google"] and not provisional}
    for ruta, plantilla in paginas.items():
        (SITIO / ruta).mkdir(exist_ok=True)
        (SITIO / ruta / "index.html").write_text(env.get_template(plantilla).render(**comunes, anuales=anuales, provisional=provisional, en_google=en_google[ruta], ruta=ruta, raiz="../" if ruta else "./"), encoding="utf-8")
    # Guías: la lista en /guias/ y una página por guía.
    env.filters["fecha_larga"] = fecha_larga
    guias = leer_guias(date.today())
    for ruta, plantilla, guia in [("guias/", "guias.html", None)] + [(f"guias/{g['id']}/", "guia.html", g) for g in guias]:
        en_google[ruta] = CONFIG["en_google"]
        (SITIO / ruta).mkdir(parents=True, exist_ok=True)
        (SITIO / ruta / "index.html").write_text(env.get_template(plantilla).render(**comunes, provisional=provisional, guia=guia, guias=guias, en_google=en_google[ruta], ruta=ruta, raiz="../" * ruta.count("/")), encoding="utf-8")
    # Archivo con el que Search Console comprueba que la web es nuestra. No hay que quitarlo.
    verificacion = CONFIG["verificacion_google"]
    (SITIO / verificacion).write_text(f"google-site-verification: {verificacion}", encoding="utf-8")
    if CONFIG["en_google"]:
        urls = "".join(f"<url><loc>{URL}/{ruta}</loc></url>" for ruta in en_google if en_google[ruta])
        (SITIO / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                           f"{urls}</urlset>\n", encoding="utf-8")
    print(f"Web generada. Predicción de AEMET del {datetime.fromisoformat(datos['elaborado']):%d/%m/%Y %H:%M}, {sum(map(bool, produccion.values()))} municipios.")


if __name__ == "__main__":
    main()
