import csv
import io
import json
import urllib.request
from datetime import datetime, timezone

def obtener_serie_csv(series_id):
    dominio = "fred." + "stlouisfed." + "org"
    ruta = "/graph/" + "fredgraph.csv?id=" + series_id
    url = "https://" + dominio + ruta
    
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        texto = resp.read().decode("utf-8")
        
    lector = csv.reader(io.StringIO(texto))
    next(lector, None)
    
    filas = []
    for f in lector:
        if len(f) >= 2:
            fecha = f.pop(0)
            valor = f.pop(0)
            if valor != "." and valor != "":
                filas.append({"date": fecha, "value": valor})
                
    filas.reverse()
    return filas

def main():
    # 1. Tasa de la Fed
    fed = obtener_serie_csv("DFEDTARU").pop(0)
    tasa_fed = float(fed.get("value"))

    # 2. Inflación EE.UU. (IPC mensual vs hace 12 meses)
    cpi_lista = obtener_serie_csv("CPIAUCSL")
    cpi_actual_obs = cpi_lista.pop(0)
    cpi_actual = float(cpi_actual_obs.get("value"))
    cpi_hace_un_ano = float(cpi_lista.pop(11).get("value"))
    inflacion_anual = round(((cpi_actual - cpi_hace_un_ano) / cpi_hace_un_ano) * 100, 2)

    # 3. Petróleo WTI
    wti = obtener_serie_csv("DCOILWTICO").pop(0)
    petroleo = round(float(wti.get("value")), 2)

    # 4. S&P 500
    sp_lista = obtener_serie_csv("SP500")
    sp500 = round(float(sp_lista.pop(0).get("value")), 2)
    sp500_prev = round(float(sp_lista.pop(0).get("value")), 2)
    sp500_var = round(((sp500 - sp500_prev) / sp500_prev) * 100, 2)

    # 5. Soja global
    soja_data = obtener_serie_csv("PSOYBUSDM").pop(0)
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


