# Placas en Tenerife

Web que estima, hora a hora, cuánta energía darán tus placas solares hoy y mañana en los 31 municipios de Tenerife.

## Cómo calcula

1. `aemet.py` descarga la predicción por horas de cada municipio: cielo, temperatura y viento. No hace falta token. AEMET permite reutilizarla si se la cita (https://www.aemet.es/es/nota_legal).
2. `solar.py` estima la radiación con [pvlib](https://pvlib-python.readthedocs.io/) y calcula los vatios de continua por kWp para cada inclinación y orientación.
3. `estatico/fotovoltaica.js` los multiplica por la potencia del usuario y aplica el inversor según el ratio DC/AC, con el mismo modelo que `pvlib.inverter.pvwatts`.

La página «¿Me compensa?» (`plantillas/compensa.html` y `estatico/compensa.js`) cruza la producción de un año típico, guardada en `datos/anual/`, con el consumo del usuario. `anual.py` crea esos archivos con datos de PVGIS. Los actuales los hizo `anual_provisional.py`, porque PVGIS no respondía. Mientras no estén los 31 municipios, los datos son provisionales y la página lleva `noindex`.

## Guías

Cada archivo de `guias/` es una guía, escrita en Markdown. La cabecera lleva `titulo` (70 caracteres como máximo), `desc` (160), `fecha` y, si se revisa, `actualizada`. El nombre del archivo es su dirección. Con una fecha futura no se publica hasta ese día. La automatización de la guía del termo lee `datos/<municipio>.json` de la web: no cambies ese formato sin actualizarla.

## Usarla en tu ordenador

    pip install -r requirements.txt
    python generar.py
    python -m http.server -d sitio

Después abre http://localhost:8000. `python generar.py --guardados` usa la predicción guardada en `datos/`, sin internet.

## Publicación

`.github/workflows/publicar.yml` actualiza la web cada hora con GitHub Pages. Una vez al día guarda en `archivo/` la predicción del día siguiente, para compararla con producción real.

## Límites

- AEMET no da la radiación por municipio. La reducción por nubes es una estimación, en `NUBES` y `ESPECIALES` de `solar.py`, sin ajustar todavía con producción real.
- No cuenta sombras ni montañas.
- No subas a este repositorio datos de producción de particulares: es público.

Las letras Figtree tienen licencia SIL OFL.

## Accesibilidad

El objetivo es cumplir las WCAG 2.2, nivel AA. Al cambiar algo:

- El texto normal necesita un contraste de 4,5:1 en todo el degradado del fondo, también en su parte más clara.
- Lo que solo se ve en un icono o un color tiene que estar también en texto (clase `oculto` para lectores de pantalla).
- Todo debe poder usarse con el teclado, con el foco visible, y los botones deben medir al menos 24 × 24 píxeles.
- Comprueba las páginas con [axe](https://github.com/dequelabs/axe-core) y a 320 píxeles de ancho.
