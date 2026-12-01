import os
import json
import urllib.request
from datetime import datetime, timezone

API_KEY = os.environ.get("FRED_API_KEY", "").strip()

def obtener_serie(series_id, limit=400):
    host = "api." + "stlouisfed." + "org"
    ruta = "/fred/series/observations"
    params = f"?series_id={series_id}&api_key={API_KEY}&file_type=json&sort_order=desc&limit={limit}"
    url = "https://" + host + ruta + params

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    validos = []
    for obs in data.get("observations", ()):
        if obs.get("value") != ".":
            validos.append({
                "date": obs.get("date"),
                "value": float(obs.get("value"))
            })
    return validos

def resumen_mensual(serie, meses=13):
    """Agrupa observaciones diarias/semanales/mensuales tomando el último dato de cada mes."""
    por_mes = {}
    for obs in serie:
        ym = obs["date"][:7]  # YYYY-MM
        if ym not in por_mes:
            por_mes[ym] = obs
    ordenados = [por_mes[k] for k in sorted(por_mes.keys())]
    return ordenados[-meses:]

def calcular_rango_y_tendencia(historial_12m, valor_actual, es_tasa=False):
    valores = [p["value"] for p in historial_12m]
    min_12m = round(min(valores), 2)
    max_12m = round(max(valores), 2)
    hace_12m = historial_12m[0]["value"]
    hace_1m = historial_12m[-2]["value"] if len(historial_12m) >= 2 else valor_actual

    if es_tasa:
        var_12m = round(valor_actual - hace_12m, 2)
        var_1m = round(valor_actual - hace_1m, 2)
        texto_var = f"1M: {var_1m:+} pts | 12M: {var_12m:+} pts"
    else:
        var_12m = round(((valor_actual - hace_12m) / abs(hace_12m)) * 100, 1) if hace_12m != 0 else 0
        var_1m = round(((valor_actual - hace_1m) / abs(hace_1m)) * 100, 1) if hace_1m != 0 else 0
        texto_var = f"1M: {var_1m:+}% | 12M: {var_12m:+}%"

    if max_12m == min_12m:
        pos_pct = 50
    else:
        pos_pct = max(0, min(100, round(((valor_actual - min_12m) / (max_12m - min_12m)) * 100, 1)))

    return {
        "min_12m": min_12m,
        "max_12m": max_12m,
        "pos_pct": pos_pct,
        "texto_var": texto_var,
        "historial": [{"fecha": p["date"][:7], "valor": round(p["value"], 2)} for p in historial_12m[-12:]]
    }

