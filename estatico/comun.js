// Accesibilidad de los formularios, común a las dos calculadoras.

// Lee el resultado a quien usa lector de pantalla, cuando deja de escribir. La primera carga no se anuncia.
let espera = null, primera = true;
function anunciar(texto) {
  clearTimeout(espera);
  if (primera) { primera = false; return; }
  espera = setTimeout(() => { document.getElementById('anuncio').textContent = texto; }, 900);
}

// Dice qué campos están mal y qué valores admiten. Devuelve true si todo está bien.
function revisar(form) {
  const caja = document.getElementById('errores'), mal = [], n = v => (+v).toLocaleString('es-ES', {maximumFractionDigits: 2});
  for (const c of form.querySelectorAll('input')) {
    if (c.validity.valid) { c.removeAttribute('aria-invalid'); c.removeAttribute('aria-describedby'); continue; }
    c.setAttribute('aria-invalid', 'true'); c.setAttribute('aria-describedby', 'errores');
    mal.push(`${c.labels[0].firstChild.textContent.trim()}: escribe un número entre ${n(c.min)} y ${n(c.max)}.`);
  }
  const texto = mal.join(' ');
  if (caja.textContent !== texto) caja.textContent = texto;
  if (mal.length) clearTimeout(espera);
  return !mal.length;
}
