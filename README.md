# Prevención de Mora — Dashboard Streamlit

Prototipo para visualizar el **riesgo de mora futura** de socios con crédito vigente, con acciones de cobranza preventiva.

## Arquitectura

| Capa | Componente |
|------|------------|
| Ingesta | CSV local / upload en Streamlit |
| Almacenamiento | SQLite (`db/mora_demo.db`) |
| Motor ML | `MoraPredictor` + LightGBM (`modelo_mora_futura.pkl`) |
| UI | Streamlit + Plotly |

## Requisitos

- Python 3.10+
- Archivo **`modelo_mora_futura.pkl`** en la raíz del proyecto
- CSV de demo opcional en `data/demo_socios.csv` (mismo schema que entrenamiento)

## Instalación local

```bash
pip install -r requirements.txt
```

Copia tu dataset de prueba:

```bash
# Windows PowerShell
Copy-Item ..\dataset_test_temporal.csv .\data\demo_socios.csv
```

## Ejecutar dashboard

```bash
streamlit run app/streamlit_app.py
```

## ETL SQLite (opcional)

```bash
python etl/load_to_sqlite.py
python etl/load_to_sqlite.py data/demo_socios.csv
```

## Niveles de riesgo

| Nivel | Probabilidad | Acción |
|-------|----------------|--------|
| Muy alto | ≥ 0.50 | Contacto preventivo urgente |
| Alto | ≥ ~0.39 | Seguimiento de pagos |
| Medio | ≥ 0.20 | Monitoreo rutinario |
| Bajo | &lt; 0.20 | Monitoreo rutinario |

## Deploy en Streamlit Cloud

1. Sube el repo a GitHub **incluyendo** `modelo_mora_futura.pkl`.
2. [share.streamlit.io](https://share.streamlit.io) → New app.
3. **Main file:** `app/streamlit_app.py`
4. Carga datos por **Cargar / Scoring** si no incluyes CSV en el repo.

## Archivos de ejemplo

```bash
python scripts/generate_ejemplos.py
```

Genera en `data/ejemplos/`:
- `socios_ejemplo.csv` — 12 socios (3 por cada nivel de riesgo)
- `resultados_ejemplo.csv` — predicciones del modelo
- `plantilla_socio_manual.csv` — base para evaluación manual

En el dashboard: sección **Archivos ejemplo** o **Evaluación manual**.

## Estructura

```
├── app/streamlit_app.py
├── app/ui_theme.py
├── etl/load_to_sqlite.py
├── scripts/generate_ejemplos.py
├── predict.py
├── modelo_mora_futura.pkl
├── data/ejemplos/
└── requirements.txt
```

## Uso programático

```python
from predict import MoraPredictor

predictor = MoraPredictor()
resultado = predictor.score_csv("data/demo_socios.csv")
```
