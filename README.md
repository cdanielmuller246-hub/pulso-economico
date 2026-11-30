# 🌍 Pulso Económico Mundial

Widget web minimalista que muestra diariamente los principales indicadores macroeconómicos globales utilizando datos oficiales de la Reserva Federal de St. Louis (**FRED**).

🔗 **Ver tablero en vivo:** https://github.io

---

## 📊 Indicadores monitoreados

| Indicador | Serie FRED | Frecuencia | Qué representa |
| :--- | :--- | :--- | :--- |
| **Tasa Fed (EE.UU.)** | `DFEDTARU` | Diaria | Techo de la tasa de interés objetivo de la Reserva Federal ("precio del dinero"). |
| **Inflación EE.UU. (IPC)** | `CPIAUCSL` | Mensual | Variación porcentual interanual del Índice de Precios al Consumidor. |
| **S&P 500** | `SP500` | Diaria | Índice de las 500 empresas más grandes de EE. UU. (termómetro del mercado). |
| **Petróleo WTI** | `DCOILWTICO` | Diaria | Precio del barril de crudo de referencia (costo global de energía/transporte). |
| **Soja Global** | `PSOYBUSDM` | Mensual | Precio internacional de referencia en USD por tonelada métrica (dato FMI). |

---

## ⚙️ Arquitectura del proyecto (Nota personal)

Este proyecto funciona **100% gratis y sin servidor propio** mediante tres piezas conectadas:

1. **`actualizar_datos.py`**: Script en Python (sin librerías externas, solo biblioteca estándar) que consulta la API de FRED, filtra días feriados (valores `"."`), calcula variaciones y guarda el resultado limpio en `datos.json`.
2. **`.github/workflows/actualizar.yml`**: Automatización con **GitHub Actions** que se ejecuta todos los días a las **12:00 UTC (09:00 AM de Argentina)**, corre el script de Python y hace un `commit` automático actualizando `datos.json`. También permite ejecución manual desde la pestaña *Actions > Run workflow*.
3. **`index.html`**: Interfaz estática publicada en **GitHub Pages** que lee `datos.json` (evitando caché con un parámetro de tiempo `?t=`) y dibuja las tarjetas.

### Estructura de archivos
```text
pulso-economico/
├── .github/
│   └── workflows/
│       └── actualizar.yml   # Cron diario y ejecución manual
├── actualizar_datos.py      # Descarga y procesamiento de datos FRED
├── datos.json               # Archivo generado automáticamente por el Action
├── index.html               # Frontend del widget
└── README.md                # Esta documentación
```

### Mantenimiento y credenciales
* **API Key:** Guardada de forma segura en GitHub bajo `Settings > Secrets and variables > Actions > Repository secrets` con el nombre `FRED_API_KEY`.
* **Flujo de edición:** Editar en VS Code → `Commit` → `Sync Changes` (empuja a la rama `main`). Si se modifica el script de Python, probarlo manualmente desde la pestaña **Actions**.

---

## 🛠️ Bitácora de problemas y soluciones (Troubleshooting)

Registro de los inconvenientes ocurridos durante la puesta en marcha inicial y cómo se resolvieron:

1. **Error `TypeError: list indices must be integers or slices, not str`**
   * **Causa:** Al copiar el código desde el chat, el formato del mensaje eliminó los corchetes de índice de lista (`[0]`, `[1]`, `[12]`).
   * **Solución:** Se reemplazó el acceso por corchetes utilizando el método `.pop(0)` y `.pop(11)` de Python para extraer los elementos de las listas de observaciones sin depender de corchetes.

2. **Error `UnicodeError: encoding with 'idna' codec failed` / `Name or service not known`**
   * **Causa:** Al copiar y pegar URLs largas desde el navegador/chat, se introducían caracteres invisibles o alteraciones en el nombre del dominio (`api.stlouisfed.org`).
   * **Solución:** Se construyó la URL concatenando el dominio en partes cortas (`"api." + "stlouisfed." + "org"`) y se aplicó `.strip()` a la `FRED_API_KEY` para eliminar espacios o saltos de línea accidentales.

3. **Bloqueo o `TimeoutError` / `JSONDecodeError` en peticiones desde GitHub Actions**
   * **Causa:** Los servidores de FRED rechazan o demoran conexiones que no traen identificación de navegador o quedan colgadas sin límite de espera.
   * **Solución:** Se agregó un encabezado `User-Agent: Mozilla/5.0` en `urllib.request.Request` y un `timeout=20` segundos para evitar que el workflow quede colgado indefinidamente.

4. **Estado `Queued` (en cola) al lanzar GitHub Actions manualmente**
   * **Causa:** Comportamiento normal de GitHub mientras asigna una máquina virtual (*runner* de Ubuntu) libre para ejecutar la tarea.
   * **Solución:** Esperar entre 30 segundos y 2 minutos o refrescar la página (`F5`) hasta que pase de amarillo a verde.
