import os
import json
import urllib.request
from datetime import datetime, timezone

API_KEY = os.environ.get("FRED_API_KEY")

def obtener_serie(series_id, limit=15):
    url = f"https://stlouisfed.org{series_id}&api_key={API_KEY}&file_type=json&sort_order=desc&limit={limit}"
    req = urllib.request.urlopen(url)
    data = json.loads(req.read().decode("utf-8"))
    return [obs for obs in data["observations"] if obs["value"] != "."]

def main():
    # 1. Tasa de la Fed
    fed = obtener_serie("DFEDTARU", limit=2)
    tasa_fed = float(fed[0]["value"])

    # 2. Inflación EE.UU. (IPC mensual vs hace 12 meses)
    cpi = obtener_serie("CPIAUCSL", limit=14)
    cpi_actual = float(cpi[0]["value"])
    cpi_hace_un_ano = float(cpi[12]["value"])
    inflacion_anual = round(((cpi_actual - cpi_hace_un_ano) / cpi_hace_un_ano) * 100, 2)

    # 3. Petróleo WTI
    wti = obtener_serie("DCOILWTICO", limit=2)
    petroleo = round(float(wti[0]["value"]), 2)

    # 4. S&P 500
    sp = obtener_serie("SP500", limit=2)
    sp500 = round(float(sp[0]["value"]), 2)
    sp500_prev = round(float(sp[1]["value"]), 2)
    sp500_var = round(((sp500 - sp500_prev) / sp500_prev) * 100, 2)

    # 5. Soja global
    soja_data = obtener_serie("PSOYBUSDM", limit=2)
    soja = round(float(soja_data[0]["value"]), 2)

    resultado = {
        "actualizado": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "indicadores": [
            {"nombre": "Tasa Fed (EE.UU.)", "valor": f"{tasa_fed}%", "detalle": f"Dato al {fed[0]['date']}"},
            {"nombre": "Inflación EE.UU. (IPC)", "valor": f"{inflacion_anual}%", "detalle": f"Interanual ({cpi[0]['date']})"},
            {"nombre": "S&P 500", "valor": f"{sp500:,.0f}", "detalle": f"Var. diaria: {sp500_var:+}%"},
            {"nombre": "Petróleo WTI", "valor": f"US$ {petroleo}", "detalle": f"Barril ({wti[0]['date']})"},
            {"nombre": "Soja Global", "valor": f"US$ {soja}", "detalle": f"Tonelada ({soja_data[0]['date']})"}
        ]
    }

    with open("datos.json", "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
