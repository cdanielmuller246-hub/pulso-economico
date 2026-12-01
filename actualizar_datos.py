import os
import json
import urllib.request
from datetime import datetime, timezone

API_KEY = os.environ.get("FRED_API_KEY", "").strip()

def obtener_serie(series_id, limit=15):
    host = "api." + "stlouisfed." + "org"
    ruta = "/fred/series/observations"
    params = f"?series_id={series_id}&api_key={API_KEY}&file_type=json&sort_order=desc&limit={limit}"
    url = "https://" + host + ruta + params

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    validos = []
    for obs in data.get("observations", ()):
        if obs.get("value") != ".":
            validos.append(obs)
    return validos

def main():
    # 1. Tasa de la Fed (rango superior)
    fed = obtener_serie("DFEDTARU", limit=10).pop(0)
    tasa_fed = float(fed.get("value"))

    # 2. Inflación EE.UU. (IPC mensual vs hace 12 meses)
    cpi_lista = obtener_serie("CPIAUCSL", limit=15)
    cpi_actual_obs = cpi_lista.pop(0)
    cpi_actual = float(cpi_actual_obs.get("value"))
    cpi_hace_un_ano = float(cpi_lista.pop(11).get("value"))
    inflacion_anual = round(((cpi_actual - cpi_hace_un_ano) / cpi_hace_un_ano) * 100, 2)

    # 3. Tasa Real EE.UU. (Calculada: Tasa Fed - Inflación)
    tasa_real = round(tasa_fed - inflacion_anual, 2)
    estado_real = "Frena economía (+)" if tasa_real > 0.5 else ("Estimula economía (-)" if tasa_real < -0.5 else "Zona neutra (~0%)")

    # 4. Bono Tesoro EE.UU. a 10 años
    bono10 = obtener_serie("DGS10", limit=10).pop(0)
    yield_10y = round(float(bono10.get("value")), 2)

    # 5. Desempleo EE.UU. (Termómetro de consumo/actividad)
    desempleo_obs = obtener_serie("UNRATE", limit=10).pop(0)
    desempleo = round(float(desempleo_obs.get("value")), 1)

    # 6. S&P 500
    sp_lista = obtener_serie("SP500", limit=10)
    sp500 = round(float(sp_lista.pop(0).get("value")), 2)
    sp500_prev = round(float(sp_lista.pop(0).get("value")), 2)
    sp500_var = round(((sp500 - sp500_prev) / sp500_prev) * 100, 2)

    # 7. Petróleo WTI
    wti = obtener_serie("DCOILWTICO", limit=10).pop(0)
    petroleo = round(float(wti.get("value")), 2)

    # 8. Soja global
    soja_data = obtener_serie("PSOYBUSDM", limit=10).pop(0)
    soja = round(float(soja_data.get("value")), 2)

    resultado = {
        "actualizado": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "indicadores": [
            {
                "nombre": "Tasa Fed (EE.UU.)",
                "valor": f"{tasa_fed}%",
                "detalle": f"Dato al {fed.get('date')}",
                "bajada": "Precio base del dinero",
                "que_mide": "Es la tasa de interés de referencia fijada por la Reserva Federal. Marca el piso del costo del crédito en dólares en todo el mundo.",
                "si_sube": "Encarece préstamos, fortalece al dólar y enfría el consumo para frenar la inflación. Suele presionar a la baja a las bolsas y monedas emergentes.",
                "si_baja": "Abarata el crédito, incentiva el gasto y la inversión. Impulsa las acciones y mejora el flujo de capitales hacia países emergentes."
            },
            {
                "nombre": "Inflación EE.UU. (IPC)",
                "valor": f"{inflacion_anual}%",
                "detalle": f"Interanual ({cpi_actual_obs.get('date')})",
                "bajada": "Meta ideal Fed: 2.0%",
                "que_mide": "Mide cuánto subieron los precios al consumidor en EE.UU. en los últimos 12 meses.",
                "si_sube": "Obliga a la Fed a subir tasas o mantenerlas altas por más tiempo. Reduce el poder de compra del dólar.",
                "si_baja": "Acercándose al 2%, le da margen a la Fed para recortar tasas de interés y estimular la actividad."
            },
            {
                "nombre": "Tasa Real EE.UU.",
                "valor": f"{tasa_real:+}%",
                "detalle": estado_real,
                "bajada": "Tasa Fed menos Inflación",
                "que_mide": "Es el rendimiento verdadero del dinero una vez descontada la inflación. Indica si la Fed está pisando el freno o el acelerador.",
                "si_sube": "En terreno positivo (+), ahorrar en dólares gana poder de compra real. Frena el consumo y atrae capitales hacia EE.UU.",
                "si_baja": "En terreno negativo (-), guardar efectivo pierde valor. Incentiva gastar, endeudarse o invertir antes que tener dólares quietos."
            },
            {
                "nombre": "Bono Tesoro 10 Años",
                "valor": f"{yield_10y}%",
                "detalle": f"Rendimiento ({bono10.get('date')})",
                "bajada": "Termómetro de largo plazo",
                "que_mide": "Interés que paga prestarle dinero a EE.UU. a 10 años. Se mueve libremente en el mercado y define el costo de hipotecas y deuda corporativa.",
                "si_sube": "Encarece el financiamiento a largo plazo en todo el mundo. Compite contra las acciones (sobre todo tecnológicas) y sube el costo de deuda emergente.",
                "si_baja": "Abarata los créditos largos y mejora el apetito por activos de riesgo. Si cae por debajo de la Tasa Fed, suele anticipar enfriamiento económico."
            },
            {
                "nombre": "Desempleo EE.UU.",
                "valor": f"{desempleo}%",
                "detalle": f"Dato mensual ({desempleo_obs.get('date')})",
                "bajada": "Vértice de consumo",
                "que_mide": "Porcentaje de la fuerza laboral sin trabajo. Es el termómetro directo de la capacidad de consumo de las familias.",
                "si_sube": "Señal de que la economía se enfría y cae el consumo. Aumenta la probabilidad de que la Fed baje las tasas de interés.",
                "si_baja": "Indica empleo pleno y consumo fuerte, pero mantiene vivo el riesgo de inflación salarial y frena los recortes de tasas."
            },
            {
                "nombre": "S&P 500",
                "valor": f"{sp500:,.0f}",
                "detalle": f"Var. diaria: {sp500_var:+}%",
                "bajada": "500 mayores empresas",
                "que_mide": "Índice que agrupa a las 500 empresas más grandes de EE.UU. Refleja las expectativas de ganancias futuras del sector privado.",
                "si_sube": "Optimismo sobre crecimiento económico, ganancias empresariales o expectativa de dinero más barato.",
                "si_baja": "Temor a recesión, caída de consumo o rechazo del mercado ante tasas de interés demasiado altas."
            },
            {
                "nombre": "Petróleo WTI",
                "valor": f"US$ {petroleo}",
                "detalle": f"Barril ({wti.get('date')})",
                "bajada": "Costo energético global",
                "que_mide": "Precio del barril de crudo de referencia en EE.UU. Es el insumo base del transporte, la industria y los fertilizantes.",
                "si_sube": "Alerta inflacionaria: encarece fletes y producción en todo el planeta, complicando a los bancos centrales para bajar tasas.",
                "si_baja": "Alivia los costos de energía y logística, ayudando a que baje la inflación global y mejorando el margen de las empresas."
            },
            {
                "nombre": "Soja Global",
                "valor": f"US$ {soja}",
                "detalle": f"Tonelada ({soja_data.get('date')})",
                "bajada": "Ingreso de divisas región",
                "que_mide": "Precio internacional de referencia de la soja (FMI). Principal fuente de dólares comerciales para Sudamérica y Argentina.",
                "si_sube": "Mejora el ingreso de divisas, la recaudación por exportaciones y la acumulación de reservas en países agroexportadores.",
                "si_baja": "Reduce el flujo comercial de dólares en la región y presiona las cuentas externas."
            }
        ]
    }

    with open("datos.json", "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()