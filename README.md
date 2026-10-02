# Proyecto Ciencia de Datos – Homicidios en Colombia 2020-2025

## Grupo 1

| Integrante | Código |
|---|---|
| Bryan Steven Panesso Avila | 2380701 |
| Andrés Felipe Castrillón Martínez | 2380664 |
| Javier Andrés Muñoz Tavera | 2380421 |
| Juan David Turriago Orozco | 2477182 |

## Pregunta de negocio

> **¿Dónde, cuándo, cómo y contra quién se concentran los homicidios en Colombia entre 2020 y 2025, y qué municipios y departamentos deberían priorizarse para la asignación de recursos de prevención y seguridad?**

*(Frase inicial; puede refinarse en los siguientes proyectos.)*

## Acuerdo del grupo

> Los integrantes del grupo se comprometen a mantener el dataset elegido durante los tres proyectos del semestre (P1, P2/3, P4). Cambios sólo por autorización del profesor.

Firmado: **BSPA** · **AFCM** · **JAMT** · **JDTO**

## Dataset

- **Archivo:** `data/raw/DataSetHomicidios2020-2025.xlsx` (y su copia `data/raw/homicidios_2020_2025.csv`).
- **Fuente:** registro de homicidios de la Policía Nacional de Colombia, publicado en datos.gov.co. Aprobado por el profesor.
- **Tamaño:** 31.708 registros × 11 columnas, sin nulos.
- **Columnas:** `FECHA HECHO`, `COD_DEPTO`, `DEPARTAMENTO`, `COD_MUNI`, `MUNICIPIO`, `ZONA`, `SEXO`, `ARMA MEDIO`, `MODALIDAD PRESUNTA`, `SPOA_CARACTERIZACION`, `CANTIDAD`.

### Hallazgos de calidad de datos (tratados en el ETL)

| Problema | Tratamiento |
|---|---|
| La "Ñ" llega corrupta (`RI�AS`, `NARI�O`) | Se reemplaza el carácter `U+FFFD` por `Ñ` |
| Columna `' MODALIDAD PRESUNTA'` con espacio inicial | Nombres normalizados a snake_case |
| Municipio 52427 con nombre vacío en algunos registros | Se imputa con el nombre de su código DIVIPOLA (MAGUI) |
| **Fecha con día y mes invertidos** (solo existen días 1-12; la distribución por día de la semana es plana) | Se intercambian día y mes; aparece el patrón esperado (el domingo es el día más violento) |
| 4.383 filas idénticas | Se conservan: son víctimas distintas. Se diferencian con `registro_hash` (hash + número de ocurrencia) |

> **Limitación:** el archivo solo contiene los días 1 a 12 de cada mes (≈40 % del calendario). Probablemente las filas con día > 12 se perdieron cuando se abrió el CSV original con formato regional `mm/dd`. Como la cobertura es igual en todos los meses y años, las comparaciones relativas son válidas, pero los totales absolutos subestiman la cifra real.

## Modelo dimensional (esquema estrella)

![Modelo dimensional](entrega/figuras/modelo_dimensional.png)

- **Hecho:** `fact_homicidio`. Grano: 1 registro del reporte oficial (fecha × municipio × zona × sexo × arma × modalidad × delito); medida `cantidad`.
- **Dimensiones:** `dim_fecha`, `dim_municipio` (con departamento y región), `dim_zona`, `dim_sexo`, `dim_arma`, `dim_modalidad`, `dim_delito`.

La justificación detallada está en [`entrega/fase_a_diseño_borrador.pdf`](entrega/fase_a_diseño_borrador.pdf) y el diagrama editable en [`entrega/modelo_dimensional.dbml`](entrega/modelo_dimensional.dbml) (se puede abrir en [dbdiagram.io](https://dbdiagram.io)).

## Estructura del repositorio

```
├── data/
│   ├── raw/                         # Datos originales (xlsx + csv)
│   └── processed/
│       └── homicidios_dw.sqlite     # Data warehouse (modelo estrella) generado por el ETL
├── entrega/
│   ├── exploracion_inicial.ipynb    # Avance 1: primera lectura del dataset
│   ├── fase_a_diseño_borrador.pdf   # Avance 2: diagrama dimensional + justificación
│   ├── modelo_dimensional.dbml      # Avance 2: fuente editable del diagrama
│   ├── fase_b_etl.ipynb             # Avance 3: ETL a SQLite + reflexión carga incremental
│   ├── fase_a_eda.ipynb             # Avance 4: análisis descriptivo (EDA)
│   └── figuras/                     # Gráficas exportadas
├── scripts/
│   └── generar_diagrama.py          # Regenera el PDF/PNG del modelo dimensional
├── requirements.txt
└── README.md
```

## Cómo ejecutar

```bash
pip install -r requirements.txt
python scripts/generar_diagrama.py          # opcional: regenerar el diagrama
jupyter notebook
```

Orden de ejecución de los notebooks (desde la carpeta `entrega/`):

1. `exploracion_inicial.ipynb`: genera `data/raw/homicidios_2020_2025.csv`.
2. `fase_b_etl.ipynb`: genera `data/processed/homicidios_dw.sqlite`.
3. `fase_a_eda.ipynb`: lee el data warehouse y genera las figuras.

## Avance de entregables

| Avance | Entregable | Estado |
|---|---|---|
| 1 | Grupo conformado, dataset elegido y aprobado, `exploracion_inicial.ipynb` (filas, columnas, tipos), pregunta de negocio, acuerdo firmado | ✅ |
| 2 | Diagrama dimensional: 1 hecho con granularidad explícita + 7 dimensiones justificadas (`fase_a_diseño_borrador.pdf`) | ✅ (pendiente: comentarios del profesor) |
| 3 | ETL: CSV en el repo, tipos convertidos, dimensiones con surrogate keys, hecho con FKs, `len(hecho) == len(fuente)`, carga a SQLite, reflexión sobre carga incremental (`fase_b_etl.ipynb`) | ✅ |
| 4 | EDA: clasificación de variables, estadísticos descriptivos, histograma + KDE, boxplot, heatmap, outliers IQR, conclusiones y reflexión (`fase_a_eda.ipynb`) | ✅ |

## Comentarios del profesor

| Fecha | Comentario | Cambio aplicado |
|---|---|---|
| | | |

## Principales hallazgos (EDA)

- **¿Cuándo?** En promedio hay ≈37 víctimas por día (en los días con cobertura). El domingo es ≈1,7 veces más violento que un día entre semana, y el 1 de enero es siempre el día más atípico. En 2020 hubo una caída marcada por la cuarentena (abril de 2020 ≈19 víctimas por día).
- **¿Dónde?** 38 de 936 municipios (4 %) concentran el 50 % de las víctimas. Valle del Cauca, Antioquia y Bogotá encabezan la lista.
- **¿Cómo?** El arma de fuego (77 %) y el sicariato (63 %) dominan. La violencia ligada al conflicto armado es principalmente rural.
- **¿Contra quién?** El 92 % de las víctimas son hombres. En las mujeres la violencia intrafamiliar pesa 21 % (frente a 1 % en hombres).
