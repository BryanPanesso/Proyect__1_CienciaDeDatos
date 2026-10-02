"""Genera el diagrama del modelo dimensional (esquema estrella) en PDF y PNG.

Uso (desde la raíz del repo):
    python scripts/generar_diagrama.py
"""
from pathlib import Path
import textwrap

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch

RAIZ = Path(__file__).resolve().parents[1]
SALIDA_PDF = RAIZ / "entrega" / "fase_a_diseño_borrador.pdf"
SALIDA_PNG = RAIZ / "entrega" / "figuras" / "modelo_dimensional.png"

INTEGRANTES = (
    "Grupo 1: Bryan Steven Panesso Avila (2380701) · Andrés Felipe Castrillón Martínez (2380664) · "
    "Javier Andrés Muñoz Tavera (2380421) · Juan David Turriago Orozco (2477182)"
)

HECHO = {
    "nombre": "fact_homicidio",
    "subtitulo": "Grano: 1 registro del reporte oficial\n(fecha × municipio × zona × sexo × arma × modalidad × delito)",
    "campos": [
        ("PK", "homicidio_id"),
        ("FK", "fecha_key"),
        ("FK", "municipio_key"),
        ("FK", "zona_key"),
        ("FK", "sexo_key"),
        ("FK", "arma_key"),
        ("FK", "modalidad_key"),
        ("FK", "delito_key"),
        ("DD", "registro_hash"),
        ("M", "cantidad  (aditiva)"),
    ],
    "xy": (0.5, 0.47),
}

DIMENSIONES = [
    {
        "nombre": "dim_fecha",
        "campos": [("PK", "fecha_key (AAAAMMDD)"), ("", "fecha"), ("", "anio"), ("", "semestre"),
                   ("", "trimestre"), ("", "mes / nombre_mes"), ("", "dia"),
                   ("", "dia_semana / nombre_dia"), ("", "es_fin_semana"), ("", "es_festivo"),
                   ("", "en_cobertura")],
        "xy": (0.13, 0.80),
    },
    {
        "nombre": "dim_municipio",
        "campos": [("PK", "municipio_key"), ("NK", "cod_muni (DIVIPOLA)"), ("", "municipio"),
                   ("", "cod_depto"), ("", "departamento"), ("", "region")],
        "xy": (0.5, 0.88),
    },
    {
        "nombre": "dim_zona",
        "campos": [("PK", "zona_key"), ("NK", "zona")],
        "xy": (0.87, 0.85),
    },
    {
        "nombre": "dim_sexo",
        "campos": [("PK", "sexo_key"), ("NK", "sexo")],
        "xy": (0.87, 0.50),
    },
    {
        "nombre": "dim_arma",
        "campos": [("PK", "arma_key"), ("NK", "arma_medio"), ("", "categoria_arma")],
        "xy": (0.80, 0.13),
    },
    {
        "nombre": "dim_modalidad",
        "campos": [("PK", "modalidad_key"), ("NK", "modalidad"), ("", "categoria_modalidad")],
        "xy": (0.20, 0.13),
    },
    {
        "nombre": "dim_delito",
        "campos": [("PK", "delito_key"), ("NK", "tipo_delito"), ("", "es_feminicidio")],
        "xy": (0.12, 0.45),
    },
]

COLOR_HECHO = "#F4B183"
COLOR_DIM = "#9DC3E6"
ALTO_LINEA = 0.022
ANCHO = 0.22


