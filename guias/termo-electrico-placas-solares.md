---
titulo: "Termo eléctrico con placas solares: caliéntalo con el sol"
desc: Cómo usar un termo eléctrico con placas solares en Tenerife, con un programador o con Home Assistant y la previsión del día siguiente.
fecha: 2027-01-01
---
Tienes placas en la azotea y el termo calentando a las once de la noche. O sea, le malvendes el sol a la red por la tarde y le compras la luz por la noche. Mal negocio.

**La solución es sencilla: que el termo caliente de 12 a 16 h.** Puedes hacerlo con un programador de toda la vida o con Home Assistant, que además mira la previsión y cambia de plan si viene un día feo.

## Cómo funciona un termo eléctrico con placas solares

No necesitas un termo especial. El tuyo sirve.

Un termo es una botella grande con una resistencia dentro. Mientras calienta pide una potencia fija, a menudo 1,5 kW, y después guarda el agua caliente durante horas. Visto así, es la batería más barata de la casa: la cargas al mediodía y la gastas en la ducha.

| Termo | Energía de 20 a 60 °C | Tiempo a 1,5 kW |
| --- | --- | --- |
| 50 litros | 2,3 kWh | 1 h 35 min |
| 80 litros | 3,7 kWh | 2 h 30 min |
| 100 litros | 4,7 kWh | 3 h 5 min |

Si solo gastaste parte del agua, necesitará menos.

## La opción sencilla: un programador

De 12 a 16 h si tus placas miran al sur, de 11 a 15 h si miran al este y de 13 a 17 h si miran al oeste. Cuando el agua llega a su temperatura, el termostato corta solo. Y ya está. Para mucha gente, aquí acaba la guía.

La pega es que el programador no sabe si está nublado. Un día de panza de burro calentará igual, con luz de la red y parte de ella en hora punta.

## La opción para vagos con estilo: Home Assistant

La gracia de automatizar es pensar una vez y no volver a hacerlo. Esta automatización decide sola, todos los días a las 5 de la mañana, mientras tú duermes:

1. Mira cuánta energía darán hoy tus placas, según esta web.
2. Si habrá suficiente, espera y calienta de 12 a 16 h.
3. Si no, calienta de 5 a 8 h, en horas valle.

Y si la web no responde, calienta de madrugada. Una cosa es ahorrar y otra ducharse con agua fría en enero.

```yaml
# Previsión de hoy para tu instalación, en kWh
rest:
  - resource: https://vivekmahtani.github.io/placas-en-tenerife/datos/santa-cruz-de-tenerife.json
    scan_interval: 1800
    sensor:
      - name: "Previsión placas hoy"
        unique_id: prevision_placas_hoy
        unit_of_measurement: "kWh"
        value_template: >
          {% set kwp = 3 %}
          {% set inversor = 2.5 %}
          {% set montaje = '20-180' %}
          {% set ns = namespace(kwh=0) %}
          {% for dia in value_json if dia.fecha == now().date() | string %}
            {% for w in dia.w[montaje] %}
              {% set ns.kwh = ns.kwh + min(w / 1000 * kwp * 0.95, inversor) %}
            {% endfor %}
          {% endfor %}
          {{ ns.kwh | round(1) }}

# Recuerda si hoy el termo espera al sol
input_boolean:
  termo_espera_al_sol:
    name: "El termo espera al sol"

automation:
  - id: termo_segun_prevision
    alias: "Termo según la previsión solar"
    triggers:
      - trigger: time
        at: "05:00:00"
        id: decidir
      - trigger: time
        at: "08:00:00"
        id: apagar
      - trigger: time
        at: "12:00:00"
        id: sol
      - trigger: time
        at: "16:00:00"
        id: apagar
    actions:
      - choose:
          - conditions:
              - condition: trigger
                id: decidir
            sequence:
              - if:
                  - condition: template
                    value_template: "{{ states('sensor.prevision_placas_hoy') | float(0) >= 8 }}"
                then:
                  - action: input_boolean.turn_on
                    target:
                      entity_id: input_boolean.termo_espera_al_sol
                else:
                  - action: input_boolean.turn_off
                    target:
                      entity_id: input_boolean.termo_espera_al_sol
                  - action: switch.turn_on
                    target:
                      entity_id: switch.termo
          - conditions:
              - condition: trigger
                id: sol
              - condition: state
                entity_id: input_boolean.termo_espera_al_sol
                state: "on"
            sequence:
              - action: switch.turn_on
                target:
                  entity_id: switch.termo
          - conditions:
              - condition: trigger
                id: apagar
            sequence:
              - action: switch.turn_off
                target:
                  entity_id: switch.termo
```

## Qué tienes que cambiar

- **Municipio:** el final de la dirección, por ejemplo `adeje.json` o `la-laguna.json`.
- **kwp e inversor:** la potencia de tus placas y la de tu inversor, en kW.
- **montaje:** inclinación y orientación. `20-180` es 20° al sur; 90 es este, 270 oeste y 0 norte.
- **switch.termo:** el nombre de tu relé en Home Assistant.
- **El 8:** los kWh a partir de los que esperas al sol. Con 3 kWp y un termo de 80 litros es un buen comienzo. Súbelo si al mediodía acabas comprando luz.

Si ya tienes `input_boolean` o `automation` en tu configuración, añade estas líneas dentro, sin repetir el título. Después reinicia Home Assistant.

Un detalle para que nadie se asuste: el sensor solo suma las horas que quedan en la previsión, así que va bajando durante el día. No está roto.

La hemos probado en Home Assistant con un relé simulado, con un día bueno y uno malo. Vigila los primeros días que haga lo que esperas en tu casa.

## Si prefieres no depender de esta web

Home Assistant incluye [Forecast.Solar](https://www.home-assistant.io/components/forecast_solar), gratuito para un solo tejado. Usa su sensor de producción estimada de hoy en lugar del nuestro. El resto no cambia.

## Dos cosas en las que no hay bromas

**La legionela.** El Gobierno Vasco recomienda [mantener el agua del termo por encima de 60 °C y en funcionamiento continuo](https://www.euskadi.eus/contenidos/informacion/legionella_prevencion/es_llo/adjuntos/Prevencion-de-Legionella-en-viviendas.pdf). Apagarlo por horas se aparta de ese consejo. Si lo haces, no bajes el termostato de 60 °C y comprueba que llega a esa temperatura cada día. Si en casa hay personas mayores o con las defensas bajas, mejor no lo apagues.

**La electricidad.** El relé debe soportar de sobra la potencia del termo, y muchos enchufes inteligentes se quedan cortos. Que lo instale un electricista.

¿Y el resto de aparatos? Aquí tienes [a qué hora poner la lavadora y el coche](../hora-lavadora-termo-coche/).
