"""Utilidades de limpieza y features del dataset corregido de asesinatos (P2/3).

El archivo corregido `data/raw/asesinatos_2020_2025.csv` ya trae el calendario completo (días 1-31) y las
fechas en el orden correcto: NO se intercambian día y mes. Sí trae textos con mojibake (bytes UTF-8 leídos
como cp1252: «RIÃ‘A», «NARIÃ‘O», «MAGÃœI», «FÃ\\x8dSICA»), que `normalizar_texto` repara.

Los notebooks de `entrega/` (fase_a_eda, fase_b_limpieza y fase_c_modelos) usan estas funciones.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import holidays
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RUTA_CSV = RAIZ / "data" / "raw" / "asesinatos_2020_2025.csv"
RUTA_XLSX = RAIZ / "data" / "raw" / "AsesinatosEnColombia2020-2025.xlsx"
RUTA_LIMPIOS = RAIZ / "entrega" / "datos_limpios.parquet"

COLUMNAS_FUENTE = {
    "FECHA HECHO": "fecha", "COD_DEPTO": "cod_depto", "DEPARTAMENTO": "departamento",
    "COD_MUNI": "cod_muni", "MUNICIPIO": "municipio", "ZONA": "zona", "SEXO": "sexo",
    "ARMA MEDIO": "arma_medio", "MODALIDAD PRESUNTA": "modalidad",
    "SPOA_CARACTERIZACION": "tipo_delito", "CANTIDAD": "cantidad",
}
COLUMNAS_TEXTO = ["departamento", "municipio", "zona", "sexo", "arma_medio", "modalidad", "tipo_delito"]

REGION_POR_DEPTO = {
    "ANTIOQUIA": "ANDINA", "BOYACA": "ANDINA", "CALDAS": "ANDINA", "CUNDINAMARCA": "ANDINA",
    "BOGOTA D.C.": "ANDINA", "HUILA": "ANDINA", "NORTE DE SANTANDER": "ANDINA", "QUINDIO": "ANDINA",
    "RISARALDA": "ANDINA", "SANTANDER": "ANDINA", "TOLIMA": "ANDINA",
    "ATLANTICO": "CARIBE", "BOLIVAR": "CARIBE", "CESAR": "CARIBE", "CORDOBA": "CARIBE",
    "LA GUAJIRA": "CARIBE", "MAGDALENA": "CARIBE", "SUCRE": "CARIBE",
    "CHOCO": "PACIFICA", "VALLE DEL CAUCA": "PACIFICA", "CAUCA": "PACIFICA", "NARIÑO": "PACIFICA",
    "META": "ORINOQUIA", "CASANARE": "ORINOQUIA", "ARAUCA": "ORINOQUIA", "VICHADA": "ORINOQUIA",
    "AMAZONAS": "AMAZONIA", "CAQUETA": "AMAZONIA", "GUAINIA": "AMAZONIA", "GUAVIARE": "AMAZONIA",
    "PUTUMAYO": "AMAZONIA", "VAUPES": "AMAZONIA",
    "SAN ANDRES ISLAS": "INSULAR",
}

CATEGORIA_ARMA = {
    "ARMA DE FUEGO": "FUEGO",
    "ARMA BLANCA / CORTOPUNZANTE": "BLANCA",
    "CONTUNDENTES": "CONTUNDENTE",
    "ARTEFACTO EXPLOSIVO/CARGA DINAMITA": "EXPLOSIVO",
    "DRON / EXPLOSIVO": "EXPLOSIVO",
}

CATEGORIA_MODALIDAD = {
    "SICARIATO": "SICARIATO",
    "RIÑAS": "RIÑAS",
    "RIÑA O CONFLICTO ENTRE PANDILLAS": "RIÑAS",
    "VIOLENCIA INTRAFAMILIAR": "VIOLENCIA INTRAFAMILIAR",
    "RIÑA ENTRE COMPAÑEROS PERMANENTES": "VIOLENCIA INTRAFAMILIAR",
    "RIÑA ENTRE HERMANOS": "VIOLENCIA INTRAFAMILIAR",
    "RIÑA ENTRE HIJO-PADRE": "VIOLENCIA INTRAFAMILIAR",
    "RIÑA ENTRE ESPOSOS": "VIOLENCIA INTRAFAMILIAR",
    "RIÑA HIJO-MADRE": "VIOLENCIA INTRAFAMILIAR",
    "ATRACO": "DELINCUENCIA COMUN",
    "SECUESTRO": "DELINCUENCIA COMUN",
    "ENFRENTAMIENTO ENTRE DELINCUENCIA COMUN": "DELINCUENCIA COMUN",
    "ENFRENTAMIENTO ENTRE DELINCUENCIA ORGANIZADA": "DELINCUENCIA COMUN",
    "ENFRENTAMIENTO POLICIA-DELINCUENCIA": "DELINCUENCIA COMUN",
    "ATACADOS POR GAO O GAO-R": "CONFLICTO ARMADO",
    "ATACADOS POR SUBVERSION": "CONFLICTO ARMADO",
    "ENFRENTAMIENTO ELN-CRIMEN ORGANIZADO": "CONFLICTO ARMADO",
    "ENFRENTAMIENTO ENTRE SUBVERSIVOS": "CONFLICTO ARMADO",
    "ENFRENTAMIENTO ENTRE CRIMEN ORGANIZADO": "CONFLICTO ARMADO",
    "ENFRENTAMIENTO FARC-CRIMEN ORGANIZADO": "CONFLICTO ARMADO",
    "TERRORISMO": "CONFLICTO ARMADO",
    "SIGNOS DE VIOLENCIA FISICA (TORTURA)": "VIOLENCIA EXTREMA",
    "DESMEMBRAMIENTO": "VIOLENCIA EXTREMA",
    "VIOLENCIA SEXUAL": "VIOLENCIA EXTREMA",
    "LINCHAMIENTO": "OTROS / POR ESTABLECER",
    "PROTESTA SOCIAL": "OTROS / POR ESTABLECER",
    "POR ESTABLECER": "OTROS / POR ESTABLECER",
}

DIAS = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES", "SABADO", "DOMINGO"]
NIVELES_VIOLENCIA = ["BAJO", "MEDIO", "ALTO", "MUY ALTO"]


def reparar_mojibake(texto):
    """Revierte texto UTF-8 que fue decodificado como cp1252 («RIÃ‘A» → «RIÑA»).

    Los bytes que cp1252 no define (0x81, 0x8D, 0x8F, 0x90, 0x9D) quedan en la fuente como caracteres de
    control U+0081..U+009D, así que se reconstruyen byte a byte antes de decodificar como UTF-8.
    """
    if not isinstance(texto, str):
        return texto
    texto = texto.replace("\ufffd", "Ñ")
    if "Ã" not in texto and "Â" not in texto:
        return texto
    crudo = bytearray()
    for caracter in texto:
        try:
            crudo += caracter.encode("cp1252")
        except UnicodeEncodeError:
            if ord(caracter) > 255:
                return texto
            crudo.append(ord(caracter))
    try:
        return crudo.decode("utf-8")
    except UnicodeDecodeError:
        return texto


def normalizar_texto(texto):
    """Repara el mojibake, pasa a mayúsculas, quita tildes y diéresis (conserva la Ñ) y colapsa espacios."""
    if not isinstance(texto, str):
        return texto
    texto = reparar_mojibake(texto).upper().replace("Ñ", "\0")
    texto = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    texto = re.sub(r"\s+", " ", texto.replace("\0", "Ñ")).strip()
    return texto or np.nan


def cargar_crudo(ruta: Path | None = None) -> pd.DataFrame:
    ruta = Path(ruta) if ruta else (RUTA_CSV if RUTA_CSV.exists() else RUTA_XLSX)
    if ruta.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(ruta)
    return pd.read_csv(ruta)


def renombrar_columnas(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(columns=lambda c: COLUMNAS_FUENTE.get(c.strip(), c.strip().lower()))


def agregar_atributos_derivados(df: pd.DataFrame) -> pd.DataFrame:
    """Región, categorías agregadas, calendario y variables objetivo sobre un DataFrame ya normalizado."""
    df = df.copy()
    df["region"] = df["departamento"].map(REGION_POR_DEPTO)
    df["categoria_arma"] = df["arma_medio"].map(CATEGORIA_ARMA)
    df["categoria_modalidad"] = df["modalidad"].map(CATEGORIA_MODALIDAD)
    festivos = holidays.Colombia(years=range(2020, 2026), language="es")
    df["anio"] = df["fecha"].dt.year
    df["mes"] = df["fecha"].dt.month
    df["dia"] = df["fecha"].dt.day
    df["dia_semana"] = df["fecha"].dt.dayofweek + 1
    df["nombre_dia"] = df["fecha"].dt.dayofweek.map(lambda d: DIAS[d])
    df["es_fin_semana"] = (df["dia_semana"] >= 6).astype(int)
    df["es_festivo"] = df["fecha"].dt.date.map(lambda d: d in festivos).astype(int)
    df["es_sicariato"] = (df["categoria_modalidad"] == "SICARIATO").astype(int)
    df["es_feminicidio"] = (df["tipo_delito"] == "FEMINICIDIO").astype(int)
    return df


def limpiar(df_crudo: pd.DataFrame) -> pd.DataFrame:
    """Limpieza mínima para explorar (Fase A): nombres, textos, fechas, municipio vacío y derivados.

    La limpieza completa y justificada (nulos, outliers, encoding, escalado) está en fase_b_limpieza.ipynb.
    """
    df = renombrar_columnas(df_crudo)
    df["fecha"] = pd.to_datetime(df["fecha"])
    for col in COLUMNAS_TEXTO:
        df[col] = df[col].map(normalizar_texto)
    nombre_por_codigo = df.dropna(subset=["municipio"]).groupby("cod_muni")["municipio"].agg(
        lambda s: s.value_counts().index[0])
    df["municipio"] = df["cod_muni"].map(nombre_por_codigo).fillna(df["municipio"])
    return agregar_atributos_derivados(df)


def perfil_municipal(df: pd.DataFrame, min_victimas: int = 30) -> pd.DataFrame:
    """Perfil de violencia por municipio (unidad de análisis del clustering)."""
    v = df["cantidad"].astype("int64")
    agregados = df.assign(
        victimas=v,
        v_rural=v * df["zona"].eq("RURAL"),
        v_sicariato=v * df["es_sicariato"],
        v_conflicto=v * df["categoria_modalidad"].eq("CONFLICTO ARMADO"),
        v_fuego=v * df["categoria_arma"].eq("FUEGO"),
        v_femenino=v * df["sexo"].eq("FEMENINO"),
        v_fin_semana=v * df["es_fin_semana"],
    ).groupby(["cod_muni", "municipio", "departamento", "region"], as_index=False).agg(
        victimas=("victimas", "sum"), v_rural=("v_rural", "sum"), v_sicariato=("v_sicariato", "sum"),
        v_conflicto=("v_conflicto", "sum"), v_fuego=("v_fuego", "sum"), v_femenino=("v_femenino", "sum"),
        v_fin_semana=("v_fin_semana", "sum"))
    for origen, destino in [("v_rural", "pct_rural"), ("v_sicariato", "pct_sicariato"),
                            ("v_conflicto", "pct_conflicto"), ("v_fuego", "pct_arma_fuego"),
                            ("v_femenino", "pct_femenino"), ("v_fin_semana", "pct_fin_semana")]:
        agregados[destino] = 100.0 * agregados.pop(origen).astype("float64") / agregados["victimas"]
    agregados["log_victimas"] = np.log1p(agregados["victimas"])
    return agregados.loc[agregados["victimas"] >= min_victimas].reset_index(drop=True)
