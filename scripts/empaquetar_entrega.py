"""Arma grupo-1-p1.zip con la estructura exigida por el enunciado del Proyecto 1.

Uso (desde la raíz del repo):
    python scripts/empaquetar_entrega.py              # estructura exacta del enunciado
    python scripts/empaquetar_entrega.py --con-codigo # además incluye src/, sql/, scripts/ y data/raw/
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
NOMBRE_ZIP = "grupo-1-p1.zip"

ARCHIVOS = [
    "entrega/fase_a_diseño.pdf",
    "entrega/fase_b_etl.ipynb",
    "entrega/fase_c_sql.ipynb",
    "entrega/fase_d_visualizaciones.ipynb",
    "entrega/informe.pdf",
    "entrega/diagrama_bodega.png",
    ".env.example",
    "requirements.txt",
    "README.md",
]
CARPETAS_CODIGO = ["src", "sql", "scripts", "data/raw"]
EXCLUIR = {"__pycache__", ".ipynb_checkpoints"}


def _archivos_de(carpeta: Path):
    return sorted(p for p in carpeta.rglob("*") if p.is_file() and not EXCLUIR & set(p.parts))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--con-codigo", action="store_true", help="incluir el código y los datos para reproducir")
    args = parser.parse_args()

    faltantes = [a for a in ARCHIVOS if not (RAIZ / a).is_file()]
    if faltantes:
        print("Faltan archivos de la entrega:\n  " + "\n  ".join(faltantes), file=sys.stderr)
        return 1

    rutas = [RAIZ / a for a in ARCHIVOS]
    if args.con_codigo:
        for carpeta in CARPETAS_CODIGO:
            rutas += _archivos_de(RAIZ / carpeta)

    destino = RAIZ / NOMBRE_ZIP
    with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for ruta in rutas:
            zf.write(ruta, ruta.relative_to(RAIZ).as_posix())

    with zipfile.ZipFile(destino) as zf:
        nombres = zf.namelist()
        if ".env" in nombres:
            destino.unlink()
            print("Se detectó un .env dentro del zip; se eliminó el paquete.", file=sys.stderr)
            return 1
    print(f"Generado: {destino} ({len(nombres)} archivos, {destino.stat().st_size / 1e6:.1f} MB)")
    for nombre in nombres if len(nombres) <= 15 else nombres[:15] + ["..."]:
        print("  " + nombre)
    return 0


if __name__ == "__main__":
    sys.exit(main())
