// Paso de continua a alterna, común a las dos páginas.
const ETA_NOMINAL = 0.96, ETA_REFERENCIA = 0.9637;

// Mismo modelo que pvlib.inverter.pvwatts. Potencias en kW.
function alterna(dc, inversor) {
  if (dc <= 0) return 0;
  const limite = inversor / ETA_NOMINAL, z = dc / limite;
  const eta = ETA_NOMINAL / ETA_REFERENCIA * (-0.0162 * z - 0.0059 / z + 0.9858);
  return Math.max(0, Math.min(eta * dc, inversor));
}

if (typeof module !== 'undefined') module.exports = {alterna};
