# Proyecto 1 – Bodega de datos, ETL y análisis descriptivo: Homicidios en Colombia 2020-2025

**Grupo 1:** Bryan Steven Panesso Avila (2380701) · Andrés Felipe Castrillón Martínez (2380664) · Javier Andrés Muñoz Tavera (2380421) · Juan David Turriago Orozco (2477182)

**Pregunta de negocio:** ¿Dónde, cuándo, cómo y contra quién se concentran los homicidios en Colombia entre 2020 y 2025, y qué municipios y departamentos deberían priorizarse para la asignación de recursos de prevención y seguridad?

**Dataset (P1):** registro de homicidios de la Policía Nacional (datos.gov.co): `data/raw/DataSetHomicidios2020-2025.xlsx` / `homicidios_2020_2025.csv` (31.708 registros; solo días 1-12).

**Dataset corregido (P2/3 en adelante):** `data/raw/AsesinatosEnColombia2020-2025.xlsx` / `asesinatos_2020_2025.csv` (80.181 registros, 80.321 víctimas, días 1-31). Las fechas ya vienen bien orientadas (no hay que invertir día/mes).

## Cómo correr el proyecto

1. Clonar e instalar dependencias (Python 3.10 o superior):

   ```bash
   git clone https://github.com/BryanPanesso/Proyect__1_CienciaDeDatos.git
   cd Proyect__1_CienciaDeDatos
   pip install -r requirements.txt
   ```

2. Configurar PostgreSQL:
   - Crear una base de datos PostgreSQL, por ejemplo gratis en [Neon](https://neon.tech) o en una instalación local.
   - Copiar `.env.example` como `.env` y poner la connection string en `DATABASE_URL`. El `.env` nunca se sube al repo.
   - Probar la conexión:

     ```bash
     python -c "from src.conexion import obtener_engine; obtener_engine()"
     ```

3. Ejecutar los notebooks de `entrega/` en orden, cada uno con **Restart & Run All**:

   | Orden | Notebook | Qué hace |
   |---|---|---|
   | 1 | `fase_b_etl.ipynb` | Lee el CSV crudo, transforma y carga la bodega en el esquema `dw` de PostgreSQL |
   | 2 | `fase_c_sql.ipynb` | Ejecuta las 6 consultas analíticas contra la bodega |
   | 3 | `fase_d_visualizaciones.ipynb` | Genera las 8 visualizaciones a partir de las consultas |

4. Opcional: regenerar los documentos y el paquete de entrega:

   ```bash
   python scripts/generar_fase_a.py      # diagrama_bodega.png y fase_a_diseño.pdf
   python scripts/generar_informe.py     # informe.pdf (usa las figuras de la Fase D)
   python scripts/empaquetar_entrega.py  # grupo-1-p1.zip
   ```

## Estructura

```
├── .env.example          # Plantilla de DATABASE_URL (sin credenciales)
├── requirements.txt
├── data/raw/             # Dataset crudo (xlsx + csv)
├── src/
│   ├── conexion.py       # Engine de SQLAlchemy desde .env, con mensajes de error claros
│   ├── consultas.py      # Lee y ejecuta las consultas de sql/consultas (Fases C y D)
│   └── preprocesamiento_p2.py  # Limpieza y features del dataset corregido (P2/3)
├── sql/
│   ├── ddl_bodega.sql    # DDL del esquema dw (PK, FK, UNIQUE, CHECK, índices)
│   ├── modelo_bodega.dbml  # Fuente editable del diagrama (dbdiagram.io)
│   └── consultas/        # q1..q6: las 6 consultas analíticas
├── scripts/
│   ├── generar_fase_a.py # Genera diagrama_bodega.png y fase_a_diseño.pdf
│   ├── generar_informe.py  # Genera informe.pdf
│   └── empaquetar_entrega.py  # Arma grupo-1-p1.zip
├── entrega/              # Entregables del Proyecto 1
│   ├── fase_a_diseño.pdf
│   ├── diagrama_bodega.png
│   ├── fase_b_etl.ipynb
│   ├── fase_c_sql.ipynb
│   ├── fase_d_visualizaciones.ipynb
│   ├── figuras/          # PNG de las 8 visualizaciones (las usa el informe)
│   ├── informe.pdf
│   ├── fase_c_modelos.ipynb   # P2/3: baseline supervisado + clustering (avances 5-6)
│   └── figuras_modelos/       # Figuras del notebook de modelos
└── avances/              # Historial de los avances semanales (no hace parte de la entrega)
```

## Estado de la entrega

| Fase | Entregable | Responsable | Estado |
|---|---|---|---|
| 0 | Infraestructura (estructura, conexión, dependencias) | Bryan | ✅ |
| A | `fase_a_diseño.pdf` + `diagrama_bodega.png` | Andrés | ✅ |
| B | `fase_b_etl.ipynb` | Javier | ✅ |
| C | `fase_c_sql.ipynb` | Juan David | ✅ |
| D | `fase_d_visualizaciones.ipynb` | Bryan | ✅ |
| E | `informe.pdf` + presentación | Andrés | ✅ |
