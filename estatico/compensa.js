// ¿Me compensa?: cruza la producción de un año típico con el consumo del usuario.
if (typeof require !== 'undefined') globalThis.alterna = require('./inversor.js').alterna;

// Reparto aproximado del consumo en las 24 horas del día. Se normaliza para que sume 1.
const PERFILES = {
  fuera: [3, 2, 2, 2, 2, 3, 5, 6, 4, 2, 2, 2, 2, 3, 3, 3, 3, 4, 6, 8, 10, 10, 8, 5],
  normal: [3, 2, 2, 2, 2, 2, 3, 4, 4, 4, 4, 4, 5, 6, 5, 4, 4, 4, 5, 6, 7, 7, 6, 5],
  casa: [2, 2, 2, 2, 2, 2, 3, 4, 6, 7, 7, 7, 7, 7, 6, 5, 5, 5, 5, 5, 5, 5, 4, 3],
};
const DEGRADACION = 0.005, VIDA = 25;
const costeEstimado = kwp => 2000 + 1100 * kwp;

// Energía de cada mes en kWh: usada en casa, vertida y comprada.
function balanceAnual(datos, montaje, kwp, ratio, consumoMes, perfil) {
  const p = PERFILES[perfil], suma = p.reduce((a, b) => a + b), diario = consumoMes * 12 / 365;
  const [h0, h1] = datos.horas, n = h1 - h0 + 1, w = datos.w[montaje];
  return datos.dias.map((grupos, mes) => {
    let casa = 0, red = 0, dias = 0;
    grupos.forEach((d, g) => {
      dias += d;
      for (let k = 0; k < n; k++) {
        const ac = alterna(w[(mes * 3 + g) * n + k] / 1000 * kwp, kwp / ratio), gasto = diario * p[h0 + k] / suma;
        casa += d * Math.min(ac, gasto);
        red += d * Math.max(0, ac - gasto);
      }
    });
    return {casa, red, compra: diario * dias - casa};
  });
}

// La compensación no puede superar lo que cuesta la energía comprada ese mes.
const ahorroAnual = (meses, luz, excedente) => meses.reduce((s, m) => s + m.casa * luz + Math.min(m.red * excedente, m.compra * luz), 0);

function plazo(ahorro, mantenimiento, inversion) {
  let acumulado = 0, anos = inversion <= 0 ? 0 : null;
  for (let a = 0; a < VIDA; a++) {
    const neto = ahorro * (1 - DEGRADACION) ** a - mantenimiento;
    if (anos === null && acumulado + neto >= inversion) anos = a + (inversion - acumulado) / neto;
    acumulado += neto;
  }
  return {anos, balance: acumulado - inversion};
}

if (typeof module !== 'undefined') module.exports = {balanceAnual, ahorroAnual, plazo, costeEstimado, PERFILES};

