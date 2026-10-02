"""Consultas analíticas de la bodega (sql/consultas/*.sql), compartidas por las Fases C y D.

Uso desde un notebook en entrega/:

    from src.consultas import ejecutar_consulta, mostrar_sql
    mostrar_sql("q1")
    q1 = ejecutar_consulta(engine, "q1")
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

RUTA_CONSULTAS = Path(__file__).resolve().parents[1] / "sql" / "consultas"


def ruta_consulta(codigo: str) -> Path:
    """Devuelve el archivo .sql cuyo nombre empieza por el código (por ejemplo 'q1')."""
    coincidencias = sorted(RUTA_CONSULTAS.glob(f"{codigo}_*.sql"))
    if not coincidencias:
        disponibles = ", ".join(p.stem for p in sorted(RUTA_CONSULTAS.glob("*.sql")))
        raise FileNotFoundError(f"No existe la consulta '{codigo}'. Disponibles: {disponibles}")
    return coincidencias[0]


def leer_sql(codigo: str) -> str:
    return ruta_consulta(codigo).read_text(encoding="utf-8")


def mostrar_sql(codigo: str) -> None:
    """Muestra el SQL de la consulta como bloque de código en el notebook."""
    from IPython.display import Markdown, display

    ruta = ruta_consulta(codigo)
    display(Markdown(f"`sql/consultas/{ruta.name}`\n```sql\n{leer_sql(codigo).strip()}\n```"))


def ejecutar_consulta(engine: Engine, codigo: str) -> pd.DataFrame:
    """Ejecuta la consulta contra la bodega y devuelve un DataFrame."""
    try:
        with engine.connect() as con:
            return pd.read_sql(text(leer_sql(codigo)), con)
    except SQLAlchemyError as error:
        detalle = getattr(error, "orig", error)
        raise RuntimeError(
            f"Falló la consulta {codigo}. ¿Ya se ejecutó fase_b_etl.ipynb para crear la bodega? Detalle: {detalle}"
        ) from None
