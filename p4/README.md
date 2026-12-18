# Grupo 1 · Proyecto 4 — Código reproducible

**¿Es un sicariato? Clasificación de homicidios en Colombia (2020-2025) con CRISP-DM**

Bryan Steven Panesso Avila (2380701) · Andrés Felipe Castrillón Martínez (2380664) · Javier Andrés Muñoz Tavera (2380421) · Juan David Turriago Orozco (2477182)

## Contenido

```
grupo-1-p4-codigo/
├── notebook_final.ipynb      ← Pipeline + validación cruzada estratificada K=5 + GridSearchCV + errores + sesgo
├── requirements.txt
├── README.md
└── datos/datos_limpios.parquet   ← dataset limpio (salida de la fase de limpieza del P2/3)
```

Al ejecutar el notebook se crean `figuras/` (las figuras del artículo) y `resultados/` (las tablas CSV/JSON con sus cifras).
El notebook se entrega ya ejecutado, así que los resultados también se pueden ver sin correrlo.

## Cómo reproducir

Requiere Python 3.12.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
jupyter notebook notebook_final.ipynb   # y luego Kernel → Restart & Run All
```

También se puede ejecutar sin abrir Jupyter:

```bash
jupyter nbconvert --to notebook --execute --inplace notebook_final.ipynb
```

La ejecución completa tarda unos 10-15 minutos en un portátil (la parte más larga es `GridSearchCV`: 46 combinaciones × 5 folds).
El notebook debe ejecutarse **desde esta carpeta**, porque lee `datos/datos_limpios.parquet` con una ruta relativa.

## Datos

- **Fuente:** registro de homicidios de la Policía Nacional de Colombia publicado en datos.gov.co (2020-2025), 80.181 registros.
- `datos_limpios.parquet` es la salida de `fase_b_limpieza.ipynb` del P2/3 (reparación de texto, normalización de categorías,
  variables de calendario e historial del municipio calculado solo con el periodo de entrenamiento). En este notebook las
  imputaciones de esa fase se deshacen y se vuelven a hacer **dentro del `Pipeline`**.
- Repositorio completo del curso (P1, P2/3 y P4): https://github.com/BryanPanesso/Proyect__1_CienciaDeDatos

## Decisiones metodológicas

- **Test temporal:** el 20 % más reciente (18-nov-2024 a 31-dic-2025) se reserva y solo se usa para la evaluación final.
- **Validación cruzada:** `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)` sobre el train, estratificada por la
  clase y agrupada por municipio-día (las víctimas de un mismo hecho no quedan repartidas entre entrenamiento y validación).
- **Pipeline:** imputación, `log1p`, `RobustScaler`, `StandardScaler` y `OneHotEncoder` dentro de un `ColumnTransformer`, ajustados
  solo con los datos de entrenamiento de cada fold.
- **Modelos y búsqueda:** regresión logística, Random Forest y Gradient Boosting (`HistGradientBoostingClassifier`), cada uno con
  `GridSearchCV` (métrica de selección: ROC-AUC).
- `random_state=42` en todos los modelos, splits, búsquedas y remuestreos.
