# Avances del proyecto (historial)

Archivos entregados en los avances semanales, conservados tal como se presentaron.

| Avance | Archivo | Contenido |
|---|---|---|
| 1 | `exploracion_inicial.ipynb` | Primera lectura del dataset y diagnóstico de las fechas invertidas |
| 2 | `fase_a_diseño_borrador.pdf`, `modelo_dimensional.dbml`, `generar_diagrama.py` | Borrador del modelo dimensional |
| 3 | `fase_b_etl.ipynb` | ETL borrador con carga a SQLite |
| 4 | `fase_a_eda.ipynb` | Análisis exploratorio |
| 5 | `05_avance_proyecto.md` | Enunciado: baseline supervisado (P2/3 Fase C) |
| 6 | `06_avance_proyecto.md` | Enunciado: modelo no supervisado / clustering (P2/3 Fase C) |
| — | `figuras/` | Gráficas generadas por los notebooks anteriores |

Los avances 1-4 usan el dataset parcial del P1. A partir del avance 5 se usa el **dataset corregido** `data/raw/AsesinatosEnColombia2020-2025.xlsx`. El notebook entregable es `entrega/fase_c_modelos.ipynb` (avance 5 = baseline; avance 6 = + clustering).

Para volver a ejecutar los avances 1-4, el orden es `exploracion_inicial` → `fase_b_etl` (crea `data/processed/homicidios_dw.sqlite`, ignorado por git) → `fase_a_eda`.