def main():
    # 1. Tasa de la Fed (diaria)
    fed_serie = obtener_serie("DFEDTARU", limit=400)
    fed_act = fed_serie[0]
    tasa_fed = fed_act["value"]
    fed_stats = calcular_rango_y_tendencia(resumen_mensual(fed_serie), tasa_fed, es_tasa=True)

    # 2. Inflación EE.UU. (IPC mensual -> calculamos interanual para cada uno de los últimos 12 meses)
    cpi_serie = obtener_serie("CPIAUCSL", limit=30)
    cpi_mensual = resumen_mensual(cpi_serie, meses=25)
    inflacion_hist = []
    for i in range(12, len(cpi_mensual)):
        act = cpi_mensual[i]["value"]
        prev_12 = cpi_mensual[i - 12]["value"]
        inf_val = round(((act - prev_12) / prev_12) * 100, 2)
        inflacion_hist.append({"date": cpi_mensual[i]["date"], "value": inf_val})
    inflacion_actual = inflacion_hist[-1]["value"]
    cpi_fecha = inflacion_hist[-1]["date"]
    inf_stats = calcular_rango_y_tendencia(inflacion_hist, inflacion_actual, es_tasa=True)

    # 3. Tasa Real EE.UU. (Calculada mes a mes: Tasa Fed mensual - Inflación mensual)
    fed_m = {p["date"][:7]: p["value"] for p in resumen_mensual(fed_serie, meses=15)}
    real_hist = []
    for p in inflacion_hist[-12:]:
        ym = p["date"][:7]
        f_val = fed_m.get(ym, tasa_fed)
        real_hist.append({"date": p["date"], "value": round(f_val - p["value"], 2)})
    tasa_real = round(tasa_fed - inflacion_actual, 2)
    real_hist[-1]["value"] = tasa_real
    estado_real = "Frena economía (+)" if tasa_real > 0.5 else ("Estimula economía (-)" if tasa_real < -0.5 else "Zona neutra (~0%)")
    real_stats = calcular_rango_y_tendencia(real_hist, tasa_real, es_tasa=True)

    # 4. Bono Tesoro EE.UU. a 10 años (diario)
    bono_serie = obtener_serie("DGS10", limit=400)
    bono_act = bono_serie[0]
    yield_10y = round(bono_act["value"], 2)
    bono_stats = calcular_rango_y_tendencia(resumen_mensual(bono_serie), yield_10y, es_tasa=True)

    # 5. Desempleo EE.UU. (mensual)
    desemp_serie = obtener_serie("UNRATE", limit=20)
    desemp_act = desemp_serie[0]
    desempleo = round(desemp_act["value"], 1)
    desemp_stats = calcular_rango_y_tendencia(resumen_mensual(desemp_serie), desempleo, es_tasa=True)

    # 6. S&P 500 (diario)
    sp_serie = obtener_serie("SP500", limit=400)
    sp500 = round(sp_serie[0]["value"], 2)
    sp500_prev = round(sp_serie[1]["value"], 2)
    sp500_var_d = round(((sp500 - sp500_prev) / sp500_prev) * 100, 2)
    sp_stats = calcular_rango_y_tendencia(resumen_mensual(sp_serie), sp500, es_tasa=False)

    # 7. Petróleo WTI (diario)
    wti_serie = obtener_serie("DCOILWTICO", limit=400)
    wti_act = wti_serie[0]
    petroleo = round(wti_act["value"], 2)
    wti_stats = calcular_rango_y_tendencia(resumen_mensual(wti_serie), petroleo, es_tasa=False)

    # 8. Inventarios Comerciales de Crudo EE.UU. (semanal, en miles de barriles -> pasamos a millones)
    inv_serie = obtener_serie("WCESTUS1", limit=70)
    inv_act_m = round(inv_serie[0]["value"] / 1000, 1)
    inv_prev_m = round(inv_serie[1]["value"] / 1000, 1)
    inv_var_sem = round(inv_act_m - inv_prev_m, 1)
    inv_mensual = [{"date": p["date"], "value": round(p["value"] / 1000, 1)} for p in resumen_mensual(inv_serie)]
    inv_stats = calcular_rango_y_tendencia(inv_mensual, inv_act_m, es_tasa=False)

    # 9. Soja global (mensual)
    soja_serie = obtener_serie("PSOYBUSDM", limit=20)
    soja_act = soja_serie[0]
    soja = round(soja_act["value"], 2)
    soja_stats = calcular_rango_y_tendencia(resumen_mensual(soja_serie), soja, es_tasa=False)

    resultado = {
        "actualizado": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "indicadores": [
            {
                "nombre": "Tasa Fed (EE.UU.)",
                "valor": f"{tasa_fed}%",
                "detalle": f"Dato al {fed_act['date']}",
                "bajada": fed_stats["texto_var"],
                "min_label": f"{fed_stats['min_12m']}%",
                "max_label": f"{fed_stats['max_12m']}%",
                "pos_pct": fed_stats["pos_pct"],
                "historial": fed_stats["historial"],
                "que_mide": "Es la tasa de interés de referencia fijada por la Reserva Federal. Marca el piso del costo del crédito en dólares en todo el mundo.",
                "si_sube": "Encarece préstamos, fortalece al dólar y enfría el consumo para frenar la inflación. Suele presionar a la baja a las bolsas y monedas emergentes.",
                "si_baja": "Abarata el crédito, incentiva el gasto y la inversión. Impulsa las acciones y mejora el flujo de capitales hacia países emergentes."
            },
            {
                "nombre": "Inflación EE.UU. (IPC)",
                "valor": f"{inflacion_actual}%",
                "detalle": f"Interanual ({cpi_fecha})",
                "bajada": inf_stats["texto_var"],
                "min_label": f"{inf_stats['min_12m']}%",
                "max_label": f"{inf_stats['max_12m']}%",
                "pos_pct": inf_stats["pos_pct"],
                "historial": inf_stats["historial"],
                "que_mide": "Mide cuánto subieron los precios al consumidor en EE.UU. en los últimos 12 meses. La meta ideal de la Fed es 2.0%.",
                "si_sube": "Obliga a la Fed a subir tasas o mantenerlas altas por más tiempo. Reduce el poder de compra del dólar.",
                "si_baja": "Acercándose al 2%, le da margen a la Fed para recortar tasas de interés y estimular la actividad."
            },
            {
                "nombre": "Tasa Real EE.UU.",
                "valor": f"{tasa_real:+}%",
                "detalle": estado_real,
                "bajada": real_stats["texto_var"],
                "min_label": f"{real_stats['min_12m']:+}%",
                "max_label": f"{real_stats['max_12m']:+}%",
                "pos_pct": real_stats["pos_pct"],
                "historial": real_stats["historial"],
                "que_mide": "Es la Tasa Fed menos la Inflación. Mide el rendimiento verdadero del dinero e indica si la política monetaria frena o acelera la economía.",
                "si_sube": "En terreno positivo (+), ahorrar en dólares gana poder de compra real. Frena el consumo y atrae capitales hacia EE.UU.",
                "si_baja": "En terreno negativo (-), guardar efectivo pierde valor. Incentiva gastar, endeudarse o invertir antes que tener dólares quietos."
            },
            {
                "nombre": "Bono Tesoro 10 Años",
                "valor": f"{yield_10y}%",
                "detalle": f"Rendimiento ({bono_act['date']})",
                "bajada": bono_stats["texto_var"],
                "min_label": f"{bono_stats['min_12m']}%",
                "max_label": f"{bono_stats['max_12m']}%",
                "pos_pct": bono_stats["pos_pct"],
                "historial": bono_stats["historial"],
                "que_mide": "Interés que paga prestarle dinero a EE.UU. a 10 años. Se mueve libremente en el mercado y define el costo de hipotecas y deuda corporativa.",
                "si_sube": "Encarece el financiamiento a largo plazo en todo el mundo. Compite contra las acciones y sube el costo de deuda emergente.",
                "si_baja": "Abarata los créditos largos y mejora el apetito por riesgo. Si cae por debajo de la Tasa Fed, suele anticipar enfriamiento económico."
            },
            {
                "nombre": "Desempleo EE.UU.",
                "valor": f"{desempleo}%",
                "detalle": f"Mensual ({desemp_act['date']})",
                "bajada": desemp_stats["texto_var"],
                "min_label": f"{desemp_stats['min_12m']}%",
                "max_label": f"{desemp_stats['max_12m']}%",
                "pos_pct": desemp_stats["pos_pct"],
                "historial": desemp_stats["historial"],
                "que_mide": "Porcentaje de la fuerza laboral sin trabajo. Es el termómetro directo del consumo y la actividad económica.",
                "si_sube": "Señal de que la economía se enfría y cae el consumo. Aumenta la probabilidad de que la Fed baje las tasas de interés.",
                "si_baja": "Indica empleo pleno y consumo fuerte, pero mantiene vivo el riesgo de inflación salarial y frena los recortes de tasas."
            },
            {
                "nombre": "S&P 500",
                "valor": f"{sp500:,.0f}",
                "detalle": f"Var. diaria: {sp500_var_d:+}%",
                "bajada": sp_stats["texto_var"],
                "min_label": f"{sp_stats['min_12m']:,.0f}",
                "max_label": f"{sp_stats['max_12m']:,.0f}",
                "pos_pct": sp_stats["pos_pct"],
                "historial": sp_stats["historial"],
                "que_mide": "Índice que agrupa a las 500 empresas más grandes de EE.UU. Refleja las expectativas de ganancias futuras del sector privado.",
                "si_sube": "Optimismo sobre crecimiento económico, ganancias empresariales o expectativa de dinero más barato.",
                "si_baja": "Temor a recesión, caída de consumo o rechazo del mercado ante tasas de interés demasiado altas."
            },
            {
                "nombre": "Petróleo WTI",
                "valor": f"US$ {petroleo}",
                "detalle": f"Barril ({wti_act['date']})",
                "bajada": wti_stats["texto_var"],
                "min_label": f"US$ {wti_stats['min_12m']}",
                "max_label": f"US$ {wti_stats['max_12m']}",
                "pos_pct": wti_stats["pos_pct"],
                "historial": wti_stats["historial"],
                "que_mide": "Precio del barril de crudo de referencia en EE.UU. Es el insumo base del transporte, la industria y los fertilizantes.",
                "si_sube": "Alerta inflacionaria: encarece fletes y producción en todo el planeta, complicando a los bancos centrales para bajar tasas.",
                "si_baja": "Alivia los costos de energía y logística, ayudando a que baje la inflación global y mejorando el margen de las empresas."
            },
            {
                "nombre": "Reservas Crudo EE.UU.",
                "valor": f"{inv_act_m}M bbl",
                "detalle": f"Semanal: {inv_var_sem:+}M ({inv_serie[0]['date']})",
                "bajada": inv_stats["texto_var"],
                "min_label": f"{inv_stats['min_12m']}M",
                "max_label": f"{inv_stats['max_12m']}M",
                "pos_pct": inv_stats["pos_pct"],
                "historial": inv_stats["historial"],
                "que_mide": "Inventarios comerciales de petróleo crudo almacenados en EE.UU. (dato oficial semanal EIA). Mide el equilibrio físico entre oferta y demanda.",
                "si_sube": "Se produce o importa más de lo que se consume: se acumulan stocks y ejerce presión BAJISTA sobre el precio del petróleo.",
                "si_baja": "El consumo supera a la oferta disponible: caen las reservas y ejerce presión ALCISTA sobre el precio del barril."
            },
            {
                "nombre": "Soja Global",
                "valor": f"US$ {soja}",
                "detalle": f"Tonelada ({soja_act['date']})",
                "bajada": soja_stats["texto_var"],
                "min_label": f"US$ {soja_stats['min_12m']}",
                "max_label": f"US$ {soja_stats['max_12m']}",
                "pos_pct": soja_stats["pos_pct"],
                "historial": soja_stats["historial"],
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