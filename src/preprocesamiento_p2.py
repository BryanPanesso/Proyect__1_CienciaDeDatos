"""Limpieza y features del dataset corregido de asesinatos (P2/3).

El archivo corregido `data/raw/asesinatos_2020_2025.csv` ya trae el calendario
completo (días 1-31) y las fechas en el orden correcto: NO se intercambian
día y mes. Sí se reparan restos de mojibake (RIÃ‘A → RIÑA) y se imputa el
municipio vacío por código DIVIPOLA.
"""
from __future__ import annotations

from pathlib import Path

import holidays
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RUTA_CSV = RAIZ / "data" / "raw" / "asesinatos_2020_2025.csv"
RUTA_XLSX = RAIZ / "data" / "raw" / "AsesinatosEnColombia2020-2025.xlsx"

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


def reparar_mojibake(texto: str) -> str:
    """Corrige RIÃ‘A / COMPAÃ‘EROS (UTF-8 leído como Latin-1) y el U+FFFD."""
    if not isinstance(texto, str):
        return texto
    s = texto.replace("\ufffd", "Ñ")
    if "Ã" in s or "Â" in s:
        try:
            s = s.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return s


def cargar_crudo(ruta: Path | None = None) -> pd.DataFrame:
    ruta = Path(ruta) if ruta else (RUTA_CSV if RUTA_CSV.exists() else RUTA_XLSX)
    if ruta.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(ruta)
    return pd.read_csv(ruta, parse_dates=["FECHA HECHO"])


def limpiar(df_crudo: pd.DataFrame) -> pd.DataFrame:
    """Normaliza columnas, repara textos y construye atributos temporales.

    Importante: con el dataset corregido la fecha YA está bien; no se invierte.
    """
    df = df_crudo.copy()
    df.columns = (
        df.columns.str.strip().str.lower()
        .str.replace(" ", "_", regex=False)
        .str.normalize("NFKC")
    )
    rename = {
        "fecha_hecho": "fecha",
        "cod_depto": "cod_depto",
        "departamento": "departamento",
        "cod_muni": "cod_muni",
        "municipio": "municipio",
        "zona": "zona",
        "sexo": "sexo",
        "arma_medio": "arma_medio",
        "modalidad_presunta": "modalidad",
        "spoa_caracterizacion": "tipo_delito",
        "cantidad": "cantidad",
    }
    df = df.rename(columns=rename)
    df["fecha"] = pd.to_datetime(df["fecha"])

    for col in ["departamento", "municipio", "zona", "sexo", "arma_medio", "modalidad", "tipo_delito"]:
        df[col] = df[col].astype(str).map(reparar_mojibake).str.strip().str.upper()
        df[col] = df[col].replace({"NAN": np.nan, "NONE": np.nan, "": np.nan})

    # Municipio vacío → imputar por el nombre más frecuente del mismo código
    vacios = df["municipio"].isna()
    if vacios.any():
        mapa = (
            df.loc[~vacios].groupby("cod_muni")["municipio"]
            .agg(lambda s: s.value_counts().index[0])
        )
        df.loc[vacios, "municipio"] = df.loc[vacios, "cod_muni"].map(mapa).fillna("SIN NOMBRE")

    df["region"] = df["departamento"].map(REGION_POR_DEPTO).fillna("SIN REGION")
    df["categoria_arma"] = df["arma_medio"].map(CATEGORIA_ARMA).fillna("OTRA")
    df["categoria_modalidad"] = df["modalidad"].map(CATEGORIA_MODALIDAD).fillna("OTROS / POR ESTABLECER")

    festivos = holidays.Colombia(years=range(2020, 2026), language="es")
    df["anio"] = df["fecha"].dt.year
    df["mes"] = df["fecha"].dt.month
    df["dia"] = df["fecha"].dt.day
    df["dia_semana"] = df["fecha"].dt.dayofweek + 1  # ISO 1=lunes ... 7=domingo
    df["es_fin_semana"] = df["dia_semana"] >= 6
    df["es_festivo"] = df["fecha"].dt.date.map(lambda d: d in festivos)

    # Targets de modelado
    df["es_sicariato"] = (df["categoria_modalidad"] == "SICARIATO").astype(int)
    df["es_feminicidio"] = (df["tipo_delito"] == "FEMINICIDIO").astype(int)
    return df


def tabla_modelado_supervisado(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Features X y target y para clasificar si el hecho es sicariato.

    No se usa `modalidad` ni `categoria_modalidad` como predictores (fuga de información).
    """
    cols_cat = ["zona", "sexo", "categoria_arma", "region", "departamento"]
    cols_num = ["anio", "mes", "dia_semana", "es_fin_semana", "es_festivo"]
    X = df[cols_cat + cols_num].copy()
    X["es_fin_semana"] = X["es_fin_semana"].astype(int)
    X["es_festivo"] = X["es_festivo"].astype(int)
    y = df["es_sicariato"].copy()
    return X, y


def perfil_municipal(df: pd.DataFrame, min_victimas: int = 30) -> pd.DataFrame:
    """Perfil por municipio para clustering (variables distintas al modelo supervisado)."""
    filas = []
    for keys, x in df.groupby(["cod_muni", "municipio", "departamento", "region"]):
        victimas = int(x["cantidad"].sum())
        filas.append({
            "cod_muni": keys[0],
            "municipio": keys[1],
            "departamento": keys[2],
            "region": keys[3],
            "victimas": victimas,
            "pct_rural": 100 * x.loc[x["zona"] == "RURAL", "cantidad"].sum() / victimas,
            "pct_sicariato": 100 * x.loc[x["es_sicariato"] == 1, "cantidad"].sum() / victimas,
            "pct_conflicto": 100 * x.loc[x["categoria_modalidad"] == "CONFLICTO ARMADO", "cantidad"].sum() / victimas,
            "pct_arma_fuego": 100 * x.loc[x["categoria_arma"] == "FUEGO", "cantidad"].sum() / victimas,
            "pct_femenino": 100 * x.loc[x["sexo"] == "FEMENINO", "cantidad"].sum() / victimas,
            "pct_fin_semana": 100 * x.loc[x["es_fin_semana"], "cantidad"].sum() / victimas,
        })
    perfil = pd.DataFrame(filas)
    perfil["log_victimas"] = np.log1p(perfil["victimas"])
    return perfil.loc[perfil["victimas"] >= min_victimas].reset_index(drop=True)
