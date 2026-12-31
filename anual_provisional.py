"""Datos anuales provisionales para «¿Me compensa?» mientras PVGIS no responde.

Parte de resultados de PVGIS publicados por Enaro (35° al sur, 14 % de pérdidas) para seis lugares:
https://enaro.es/placas-solares/tenerife. Los meses siguen el reparto de Santa Cruz.
Los días y las horas son una estimación, no medidas. `anual.py` sustituye estos archivos.
"""
import json
import numpy as np,pandas as pd,pvlib,anual,solar
from municipios import MUNICIPIOS
SC=[129.6,126.5,154.8,154.3,155.7,152.2,165.8,167.3,154.9,143.1,122.4,123.0]
AN={'santa-cruz-de-tenerife':1749.49,'la-laguna':1735.60,'arona':1701.81,'granadilla-de-abona':1685.52,'adeje':1626.91,'puerto-de-la-cruz':1417.01}
T=[18,18,19,19,20,22,24,25,24,23,21,19]
anual.CARPETA.mkdir(parents=True,exist_ok=True)
for m in MUNICIPIOS:
    if m['id'] not in AN: continue
    t=pd.date_range('2021-01-01','2021-12-31 23:00',freq='h',tz='UTC')
    c=t+pd.Timedelta(minutes=30)
    loc=pvlib.location.Location(m['lat'],m['lon'],altitude=pvlib.location.lookup_altitude(m['lat'],m['lon']))
    sol=loc.get_solarposition(c);g0=loc.get_clearsky(c,solar_position=sol)['ghi'].to_numpy()
    mes=t.month.to_numpy();h=t.hour.to_numpy();aire=np.array(T)[mes-1]+3*np.sin((h-9)/24*2*np.pi);v=np.full(len(t),3.)
    niv=np.array([.6,1.1,1.3])[(t.dayofyear.to_numpy())%3]
    ghi=np.zeros(len(t))
    def comp(g):
        p=pvlib.irradiance.erbs(g,sol['zenith'].to_numpy(),c);return np.nan_to_num(p['dni']),np.nan_to_num(p['dhi'])
    lo,hi=np.full(12,.2),np.full(12,1.3);obj=np.array(SC)/sum(SC)*AN[m['id']]
    for _ in range(18):
        K=(lo+hi)/2;ghi=g0*np.minimum(1.02,niv*K[mes-1]);dni,dhi=comp(ghi)
        w=solar.vatios(ghi,dni,dhi,sol,aire,v,[(35,180)])[0];e=np.array([w[mes==x+1].sum()/1000 for x in range(12)])
        hi=np.where(e>obj,K,hi);lo=np.where(e>obj,lo,K)
    df=pd.DataFrame(dict(ghi=ghi,dni=dni,dhi=dhi,temp_air=aire,wind_speed=v),index=t)
    d=anual.resumir(df,m['lat'],m['lon'],.5)
    json.dump(d,open(anual.CARPETA/f"{m['id']}.json",'w'),separators=(',',':'))
    n=len(anual.HORAS);f=lambda k:sum(q*sum(d['w'][k][j*n:(j+1)*n]) for j,q in enumerate(np.ravel(d['dias'])))/1000
    print(m['id'],round(e.sum()),obj.sum().round(),K.round(2),round(f('30-180')),round(f('20-180')),round(f('20-0')),round(f('0-180')))