def dibujar_tabla(ax, tabla, color, ancho=ANCHO):
    x, y = tabla["xy"]
    filas = tabla["campos"]
    alto = ALTO_LINEA * (len(filas) + 1.4)
    x0, y0 = x - ancho / 2, y - alto / 2
    caja = FancyBboxPatch((x0, y0), ancho, alto, boxstyle="round,pad=0.004",
                          facecolor="white", edgecolor="#333333", linewidth=1.2, zorder=3)
    ax.add_patch(caja)
    encabezado = FancyBboxPatch((x0, y0 + alto - ALTO_LINEA * 1.3), ancho, ALTO_LINEA * 1.3,
                                boxstyle="round,pad=0.004", facecolor=color,
                                edgecolor="#333333", linewidth=1.2, zorder=4)
    ax.add_patch(encabezado)
    ax.text(x, y0 + alto - ALTO_LINEA * 0.65, tabla["nombre"], ha="center", va="center",
            fontsize=10, fontweight="bold", zorder=5)
    for i, (marca, campo) in enumerate(filas):
        yy = y0 + alto - ALTO_LINEA * (1.9 + i)
        peso = "bold" if marca in ("PK", "M") else "normal"
        ax.text(x0 + 0.008, yy, marca, fontsize=7, color="#C00000" if marca == "PK" else "#555555",
                va="center", fontweight="bold", zorder=5)
        ax.text(x0 + 0.040, yy, campo, fontsize=8, va="center", fontweight=peso, zorder=5)
    return (x0, y0, ancho, alto)


def borde_mas_cercano(caja, destino):
    x0, y0, w, h = caja
    cx, cy = x0 + w / 2, y0 + h / 2
    dx, dy = destino[0] - cx, destino[1] - cy
    escala = min((w / 2) / abs(dx) if dx else 1e9, (h / 2) / abs(dy) if dy else 1e9)
    return cx + dx * escala, cy + dy * escala


def pagina_diagrama(pdf):
    fig, ax = plt.subplots(figsize=(14, 10))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.text(0.5, 1.02, "Modelo dimensional (esquema estrella) – Homicidios en Colombia 2020-2025",
            ha="center", fontsize=15, fontweight="bold")
    ax.text(0.5, 0.995, INTEGRANTES, ha="center", fontsize=8.5, color="#444444")

    caja_hecho = dibujar_tabla(ax, HECHO, COLOR_HECHO, ancho=0.25)
    ax.text(HECHO["xy"][0], caja_hecho[1] - 0.035, HECHO["subtitulo"], ha="center", va="top",
            fontsize=8, style="italic", color="#7F3F00")
    centro_hecho = (caja_hecho[0] + caja_hecho[2] / 2, caja_hecho[1] + caja_hecho[3] / 2)

    for dim in DIMENSIONES:
        caja = dibujar_tabla(ax, dim, COLOR_DIM)
        centro_dim = (caja[0] + caja[2] / 2, caja[1] + caja[3] / 2)
        p1 = borde_mas_cercano(caja, centro_hecho)
        p2 = borde_mas_cercano(caja_hecho, centro_dim)
        ax.annotate("", xy=p1, xytext=p2, zorder=2,
                    arrowprops=dict(arrowstyle="-", color="#555555", lw=1.3))
        ax.text(p1[0] + (p2[0] - p1[0]) * 0.12, p1[1] + (p2[1] - p1[1]) * 0.12, "1",
                fontsize=8, color="#C00000", fontweight="bold", zorder=6)
        ax.text(p2[0] - (p2[0] - p1[0]) * 0.10, p2[1] - (p2[1] - p1[1]) * 0.10, "N",
                fontsize=8, color="#C00000", fontweight="bold", zorder=6)

    ax.text(0.01, -0.03,
            "PK = llave primaria (surrogate key) · FK = llave foránea · NK = llave natural del negocio · "
            "DD = dimensión degenerada · M = medida",
            fontsize=8, color="#444444")
    fig.savefig(SALIDA_PNG, dpi=150, bbox_inches="tight")
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