if (typeof document !== 'undefined') {
  const $ = id => document.getElementById(id), form = $('campos'), CLAVE = 'compensa', datos = {};
  const num = (v, d = 0) => v.toLocaleString('es-ES', {minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: 'always'});
  const MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
  const suma = a => a.reduce((x, y) => x + y, 0);
  const CAMPOS = ['m', 'consumo', 'perfil', 'kwp', 'i', 'o', 'coste', 'ayudas', 'luz', 'excedente', 'mantenimiento', 'ratio'];

  function pintar(d) {
    const v = k => +form[k].value, montaje = form.i.value === '0' ? '0-180' : form.i.value + '-' + form.o.value;
    form.o.disabled = form.i.value === '0';
    form.coste.placeholder = num(costeEstimado(v('kwp')));
    const calcular = (kwp, coste) => {
      const meses = balanceAnual(d, montaje, kwp, v('ratio'), v('consumo'), form.perfil.value);
      const ahorro = ahorroAnual(meses, v('luz'), v('excedente'));
      return {meses, ahorro, ...plazo(ahorro, v('mantenimiento'), coste - v('ayudas'))};
    };
    const kwp = v('kwp'), propio = form.coste.value !== '', coste = propio ? v('coste') : costeEstimado(kwp), r = calcular(kwp, coste);

    $('anos').innerHTML = r.anos === null ? `+${VIDA}<small> años</small>` : `${num(r.anos, r.anos < 10 ? 1 : 0)}<small> años</small>`;
    $('veredicto').textContent = r.anos === null ? 'Con estos números, no compensa' : r.anos <= 8 ? 'Sí, parece que te compensa' : r.anos <= 13 ? 'Puede compensarte, pero sin prisas' : 'Así, difícil que te compense';
    $('resumen').textContent = r.anos === null ? `No recuperarías el dinero ni en ${VIDA} años` : 'Es lo que tardarías en recuperar el dinero';
    $('ahorro').innerHTML = `${num(r.ahorro)}<small> €</small>`;
    const produccion = suma(r.meses.map(m => m.casa + m.red)), casa = suma(r.meses.map(m => m.casa));
    $('ahorro-nota').textContent = `Producirías unos ${num(produccion)} kWh y usarías en casa el ${num(casa / produccion * 100)} %`;
    $('coste').innerHTML = `${num(coste - v('ayudas'))}<small> €</small>`;
    $('coste-nota').textContent = (propio ? 'El que has escrito' : 'Precio orientativo') + (v('ayudas') ? ', con las ayudas restadas' : ', sin ayudas');
    $('cubierto').innerHTML = `${num(casa / (v('consumo') * 12) * 100)}<small> %</small>`;
    $('balance').innerHTML = `${r.balance > 0 ? '+' : ''}${num(r.balance)}<small> €</small>`;

    anunciar(`${$('veredicto').textContent}. ${r.anos === null ? $('resumen').textContent : 'Recuperarías el dinero en ' + $('anos').textContent}. Ahorro el primer año: ${num(r.ahorro)} €.`);

    // Tamaño con el que antes se recupera el dinero, con el coste estimado.
    const s = $('sugerencia');
    s.replaceChildren();
    if (!propio) {
      let mejor = null;
      for (let x = 1; x <= 15; x += 0.5) {
        const a = calcular(x, costeEstimado(x)).anos;
        if (a !== null && (!mejor || a < mejor.a)) mejor = {x, a};
      }
      if (mejor && Math.abs(mejor.x - kwp) >= 0.5 && (r.anos === null || r.anos - mejor.a > 0.2)) {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'enlace'; b.textContent = `Probar con ${num(mejor.x, 1)} kWp`;
        b.onclick = () => { form.kwp.value = mejor.x; actualizar(); form.kwp.focus(); };
        s.append(`Con tu consumo, el dinero se recupera antes con unos ${num(mejor.x, 1)} kWp. `, b);
      }
    }

    const maximo = Math.max(...r.meses.map(m => m.casa + m.red));
    const detalle = k => { const m = r.meses[k]; $('detalle').textContent = `${MESES[k]}: usas ${num(m.casa)} kWh, viertes ${num(m.red)} y compras ${num(m.compra)}`; };
    $('barras').replaceChildren(...r.meses.map((m, k) => {
      const b = document.createElement('button');
      b.type = 'button'; b.setAttribute('aria-label', `${MESES[k]}: ${num(m.casa)} kWh en casa, ${num(m.red)} a la red y ${num(m.compra)} comprados`);
      b.innerHTML = `<i class="red" style="height:${m.red / maximo * 180}px"></i><i class="uso" style="height:${m.casa / maximo * 180}px"></i><span aria-hidden="true">${MESES[k][0]}</span>`;
      b.onpointerenter = b.onfocus = b.onclick = () => detalle(k);
      return b;
    }));
    detalle(new Date().getMonth());
    $('tabla').replaceChildren(...r.meses.map((m, k) => {
      const f = document.createElement('tr');
      const c = f.appendChild(document.createElement('th')); c.scope = 'row'; c.textContent = MESES[k];
      for (const t of [num(m.casa), num(m.red), num(m.compra)]) f.appendChild(document.createElement('td')).textContent = t;
      return f;
    }));
  }

  async function actualizar() {
    const id = form.m.value;
    if (!revisar(form)) {
      $('veredicto').textContent = 'Revisa los datos';
      $('anos').textContent = '–';
      $('resumen').textContent = 'Falta un dato, o alguno se ha pasado de la raya. Mira debajo del formulario.';
      return;
    }
    try { localStorage.setItem(CLAVE, JSON.stringify(Object.fromEntries(CAMPOS.map(k => [k, form[k].value])))); } catch {}
    if (!datos[id]) {
      try {
        const r = await fetch('../datos/anual/' + id + '.json');
        if (!r.ok) throw new Error(r.status);
        datos[id] = await r.json();
      } catch {
        if (form.m.value === id) { $('resumen').textContent = 'Este municipio no ha querido cargar. Prueba otra vez.'; anunciar($('resumen').textContent); }
        return;
      }
    }
    if (form.m.value === id) pintar(datos[id]);
  }

  try {
    const g = JSON.parse(localStorage.getItem(CLAVE)) || {};
    for (const k of CAMPOS) if (k in g) {
      const antes = form[k].value;
      form[k].value = g[k];
      if (!form[k].validity.valid || form[k].tagName === 'SELECT' && !form[k].value) form[k].value = antes;
    }
  } catch {}
  form.addEventListener('input', actualizar);
  form.addEventListener('submit', e => e.preventDefault());
  actualizar();
}
