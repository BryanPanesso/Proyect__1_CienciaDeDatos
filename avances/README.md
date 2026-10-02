# Avances del proyecto (historial)

Archivos entregados en los avances semanales (clases 1 a 4), conservados tal como se presentaron. **No hacen parte de la entrega del Proyecto 1**, que está en `entrega/`.

| Avance | Archivo | Contenido |
|---|---|---|
| 1 | `exploracion_inicial.ipynb` | Primera lectura del dataset y diagnóstico de las fechas invertidas |
| 2 | `fase_a_diseño_borrador.pdf`, `modelo_dimensional.dbml`, `generar_diagrama.py` | Borrador del modelo dimensional |
| 3 | `fase_b_etl.ipynb` | ETL borrador con carga a SQLite |
| 4 | `fase_a_eda.ipynb` | Análisis exploratorio |
| — | `figuras/` | Gráficas generadas por los notebooks anteriores |

Para volver a ejecutarlos, el orden es `exploracion_inicial` → `fase_b_etl` (crea `data/processed/homicidios_dw.sqlite`, ignorado por git) → `fase_a_eda`.