JUSTIFICACION = [
    ("Proceso de negocio",
     "Registro oficial de homicidios en Colombia (Policía Nacional – SIEDCO, publicado en datos.gov.co), "
     "periodo 2020-2025. Pregunta guía: ¿dónde, cuándo, cómo y contra quién se concentran los homicidios, "
     "para priorizar la asignación de recursos de prevención y seguridad?"),
    ("Tabla de hechos: fact_homicidio",
     "Grano = una fila del reporte oficial: la combinación fecha × municipio × zona × sexo de la víctima × "
     "arma × modalidad × tipo de delito. La medida 'cantidad' (número de víctimas) es totalmente aditiva; "
     "en el 99,9 % de los registros vale 1, por lo que en la práctica el grano es casi 'una víctima'. "
     "Se conserva una fila de hecho por cada fila de la fuente (validación len(hecho) == len(fuente)). "
     "registro_hash es una dimensión degenerada que identifica cada registro de forma única y habilita la carga incremental."),
    ("dim_fecha",
     "Responde '¿cuándo?'. Permite análisis por año, semestre, trimestre, mes, día de la semana, fines de semana y "
     "festivos colombianos. Se genera como calendario completo (2020-01-01 a 2025-12-31); el flag en_cobertura "
     "marca los días presentes en la fuente (días 1 a 12 de cada mes, ver limitaciones)."),
    ("dim_municipio",
     "Responde '¿dónde?'. Llave natural = código DIVIPOLA del municipio. Se desnormaliza el departamento y la región "
     "natural (Andina, Caribe, Pacífica, Orinoquía, Amazonía, Insular) dentro de la misma dimensión: es un esquema "
     "estrella (no copo de nieve) porque la jerarquía es pequeña (33 deptos / ~936 municipios) y así se evitan joins."),
    ("dim_zona",
     "Urbana / rural. Es atributo del hecho (no del municipio), porque un mismo municipio registra homicidios en ambas zonas."),
    ("dim_sexo",
     "Sexo de la víctima (masculino, femenino, sin establecer). Base para el análisis de violencia de género."),
    ("dim_arma",
     "Responde '¿con qué?'. Agrega 'categoria_arma' (fuego, blanca, contundente, explosivo) para análisis jerárquico."),
    ("dim_modalidad",
     "Responde '¿cómo / en qué contexto?'. 26 modalidades agrupadas en 'categoria_modalidad' (sicariato, riñas, "
     "violencia intrafamiliar, conflicto armado / crimen organizado, delincuencia común, violencia extrema, otros)."),
    ("dim_delito",
     "Caracterización SPOA de la Fiscalía: homicidio intencional vs. feminicidio (flag es_feminicidio)."),
    ("Alternativas consideradas",
     "(1) Copo de nieve separando dim_departamento: se descartó por la poca cardinalidad. "
     "(2) Junk dimension que combine zona, sexo y delito (3 × 3 × 2 = 18 combinaciones): es válida y reduce FKs; "
     "se mantienen separadas por claridad didáctica. (3) Una tabla de hechos agregada (municipio × día) como "
     "'snapshot' para modelado posterior de conteos."),
    ("Calidad de datos detectada",
     "Codificación rota de la 'Ñ' (aparece como '�'), espacio inicial en el nombre de la columna ' MODALIDAD PRESUNTA', "
     "un municipio con nombre vacío (cód. 52427 = MAGÜÍ), 4.383 filas idénticas que son víctimas distintas (no se eliminan) "
     "y fechas con día y mes invertidos (se corrigen en el ETL)."),
    ("Comentarios del profesor",
     "(Espacio para anotar la retroalimentación recibida en clase y los cambios aplicados en la versión revisada.)"),
]


def pagina_justificacion(pdf):
    fig = plt.figure(figsize=(14, 10))
    fig.text(0.5, 0.965, "Granularidad y justificación de las tablas", ha="center",
             fontsize=15, fontweight="bold")
    y = 0.92
    for titulo, texto in JUSTIFICACION:
        fig.text(0.05, y, titulo, fontsize=10.5, fontweight="bold", va="top", color="#1F4E79")
        lineas = textwrap.wrap(texto, 150)
        fig.text(0.05, y - 0.022, "\n".join(lineas), fontsize=9, va="top", linespacing=1.35)
        y -= 0.022 + 0.0165 * len(lineas) + 0.025
    pdf.savefig(fig)
    plt.close(fig)


def main():
    SALIDA_PNG.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(SALIDA_PDF) as pdf:
        pagina_diagrama(pdf)
        pagina_justificacion(pdf)
    print(f"Generado: {SALIDA_PDF}")
    print(f"Generado: {SALIDA_PNG}")


if __name__ == "__main__":
    main()
