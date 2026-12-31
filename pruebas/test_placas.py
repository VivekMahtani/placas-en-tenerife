import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import pvlib

import aemet
import generar
import solar


class Pruebas(unittest.TestCase):
    def dia(self, codigo, mes=1):
        inicio = datetime(2027, mes, 15, 7, tzinfo=aemet.TZ)
        previsto, _ = solar.continua(28.1, -16.7, [(inicio + timedelta(hours=k), codigo, 20, 10) for k in range(13)])
        return {montaje: fila for montaje, fila in zip(solar.MONTAJES, previsto)}

    def test_energia_razonable(self):
        # Un día despejado de enero en el sur de Tenerife: entre 4 y 6 kWh de continua por kWp a 30° sur.
        despejado = self.dia(11)
        self.assertTrue(4 < despejado[30, 180].sum() / 1000 < 6)
        self.assertGreater(despejado[30, 180].sum(), despejado[30, 0].sum())
        self.assertGreater(despejado[30, 90][:4].sum(), despejado[30, 270][:4].sum())

    def test_mas_nubes_menos_energia(self):
        e = [self.dia(c)[30, 180].sum() for c in (11, 12, 13, 14, 15, 16, 26)]
        self.assertEqual(e, sorted(e, reverse=True))

    def test_todos_los_cielos_tienen_transmision(self):
        for codigo in aemet.CIELO:
            self.assertTrue(0 < solar.transmision(codigo) <= 1)

    @unittest.skipUnless(shutil.which("node"), "hace falta Node")
    def test_inversor_igual_que_pvlib(self):
        casos = [(dc, inv) for inv in (1, 4.2, 10) for dc in (.05, .5, 2, 4.3, 4.5, 9, 12)]
        js = Path(__file__).parent.parent / "estatico" / "fotovoltaica.js"
        guion = f"const {{alterna}}=require({json.dumps(str(js))});console.log(JSON.stringify({json.dumps(casos)}.map(c=>alterna(...c))))"
        obtenido = json.loads(subprocess.run(["node", "-e", guion], capture_output=True, text=True, check=True).stdout)
        for (dc, inv), ac in zip(casos, obtenido):
            self.assertAlmostEqual(ac, max(0, float(pvlib.inverter.pvwatts(dc, inv / .96))), places=6)

    def test_leer_horas(self):
        xml = """<?xml version='1.0' encoding='ISO-8859-15'?><root><prediccion><dia fecha="2026-12-24">
<estado_cielo periodo="07">11n</estado_cielo><estado_cielo periodo="19"> </estado_cielo>
<temperatura periodo="07">18</temperatura><temperatura periodo="19">16</temperatura>
<viento periodo="07"><direccion>SE</direccion><velocidad>13</velocidad></viento></dia></prediccion></root>""".encode("iso-8859-15")
        self.assertEqual(aemet.leer_horas(xml), [{"t": "2026-12-24T07", "cielo": 11, "temp": 18, "viento": 13},
                                                 {"t": "2026-12-24T19", "cielo": None, "temp": 16, "viento": None}])

    def test_archivo_guarda_manana_una_sola_vez(self):
        datos = {"elaborado": "x", "municipios": {"adeje": {"horas": [{"t": "2026-12-24T12", "cielo": 11}, {"t": "2026-12-25T12", "cielo": 12}]}}}
        with tempfile.TemporaryDirectory() as d:
            generar.archivar(datos, datetime(2026, 12, 24, 9, tzinfo=aemet.TZ), Path(d))
            self.assertEqual(list(Path(d).iterdir()), [])
            generar.archivar(datos, datetime(2026, 12, 24, 13, tzinfo=aemet.TZ), Path(d))
            guardado = Path(d) / "2026-12-25.json"
            self.assertEqual(json.loads(guardado.read_text())["municipios"]["adeje"], [{"t": "2026-12-25T12", "cielo": 12}])
            generar.archivar({**datos, "elaborado": "y"}, datetime(2026, 12, 24, 15, tzinfo=aemet.TZ), Path(d))
            self.assertEqual(json.loads(guardado.read_text())["elaborado"], "x")


if __name__ == "__main__":
    unittest.main()
