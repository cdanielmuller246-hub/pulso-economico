import os
import json
import urllib.request
import urllib.error
from datetime import datetime, timezone

API_KEY = os.environ.get("FRED_API_KEY", "").strip()

def obtener_serie(series_id, limit=15):
    if not API_KEY:
        raise ValueError("ERROR: La variable FRED_API_KEY está vacía en los Secrets de GitHub.")

    host = "https://stlouisfed.org"
    path = "/fred/series/observations"
    params = f"?series_id={series_id}&api_key={API_KEY}&file_type=json&sort_order=desc&limit={limit}"
    url = host + path + params

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            contenido = resp.read().decode("utf-8")
            if not contenido.strip():
                raise ValueError(f"FRED devolvió una respuesta vacía para {series_id}")
            data = json.loads(contenido)
            return [obs for obs in data.get("observations") if obs.get("value") != "."]
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Error HTTP {e.code} de FRED: {detalle}")

def main():
    # 1. Tasa de la Fed
    fed = obtener_serie("DFEDTARU", limit=2).pop(0)
    tasa_fed = float(fed.get("value"))

    # 2. Inflación EE.UU. (IPC mensual vs hace 12 meses)
    cpi_lista = obtener_serie("CPIAUCSL", limit=14)
    cpi_actual_obs = cpi_lista.pop(0)
    cpi_actual = float(cpi_actual_obs.get("value"))
    cpi_hace_un_ano = float(cpi_lista.pop(11).get("value"))
    inflacion_anual = round(((cpi_actual - cpi_hace_un_ano) / cpi_hace_un_ano) * 100, 2)

    # 3. Petróleo WTI
    wti = obtener_serie("DCOILWTICO", limit=2).pop(0)
    petroleo = round(float(wti.get("value")), 2)

    # 4. S&P 500
    sp_lista = obtener_serie("SP500", limit=2)
    sp500 = round(float(sp_lista.pop(0).get("value")), 2)
    sp500_prev = round(float(sp_lista.pop(0).get("value")), 2)
    sp500_var = round(((sp500 - sp500_prev) / sp500_prev) * 100, 2)

    # 5. Soja global
    soja_data = obtener_serie("PSOYBUSDM", limit=2).pop(0)
    soja = round(float(soja_data.get("value")), 2)

    resultado = {
        "actualizado": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "indicadores": [
            {"nombre": "Tasa Fed (EE.UU.)", "valor": f"{tasa_fed}%", "detalle": f"Dato al {fed.get('date')}"},
            {"nombre": "Inflación EE.UU. (IPC)", "valor": f"{inflacion_anual}%", "detalle": f"Interanual ({cpi_actual_obs.get('date')})"},
            {"nombre": "S&P 500", "valor": f"{sp500:,.0f}", "detalle": f"Var. diaria: {sp500_var:+}%"},
            {"nombre": "Petróleo WTI", "valor": f"US$ {petroleo}", "detalle": f"Barril ({wti.get('date')})"},
            {"nombre": "Soja Global", "valor": f"US$ {soja}", "detalle": f"Tonelada ({soja_data.get('date')})"}
        ]
    }

    with open("datos.json", "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()

