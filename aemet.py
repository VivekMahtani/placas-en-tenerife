"""Descarga la predicción pública por horas de AEMET (XML).

AEMET autoriza la reutilización, también comercial, citándola como fuente:
https://www.aemet.es/es/nota_legal
"""
import math
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Atlantic/Canary")
BASE = "https://www.aemet.es/xml/"

# Código de cielo de AEMET -> estado.
CIELO = {11: "despejado", 12: "poco", 13: "intervalos", 14: "nuboso", 15: "muy", 16: "cubierto", 17: "altas", 81: "niebla", 82: "bruma", 83: "calima"}
for decena, estado in ((2, "lluvia"), (4, "lluvia"), (3, "nieve"), (7, "nieve"), (5, "tormenta"), (6, "tormenta")):
    for unidad in range(1, 7):
        CIELO[decena * 10 + unidad] = estado


def numero(nodo):
    texto = (nodo.text or "").strip() if nodo is not None else ""
    return int(float(texto)) if texto.lstrip("-").replace(".", "", 1).isdigit() else None


def cielo(nodo):
    texto = (nodo.text or "").strip().rstrip("n") if nodo is not None else ""
    return int(texto) if texto.isdigit() else None


def leer_horas(xml):
    """Predicción horaria: lista de {t, cielo, temp, viento}."""
    horas = []
    for dia in ET.fromstring(xml).iter("dia"):
        def por_periodo(etiqueta):
            return {n.get("periodo"): n for n in dia.findall(etiqueta)}
        cielos, vientos = por_periodo("estado_cielo"), por_periodo("viento")
        for p, n in sorted(por_periodo("temperatura").items()):
            temp = numero(n)
            if temp is None:
                continue
            viento = vientos.get(p)
            horas.append({"t": f"{dia.get('fecha')}T{p}", "cielo": cielo(cielos.get(p)), "temp": temp,
                          "viento": numero(viento.find("velocidad")) if viento is not None else None})
    return horas


def bajar(ruta):
    pet = urllib.request.Request(BASE + ruta, headers={"User-Agent": "placas-en-tenerife/1.0"})
    for intento in range(3):
        try:
            with urllib.request.urlopen(pet, timeout=30) as r:
                time.sleep(.4)  # sin prisas: no queremos cargar los servidores de AEMET
                return r.read()
        except OSError:
            if intento == 2:
                raise
            time.sleep(5)


def descargar(municipios):
    datos = {"generado": datetime.now(timezone.utc).isoformat(timespec="minutes"), "elaborado": "", "municipios": {}}
    for m in municipios:
        xml = bajar(f"municipios_h/localidad_h_{m['ine']}.xml")
        datos["elaborado"] = max(datos["elaborado"], ET.fromstring(xml).findtext("elaborado", ""))
        datos["municipios"][m["id"]] = {"horas": leer_horas(xml)}
    return datos


def sol_del_dia(fecha, lat=28.3, lon=-16.6):
    """Salida y puesta del sol en hora canaria."""
    n = fecha.timetuple().tm_yday
    b = 2 * math.pi * (n - 81) / 364
    ecuacion = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)
    decl = math.radians(23.45) * math.sin(2 * math.pi * (284 + n) / 365)
    la = math.radians(lat)
    cos_h = (math.sin(math.radians(-0.833)) - math.sin(la) * math.sin(decl)) / (math.cos(la) * math.cos(decl))
    medio = math.degrees(math.acos(cos_h)) * 4
    base = datetime(fecha.year, fecha.month, fecha.day, tzinfo=timezone.utc)
    return tuple((base + timedelta(minutes=720 - 4 * lon - ecuacion + s * medio)).astimezone(TZ) for s in (-1, 1))
