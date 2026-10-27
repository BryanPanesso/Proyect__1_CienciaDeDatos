"""Arma el zip de entrega con la estructura exigida por el enunciado de cada proyecto.

Uso (desde la raíz del repo):
    python scripts/empaquetar_entrega.py                          # Proyecto 1: grupo-1-p1.zip
    python scripts/empaquetar_entrega.py --proyecto p2p3          # Proyecto 2/3: grupo-1-p2p3.zip
    python scripts/empaquetar_entrega.py --proyecto p2p3 --con-codigo  # además src/, scripts/ y data/raw/
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
COMUNES = [".env.example", "requirements.txt", "README.md"]

PROYECTOS = {
    "p1": {
        "zip": "grupo-1-p1.zip",
        "archivos": [
            "entrega/fase_a_diseño.pdf",
            "entrega/fase_b_etl.ipynb",
            "entrega/fase_c_sql.ipynb",
            "entrega/fase_d_visualizaciones.ipynb",
            "entrega/informe.pdf",
            "entrega/diagrama_bodega.png",
        ],
        "codigo": ["src", "sql", "scripts", "data/raw"],
    },
    "p2p3": {
        "zip": "grupo-1-p2p3.zip",
        "archivos": [
            "entrega/fase_a_eda.ipynb",
            "entrega/fase_b_limpieza.ipynb",
            "entrega/fase_c_modelos.ipynb",
            "entrega/datos_limpios.parquet",
            "entrega/informe_p2p3.pdf",
            "entrega/presentacion.pdf",
            # Documentos breves que exige cada fase del enunciado
            "entrega/fase_a_hallazgos.pdf",
            "entrega/fase_b_decisiones.pdf",
            "entrega/fase_c_analisis_modelos.pdf",
        ],
        "codigo": ["src", "scripts", "data/raw/asesinatos_2020_2025.csv", "data/raw/AsesinatosEnColombia2020-2025.xlsx",
                   "entrega/resultados_p2p3"],
    },
}
EXCLUIR = {"__pycache__", ".ipynb_checkpoints", "_nbgen"}


def _archivos_de(ruta: Path):
    if ruta.is_file():
        return [ruta]
    return sorted(p for p in ruta.rglob("*") if p.is_file() and not EXCLUIR & set(p.parts))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--proyecto", choices=sorted(PROYECTOS), default="p1")
    parser.add_argument("--con-codigo", action="store_true", help="incluir el código y los datos para reproducir")
    args = parser.parse_args()
    proyecto = PROYECTOS[args.proyecto]

    archivos = proyecto["archivos"] + COMUNES
    faltantes = [a for a in archivos if not (RAIZ / a).is_file()]
    if faltantes:
        print("Faltan archivos de la entrega:\n  " + "\n  ".join(faltantes), file=sys.stderr)
        return 1

    rutas = [RAIZ / a for a in archivos]
    if args.con_codigo:
        for ruta in proyecto["codigo"]:
            rutas += _archivos_de(RAIZ / ruta)

    destino = RAIZ / proyecto["zip"]
    with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for ruta in dict.fromkeys(rutas):
            zf.write(ruta, ruta.relative_to(RAIZ).as_posix())

    with zipfile.ZipFile(destino) as zf:
        nombres = zf.namelist()
        if any(Path(n).name == ".env" for n in nombres):
            destino.unlink()
            print("Se detectó un .env dentro del zip; se eliminó el paquete.", file=sys.stderr)
            return 1
    print(f"Generado: {destino} ({len(nombres)} archivos, {destino.stat().st_size / 1e6:.1f} MB)")
    for nombre in nombres if len(nombres) <= 15 else nombres[:15] + ["..."]:
        print("  " + nombre)
    return 0


if __name__ == "__main__":
    sys.exit(main())
