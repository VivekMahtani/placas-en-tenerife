"""Producción de un año típico por municipio, para la página «¿Me compensa?». Se ejecuta una sola vez:

  python anual.py

Descarga de PVGIS (Comisión Europea) el año meteorológico típico, con el relieve que tapa el sol, y calcula con pvlib
los vatios de continua por kWp. Para que el autoconsumo no salga inflado, no guarda la media de cada mes: separa sus
días en flojos, medios y buenos, y guarda la media por horas de cada grupo.
"""
import json
from datetime import timedelta
from pathlib import Path

import numpy as np
import pvlib

import aemet
import solar
from municipios import MUNICIPIOS

CARPETA = Path(__file__).parent / "datos" / "anual"
INCLINACIONES = [0, 10, 20, 30, 45]
MONTAJES = [(0, 180)] + [(i, o) for i in INCLINACIONES if i for o in solar.ORIENTACIONES]
HORAS = range(6, 22)  # hora local; fuera de aquí no hay sol en Tenerife


def resumir(tmy, lat, lon, desfase=0):
    """'tmy' trae ghi, dni, dhi, temp_air y wind_speed por horas UTC. 'desfase' son las horas entre la marca y la medida."""
    t = tmy.index + timedelta(hours=desfase)
    sol = pvlib.solarposition.get_solarposition(t, lat, lon)
    w = solar.vatios(*(tmy[c].to_numpy() for c in ("ghi", "dni", "dhi")), sol, tmy["temp_air"].to_numpy(), tmy["wind_speed"].to_numpy(), MONTAJES)
    local = t.tz_convert(aemet.TZ)
    dia, mes, hora = local.dayofyear.to_numpy(), local.month.to_numpy(), local.hour.to_numpy()
    grupos, dias = [], []
    for m in range(1, 13):
        radiacion = {d: tmy["ghi"].to_numpy()[dia == d].sum() for d in np.unique(dia[mes == m])}
        orden = np.array(sorted(radiacion, key=radiacion.get))
        partes = np.array_split(orden, 3)
        dias.append([len(p) for p in partes])
        grupos += [np.isin(dia, p) & (mes == m) for p in partes]
    serie = {f"{i}-{o}": [round(float(fila[g & (hora == h)].sum() / n)) if (g & (hora == h)).any() else 0
                          for g, n in zip(grupos, np.ravel(dias)) for h in HORAS] for (i, o), fila in zip(MONTAJES, w)}
    return {"horas": [HORAS[0], HORAS[-1]], "dias": dias, "w": serie}


def main():
    CARPETA.mkdir(parents=True, exist_ok=True)
    for m in MUNICIPIOS:
        tmy, meta = pvlib.iotools.get_pvgis_tmy(m["lat"], m["lon"], url="https://re.jrc.ec.europa.eu/api/v5_3/", timeout=60)[:2]
        desfase = meta["inputs"]["location"].get("irradiance_time_offset", 0)
        datos = resumir(tmy, m["lat"], m["lon"], desfase)
        (CARPETA / f"{m['id']}.json").write_text(json.dumps(datos, separators=(",", ":")), encoding="utf-8")
        n = len(HORAS)
        kwh = sum(d * sum(datos["w"]["20-180"][k * n:(k + 1) * n]) for k, d in enumerate(np.ravel(datos["dias"]))) / 1000
        print(f"{m['nombre']}: {kwh:.0f} kWh de continua por kWp a 20° sur (desfase {desfase})")


if __name__ == "__main__":
    main()
