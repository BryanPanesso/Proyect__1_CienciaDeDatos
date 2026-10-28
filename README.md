# Homicidios en Colombia 2020-2025 — Proyecto 1 y Proyecto 2/3

**Grupo 1:** Bryan Steven Panesso Avila (2380701) · Andrés Felipe Castrillón Martínez (2380664) · Javier Andrés Muñoz Tavera (2380421) · Juan David Turriago Orozco (2477182)

**Dataset:** registro oficial de homicidios de la Policía Nacional (datos.gov.co), aprobado por el profesor.

| Proyecto | Archivo crudo | Registros | Observación |
|---|---|---|---|
| P1 | `data/raw/DataSetHomicidios2020-2025.xlsx` / `homicidios_2020_2025.csv` | 31.708 | Solo días 1-12; día y mes invertidos |
| P2/3 | `data/raw/AsesinatosEnColombia2020-2025.xlsx` / `asesinatos_2020_2025.csv` | 80.181 | Versión corregida: días 1-31, fechas bien orientadas |

## Instalación

Python 3.12 (los resultados de la entrega se generaron con Python 3.12.3). `requirements.txt` fija las versiones
exactas; con otras versiones de scikit-learn o pandas las métricas pueden variar en el tercer decimal. Se recomienda
un entorno virtual:

