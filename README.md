# 🌍 Pulso Económico Mundial

Widget web minimalista que muestra diariamente los principales indicadores macroeconómicos globales utilizando datos oficiales de la Reserva Federal de St. Louis (**FRED**), con contexto histórico de 12 meses y explicaciones interactivas sobre sus consecuencias económicas.

🔗 **Ver tablero en vivo:** https://github.io

---

## 📊 Indicadores monitoreados

El tablero cubre el **triángulo macroeconómico básico** (Tasas, Inflación y Consumo/Empleo), los mercados financieros y las materias primas clave para la región:

| Indicador | Serie FRED | Frecuencia | Qué representa |
| :--- | :--- | :--- | :--- |
| **Tasa Fed (EE.UU.)** | `DFEDTARU` | Diaria | Techo de la tasa de interés objetivo de la Reserva Federal ("precio del dinero"). |
| **Inflación EE.UU. (IPC)** | `CPIAUCSL` | Mensual | Variación porcentual interanual del Índice de Precios al Consumidor (meta Fed: 2,0%). |
| **Tasa Real EE.UU.** | *Calculada* | Mensual/Diaria | `Tasa Fed - Inflación`. Mide el rendimiento verdadero del dinero (si frena o estimula). |
| **Bono Tesoro 10 Años** | `DGS10` | Diaria | Rendimiento de mercado de la deuda de EE. UU. a largo plazo (ancla de hipotecas y crédito). |
| **Desempleo EE.UU.** | `UNRATE` | Mensual | Porcentaje de población activa sin empleo (termómetro directo del consumo). |
| **Índice Dólar Global** | `DTWEXBGS` | Diaria | Fortaleza del dólar frente a una canasta de monedas globales (índice amplio de la Fed). |
| **S&P 500** | `SP500` | Diaria | Índice de las 500 empresas más grandes de EE. UU. (expectativas del sector privado). |
| **Petróleo WTI** | `DCOILWTICO` | Diaria | Precio del barril de crudo de referencia en EE. UU. (costo energético y logístico global). |
| **Soja Global** | `PSOYBUSDM` | Mensual | Precio internacional de referencia en USD por tonelada métrica (dato FMI). |

### Funcionalidades del tablero
* **Rango de 52 semanas:** Cada tarjeta incluye una barra visual que ubica el valor actual entre el mínimo y el máximo de los últimos 12 meses, junto con las variaciones a 1 mes (`1M`) y 12 meses (`12M`).
* **Modal explicativo con gráfico SVG:** Al hacer clic en cualquier tarjeta se despliega su evolución de los últimos 12 meses y una guía rápida sobre qué mide y qué consecuencias tiene si sube o baja.

---

## ⚙️ Arquitectura del proyecto (Nota personal)

Este proyecto funciona **100% gratis y sin servidor propio** mediante tres piezas conectadas:

1. **`actualizar_datos.py`**: Script en Python (sin librerías externas, solo biblioteca estándar) que consulta la API de FRED (`limit=400`), filtra días feriados (valores `"."`), agrupa cierres mensuales para construir la serie de 12 meses, calcula variaciones y guarda el resultado en `datos.json`.
2. **`.github/workflows/actualizar.yml`**: Automatización con **GitHub Actions** que se ejecuta todos los días a las **12:23 UTC (09:23 AM de Argentina)**, corre el script de Python y hace un `commit` automático actualizando `datos.json`. También permite ejecución manual desde la pestaña *Actions > Run workflow*.
3. **`index.html`**: Interfaz estática publicada en **GitHub Pages** que lee `datos.json` (evitando caché con un parámetro de tiempo `?t=`), renderiza las tarjetas y dibuja los gráficos SVG en el modal.

### Estructura de archivos
```text
pulso-economico/
├── .github/
│   └── workflows/
│       └── actualizar.yml   # Cron diario y ejecución manual
├── actualizar_datos.py      # Descarga, cálculo histórico y armado de datos.json
├── datos.json               # Archivo generado automáticamente por el Action
├── index.html               # Frontend del widget y modal interactivo
└── README.md                # Esta documentación