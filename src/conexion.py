"""Conexión a la bodega PostgreSQL a partir de la variable DATABASE_URL del archivo .env.

Uso desde un notebook en entrega/:

    import sys
    from pathlib import Path
    sys.path.append(str(Path.cwd().parent))

    from src.conexion import obtener_engine
    engine = obtener_engine()
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, Engine, make_url
from sqlalchemy.exc import ArgumentError, NoSuchModuleError, OperationalError, SQLAlchemyError

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_ENV = RAIZ_PROYECTO / ".env"
ESQUEMA_BODEGA = "dw"


class ErrorConexion(RuntimeError):
    """Error de configuración o conexión a la base de datos, con un mensaje accionable."""


def obtener_url() -> URL:
    """Lee DATABASE_URL desde .env (o desde el entorno) y la valida."""
    load_dotenv(RUTA_ENV)
    valor = os.getenv("DATABASE_URL", "").strip().strip('"').strip("'")
    if not valor:
        raise ErrorConexion(
            "No se encontró la variable DATABASE_URL.\n"
            f"  1. Copia .env.example como .env en la raíz del proyecto ({RAIZ_PROYECTO}).\n"
            "  2. Reemplaza el valor por la connection string de tu PostgreSQL (Neon, local, etc.)."
        )

    if valor.startswith("postgres://"):
        valor = "postgresql://" + valor[len("postgres://"):]
    try:
        url = make_url(valor)
    except ArgumentError:
        raise ErrorConexion(
            "DATABASE_URL está mal formada. Formato esperado:\n"
            "  postgresql+psycopg2://usuario:clave@host:5432/base?sslmode=require"
        ) from None

    if url.get_backend_name() != "postgresql":
        raise ErrorConexion(
            f"DATABASE_URL apunta a '{url.get_backend_name()}', pero la bodega debe estar en PostgreSQL."
        )
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+psycopg2")
    faltantes = [campo for campo in ("username", "host", "database") if not getattr(url, campo)]
    if faltantes:
        raise ErrorConexion(f"A DATABASE_URL le faltan componentes: {', '.join(faltantes)}.")
    return url


def _mensaje_error_operacional(detalle: str, url: URL) -> str:
    detalle = detalle.strip()
    texto = detalle.lower()
    destino = f"{url.host}:{url.port or 5432}/{url.database}"
    if any(clave in texto for clave in ("authentication failed", "autentificaci", "autenticaci")):
        causa = f"Usuario o contraseña incorrectos para '{url.username}'. Revisa DATABASE_URL en .env."
    elif "does not exist" in texto or "no existe la base de datos" in texto:
        causa = f"La base de datos '{url.database}' no existe en el servidor. Créala o corrige el nombre."
    elif any(clave in texto for clave in ("could not translate host name", "name or service not known",
                                          "no se pudo traducir")):
        causa = f"No se pudo resolver el host '{url.host}'. Revisa el nombre del servidor y tu conexión a internet."
    elif any(clave in texto for clave in ("timeout", "timed out", "tiempo de espera")):
        causa = "Se agotó el tiempo de espera. Revisa tu conexión a internet o si el servidor está activo."
    elif any(clave in texto for clave in ("connection refused", "could not connect", "rehus", "no se pudo conectar")):
        causa = "El servidor rechazó la conexión. Verifica que PostgreSQL esté corriendo y que el puerto sea correcto."
    elif "ssl" in texto:
        causa = "Error de SSL. Los servicios en la nube (Neon, Supabase) requieren '?sslmode=require' al final de la URL."
    else:
        causa = "Error de conexión no identificado; revisa el detalle."
    return f"No se pudo conectar a PostgreSQL ({destino}).\n  Causa probable: {causa}\n  Detalle: {detalle}"


def obtener_engine(verbose: bool = True) -> Engine:
    """Crea el engine de SQLAlchemy y verifica la conexión con una consulta real."""
    url = obtener_url()
    try:
        engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 15})
        with engine.connect() as con:
            version = con.execute(text("SELECT version()")).scalar_one()
    except (NoSuchModuleError, ModuleNotFoundError) as error:
        raise ErrorConexion(
            f"Falta el driver de PostgreSQL ({error}). Ejecuta: pip install -r requirements.txt"
        ) from None
    except OperationalError as error:
        detalle = str(getattr(error, "orig", error))
        raise ErrorConexion(_mensaje_error_operacional(detalle, url)) from None
    except UnicodeDecodeError as error:
        # En Windows con idioma español, libpq devuelve el mensaje en cp1252 y psycopg2 no logra decodificarlo
        detalle = error.object.decode("cp1252", errors="replace")
        raise ErrorConexion(_mensaje_error_operacional(detalle, url)) from None
    except SQLAlchemyError as error:
        raise ErrorConexion(f"Error de SQLAlchemy al conectar: {error}") from None

    if verbose:
        # Las salidas de los notebooks se suben al repo: no se muestran usuario ni host completos
        print(f"✔ Conectado a la base '{url.database}' en {_enmascarar_host(url.host)}")
        print(f"  Servidor: {version.split(' on ')[0]}")
    return engine


def _enmascarar_host(host: str) -> str:
    partes = host.split(".")
    return host if len(partes) <= 2 else "***." + ".".join(partes[-2:])