```bash
git clone https://github.com/BryanPanesso/Proyect__1_CienciaDeDatos.git
cd Proyect__1_CienciaDeDatos
python -m venv .venv
.venv\Scripts\activate          # Windows (en Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

También se puede partir del zip de entrega `grupo-1-p2p3.zip`, que incluye el código (`src/`, `scripts/`) y el
dataset crudo (`data/raw/`) para ejecutar los notebooks sin clonar el repositorio.

## Proyecto 2/3 — Análisis, limpieza y modelado

**Pregunta de negocio:** con lo que se sabe al registrar un homicidio (dónde, cuándo, contra quién, con qué arma y el contexto reciente del municipio), ¿podemos anticipar si es un **sicariato**? ¿Y qué tipos de municipio existen según su perfil de violencia?

No necesita base de datos: parte del CSV crudo. Ejecutar los notebooks de `entrega/` **en este orden**, cada uno con **Restart & Run All**:

| Orden | Notebook | Qué hace | Genera |
|---|---|---|---|
| 1 | `fase_a_eda.ipynb` | Análisis exploratorio con histogramas, boxplots, Pearson/Spearman y 4 gráficos adicionales con insights | `figuras_eda/`, `resultados_p2p3/eda_resumen.json` |
| 2 | `fase_b_limpieza.ipynb` | Diagnóstico, nulos (4 estrategias), outliers, log1p, encoding y comparación de escaladores | `datos_limpios.parquet`, `figuras_limpieza/`, `resultados_p2p3/plan_escalado.json` |
| 3 | `fase_c_modelos.ipynb` | Logística, Random Forest y Gradient Boosting sobre el mismo split, y K-Means de municipios | `figuras_modelos/`, `resultados_p2p3/*.csv` |

Después, los documentos (leen las cifras de `entrega/resultados_p2p3/`):

```bash
python scripts/generar_documentos_fases_p2p3.py   # fase_a_hallazgos.pdf, fase_b_decisiones.pdf, fase_c_analisis_modelos.pdf
python scripts/generar_informe_p2p3.py            # informe_p2p3.pdf (6-8 páginas)
python scripts/generar_presentacion_p2p3.py       # presentacion.pdf (diapositivas 16:9)
python scripts/empaquetar_entrega.py --proyecto p2p3 --con-codigo   # grupo-1-p2p3.zip, con src/, scripts/ y data/raw/
```

`--con-codigo` es necesario: los notebooks importan `src/preprocesamiento_p2.py` y leen `data/raw/asesinatos_2020_2025.csv`, así que un zip sin esas carpetas no se puede ejecutar.

**Evaluación sin fuga:** el split es **temporal** (80/20 con `train_test_split(shuffle=False)` sobre los casos ordenados por fecha): train del 1-ene-2020 al 17-nov-2024 y test del 18-nov-2024 al 31-dic-2025. El historial de cada municipio y las imputaciones se calculan solo con el periodo de entrenamiento. Con un split aleatorio, el 25 % de las filas de test serían copias exactas de filas de train y el ROC-AUC saldría inflado entre 0,9 y 2,3 puntos.

**Resultado:** el modelo final (Gradient Boosting) logra en test una accuracy de 0,875, un F1 de 0,912 y un ROC-AUC de 0,895, frente a 0,673 de accuracy de la regla trivial. K-Means (K = 3) separa municipios de sicariato predominante, de violencia mixta y de conflicto armado.

## Proyecto 1 — Bodega de datos, ETL y análisis descriptivo

**Pregunta de negocio:** ¿dónde, cuándo, cómo y contra quién se concentran los homicidios en Colombia entre 2020 y 2025, y qué municipios y departamentos deberían priorizarse?

1. Configurar PostgreSQL: crear una base (por ejemplo, gratis en [Neon](https://neon.tech)), copiar `.env.example` como `.env` y poner la connection string en `DATABASE_URL`. El `.env` nunca se sube al repo. Para probar la conexión:

   ```bash
   python -c "from src.conexion import obtener_engine; obtener_engine()"
   ```

2. Ejecutar con **Restart & Run All**, en orden: `fase_b_etl.ipynb` (carga la bodega en el esquema `dw`), `fase_c_sql.ipynb` (6 consultas) y `fase_d_visualizaciones.ipynb` (8 visualizaciones).
3. Documentos y paquete: `python scripts/generar_fase_a.py`, `python scripts/generar_informe.py` y `python scripts/empaquetar_entrega.py`.

## Estructura

```
├── .env.example                 # Plantilla de DATABASE_URL (sin credenciales; solo P1)
├── requirements.txt
├── data/raw/                    # Datasets crudos (P1 y versión corregida del P2/3)
├── src/
│   ├── conexion.py              # P1: engine de SQLAlchemy desde .env, con mensajes de error claros
│   ├── consultas.py             # P1: lee y ejecuta sql/consultas
│   └── preprocesamiento_p2.py   # P2/3: reparación de mojibake, normalización, catálogos y perfil municipal
├── sql/                         # P1: DDL de la bodega, modelo dbml y las 6 consultas
├── scripts/
│   ├── generar_fase_a.py, generar_informe.py            # PDF del P1
│   ├── p2p3_pdf.py                                       # Estilos comunes de los PDF del P2/3
│   ├── generar_documentos_fases_p2p3.py                  # Documentos breves de las fases A, B y C
│   ├── generar_informe_p2p3.py, generar_presentacion_p2p3.py
│   └── empaquetar_entrega.py                             # grupo-1-p1.zip / grupo-1-p2p3.zip
├── entrega/
│   ├── (P1) fase_a_diseño.pdf, diagrama_bodega.png, fase_b_etl.ipynb, fase_c_sql.ipynb,
│   │        fase_d_visualizaciones.ipynb, informe.pdf, figuras/
│   ├── (P2/3) fase_a_eda.ipynb, fase_b_limpieza.ipynb, fase_c_modelos.ipynb, datos_limpios.parquet,
│   │          informe_p2p3.pdf, presentacion.pdf, fase_a_hallazgos.pdf, fase_b_decisiones.pdf,
│   │          fase_c_analisis_modelos.pdf
│   ├── figuras_eda/, figuras_limpieza/, figuras_modelos/   # Figuras del P2/3
│   └── resultados_p2p3/         # Métricas y resúmenes que leen los PDF
└── avances/                     # Historial de los avances semanales (no hace parte de las entregas)
```

## Estado de las entregas

| Proyecto | Fase | Entregable | Estado |
|---|---|---|---|
| P1 | A-E | Diseño, ETL, SQL, visualizaciones e informe | ✅ Entregado |
| P2/3 | A — EDA | `fase_a_eda.ipynb` + `fase_a_hallazgos.pdf` | ✅ |
| P2/3 | B — Limpieza | `fase_b_limpieza.ipynb` + `fase_b_decisiones.pdf` + `datos_limpios.parquet` | ✅ |
| P2/3 | C — Modelos | `fase_c_modelos.ipynb` + `fase_c_analisis_modelos.pdf` | ✅ |
| P2/3 | D — Conclusiones | `informe_p2p3.pdf` + `presentacion.pdf` | ✅ |
