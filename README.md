# ₿ BTC Analytics — Análisis y predicción de Bitcoin

> Aplicación de análisis de series temporales sobre el precio de Bitcoin que expone el
> **mismo motor de predicción por tres vías**: una interfaz visual, una API REST y un
> **servidor MCP** consumible directamente por asistentes de IA como Claude.

---

## 🎯 La idea

Un modelo de predicción sirve de poco encerrado en un notebook. Este proyecto toma un
pipeline clásico de análisis financiero —limpieza, indicadores técnicos, modelos de
forecasting— y lo publica en tres superficies distintas sobre la **misma lógica de negocio**
(`api/predict_logic.py`), sin duplicar código:

| Superficie | Para quién | Tecnología |
| --- | --- | --- |
| **Dashboard visual** | Analista humano | Streamlit multipágina |
| **API REST** | Otra aplicación | FastAPI + OpenAPI |
| **Servidor MCP** | Un LLM (Claude, etc.) | Model Context Protocol |

La parte MCP es la más interesante: permite que un asistente de IA **consulte el dataset y
lance predicciones como si fueran funciones nativas suyas**, sin que el modelo tenga que
saber nada de pandas ni de scikit-learn.

---

## 🧠 Modelos implementados

| Modelo | Uso | Librería |
| --- | --- | --- |
| **Regresión lineal** | Tendencia base y extrapolación | scikit-learn |
| **ARIMA** | Serie temporal con autorregresión y media móvil (con orden de respaldo si no converge) | statsmodels |
| **Random Forest Regressor** | Predicción no lineal por *lags*, con proyección recursiva multi-paso | scikit-learn |

**Indicadores técnicos** calculados sobre la serie: `RSI` (14 periodos) y `drawdown`
(caída acumulada desde máximos).

---

## 🔌 Herramientas MCP expuestas

```
btc_dataset_summary()        → resumen del dataset: rango de fechas, filas, estadísticos
btc_list_prediction_models() → modelos disponibles y sus parámetros
btc_predict_close_usd(...)   → predicción del cierre en USD a N días vista
```

Servidas por HTTP *streamable* (Starlette), listas para conectar a cualquier cliente MCP.

---

## 🗂️ Páginas del dashboard

| Página | Contenido |
| --- | --- |
| 📊 **Dashboard** | Evolución del precio, volumen, RSI, drawdown, estadísticos |
| 🔮 **Predicciones** | Comparativa de los tres modelos con horizonte configurable |
| 📚 **Información** | Explicación didáctica de cada modelo e indicador |
| 🔌 **API y documentación** | Endpoints en vivo y ejemplos de uso |
| 📋 **Dataset limpio** | Datos tras la fase de limpieza, descargables |
| 🧩 **MCP** | Cómo conectar el servidor a un asistente de IA |

---

## 🧱 Stack

**Datos y ML** — pandas · NumPy · scikit-learn · statsmodels
**Visualización** — Streamlit · matplotlib · seaborn
**Servicios** — FastAPI · Uvicorn · MCP SDK
**Despliegue** — Docker · Nginx (proxy multi-servicio) · Railway

---

## 🚀 Ejecutar

```bash
git clone https://github.com/SANTIAGORF24/Analisisbtc.git
cd Analisisbtc
pip install -r requirements.txt

streamlit run app.py                       # dashboard  → :8501
uvicorn api.main:app --reload              # API REST   → :8000/docs
```

### Con Docker

```bash
docker build -t btc-analytics .
docker run -p 8080:8080 btc-analytics
```

El `entrypoint.sh` levanta Streamlit y FastAPI detrás de Nginx, que enruta ambos servicios
bajo un único puerto — el patrón necesario para desplegar en Railway, que solo expone uno.

---

## 📂 Estructura

```
app.py                  # portada del dashboard
pages/                  # páginas de Streamlit (numeradas = orden del menú)
api/
├── main.py             # aplicación FastAPI
├── predict_logic.py    # ← lógica compartida por API, MCP y dashboard
└── mcp_server.py       # servidor Model Context Protocol
utils/
├── data.py             # carga y limpieza del dataset
├── indicators.py       # RSI, drawdown
├── models.py           # regresión lineal, ARIMA, Random Forest
└── style.py            # tema visual
deploy/                 # Dockerfile, Nginx, entrypoint, Railway
BTCUSDT_1d.csv          # dataset diario BTC/USDT
```

---

## ⚠️ Aviso

Proyecto **educativo y de análisis de datos**. Las predicciones son ejercicios estadísticos
sobre datos históricos y **no constituyen asesoramiento financiero**.

---

## 👤 Autor

**Santiago Ramírez Forero** — Desarrollador Full Stack
[LinkedIn](https://www.linkedin.com/in/santiago-ramírez-forero) · [GitHub](https://github.com/SANTIAGORF24)
