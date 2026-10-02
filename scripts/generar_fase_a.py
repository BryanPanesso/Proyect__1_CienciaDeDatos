"""Genera los entregables de la Fase A: entrega/diagrama_bodega.png y entrega/fase_a_diseño.pdf.

Uso (desde la raíz del repo):
    python scripts/generar_fase_a.py
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

RAIZ = Path(__file__).resolve().parents[1]
RUTA_PNG = RAIZ / "entrega" / "diagrama_bodega.png"
RUTA_PDF = RAIZ / "entrega" / "fase_a_diseño.pdf"

INTEGRANTES = [
    ("Bryan Steven Panesso Avila", "2380701"),
    ("Andrés Felipe Castrillón Martínez", "2380664"),
    ("Javier Andrés Muñoz Tavera", "2380421"),
    ("Juan David Turriago Orozco", "2477182"),
]

# ---------------------------------------------------------------------------
# Modelo (fuente única para el diagrama y para las tablas del documento)
# ---------------------------------------------------------------------------
# Cada columna: (rol, nombre, tipo, descripción). Rol: PK, FK, NK (llave natural), DD, M (medida) o "".
HECHO = {
    "nombre": "dw.fact_homicidio",
    "filas": 31708,
    "columnas": [
        ("PK", "homicidio_id", "INTEGER", "Clave subrogada del registro"),
        ("FK", "fecha_key", "INTEGER", "Fecha del hecho (dim_fecha)"),
        ("FK", "municipio_key", "INTEGER", "Municipio del hecho (dim_municipio)"),
        ("FK", "zona_key", "SMALLINT", "Zona urbana / rural (dim_zona)"),
        ("FK", "sexo_key", "SMALLINT", "Sexo de la víctima (dim_sexo)"),
        ("FK", "arma_key", "SMALLINT", "Arma o medio (dim_arma)"),
        ("FK", "modalidad_key", "SMALLINT", "Modalidad presunta (dim_modalidad)"),
        ("FK", "delito_key", "SMALLINT", "Tipo de delito SPOA (dim_delito)"),
        ("DD", "registro_hash", "CHAR(40)", "Dimensión degenerada: SHA-1 único del registro fuente"),
        ("M", "cantidad", "SMALLINT", "Número de víctimas (medida aditiva)"),
    ],
}

DIMENSIONES = [
    {
        "nombre": "dw.dim_fecha", "filas": 2192, "pos": (0.14, 0.76),
        "pregunta": "¿Cuándo ocurren los homicidios?",
        "por_que": "Permite analizar tendencias, estacionalidad, efecto del día de la semana y de los festivos, que en "
                   "el análisis exploratorio resultaron ser los principales factores temporales (el domingo concentra "
                   "cerca de 1,7 veces los homicidios de un día entre semana).",
        "grano": "Un día calendario. Se genera el calendario completo 2020-01-01 a 2025-12-31 (2.192 días), no solo "
                 "los días con registros, para que los días sin hechos también existan.",
        "llave": "fecha_key = AAAAMMDD (smart key, práctica estándar en dimensiones de fecha).",
        "columnas": [
            ("PK", "fecha_key", "INTEGER", "AAAAMMDD"),
            ("NK", "fecha", "DATE", "Fecha calendario"),
            ("", "anio", "SMALLINT", "Año"),
            ("", "semestre", "SMALLINT", "1 o 2"),
            ("", "trimestre", "SMALLINT", "1 a 4"),
            ("", "mes", "SMALLINT", "1 a 12"),
            ("", "nombre_mes", "VARCHAR(10)", "ENERO ... DICIEMBRE"),
            ("", "dia", "SMALLINT", "Día del mes"),
            ("", "dia_semana", "SMALLINT", "ISO: 1 = lunes ... 7 = domingo"),
            ("", "nombre_dia", "VARCHAR(10)", "LUNES ... DOMINGO"),
            ("", "es_fin_semana", "BOOLEAN", "Sábado o domingo"),
            ("", "es_festivo", "BOOLEAN", "Festivo nacional de Colombia"),
            ("", "nombre_festivo", "VARCHAR(80)", "Nombre del festivo (nulo si no aplica)"),
            ("", "en_cobertura", "BOOLEAN", "La fuente trae datos ese día (días 1-12)"),
        ],
    },
    {
        "nombre": "dw.dim_municipio", "filas": 936, "pos": (0.50, 0.85),
        "pregunta": "¿Dónde ocurren?",
        "por_que": "La pregunta de negocio busca priorizar territorios. La violencia está muy concentrada (38 de 936 "
                   "municipios suman el 50 % de las víctimas), así que el análisis geográfico es central.",
        "grano": "Un municipio según el código DIVIPOLA del DANE. Incluye la jerarquía región > departamento > "
                 "municipio desnormalizada en la misma tabla.",
        "llave": "municipio_key (subrogada). Llave natural: cod_muni (DIVIPOLA), con UNIQUE.",
        "columnas": [
            ("PK", "municipio_key", "INTEGER", "Clave subrogada"),
            ("NK", "cod_muni", "INTEGER", "Código DIVIPOLA del municipio"),
            ("", "municipio", "VARCHAR(60)", "Nombre del municipio"),
            ("", "cod_depto", "SMALLINT", "Código DIVIPOLA del departamento"),
            ("", "departamento", "VARCHAR(40)", "Nombre del departamento"),
            ("", "region", "VARCHAR(20)", "Región natural (Andina, Caribe, Pacífica...)"),
        ],
    },
    {
        "nombre": "dw.dim_zona", "filas": 2, "pos": (0.86, 0.85),
        "pregunta": "¿En zona urbana o rural?",
        "por_que": "La zona es un atributo del hecho y no del municipio, porque un mismo municipio registra "
                   "homicidios en ambas zonas. Distingue la violencia urbana (riñas, sicariato) de la rural "
                   "(conflicto armado).",
        "grano": "Una zona (URBANA, RURAL).",
        "llave": "zona_key (subrogada); llave natural: zona.",
        "columnas": [("PK", "zona_key", "SMALLINT", "Clave subrogada"),
                     ("NK", "zona", "VARCHAR(10)", "URBANA / RURAL")],
    },
    {
        "nombre": "dw.dim_sexo", "filas": 3, "pos": (0.86, 0.50),
        "pregunta": "¿Contra quién?",
        "por_que": "Permite el análisis con enfoque de género: la violencia contra las mujeres tiene un perfil "
                   "distinto (más violencia intrafamiliar y armas blancas).",
        "grano": "Un valor de sexo de la víctima (MASCULINO, FEMENINO, SIN ESTABLECER).",
        "llave": "sexo_key (subrogada); llave natural: sexo.",
        "columnas": [("PK", "sexo_key", "SMALLINT", "Clave subrogada"),
                     ("NK", "sexo", "VARCHAR(20)", "Sexo de la víctima")],
    },
    {
        "nombre": "dw.dim_arma", "filas": 5, "pos": (0.80, 0.14),
        "pregunta": "¿Con qué?",
        "por_que": "El tipo de arma orienta políticas concretas (control de armas de fuego, campañas contra el porte "
                   "de armas blancas). La categoría agregada permite análisis jerárquico.",
        "grano": "Un arma o medio tal como lo reporta la fuente (5 valores).",
        "llave": "arma_key (subrogada); llave natural: arma_medio.",
        "columnas": [("PK", "arma_key", "SMALLINT", "Clave subrogada"),
                     ("NK", "arma_medio", "VARCHAR(50)", "Arma o medio reportado"),
                     ("", "categoria_arma", "VARCHAR(20)", "FUEGO, BLANCA, CONTUNDENTE, EXPLOSIVO")],
    },
    {
        "nombre": "dw.dim_modalidad", "filas": 26, "pos": (0.20, 0.14),
        "pregunta": "¿Cómo y en qué contexto?",
        "por_que": "La modalidad revela la dinámica criminal (sicariato, riñas, conflicto armado, violencia "
                   "intrafamiliar). Las 26 modalidades se agrupan en 7 categorías para que sean interpretables.",
        "grano": "Una modalidad presunta tal como la reporta la fuente (26 valores).",
        "llave": "modalidad_key (subrogada); llave natural: modalidad.",
        "columnas": [("PK", "modalidad_key", "SMALLINT", "Clave subrogada"),
                     ("NK", "modalidad", "VARCHAR(60)", "Modalidad presunta"),
                     ("", "categoria_modalidad", "VARCHAR(40)", "Agrupación en 7 categorías")],
    },
    {
        "nombre": "dw.dim_delito", "filas": 2, "pos": (0.13, 0.46),
        "pregunta": "¿Qué tipo penal?",
        "por_que": "Distingue el homicidio intencional del feminicidio según la caracterización SPOA de la Fiscalía. "
                   "Es necesaria para medir la tipificación de feminicidios.",
        "grano": "Una caracterización SPOA (2 valores).",
        "llave": "delito_key (subrogada); llave natural: tipo_delito.",
        "columnas": [("PK", "delito_key", "SMALLINT", "Clave subrogada"),
                     ("NK", "tipo_delito", "VARCHAR(40)", "Caracterización SPOA"),
                     ("", "es_feminicidio", "BOOLEAN", "TRUE si es feminicidio")],
    },
]

PREGUNTAS = [
    ("P1", "¿Cómo evolucionan los homicidios mes a mes y cuánto cambian frente al mismo mes del año anterior?",
     ["fecha"]),
    ("P2", "¿Qué departamentos y municipios concentran las víctimas y cuáles lideran dentro de cada departamento?",
     ["municipio"]),
    ("P3", "¿Cómo se combinan región, zona y tipo de modalidad?", ["municipio", "zona", "modalidad"]),
    ("P4", "¿Qué días de la semana y qué festivos son más violentos?", ["fecha"]),
    ("P5", "¿En qué se diferencia el perfil de las víctimas mujeres y hombres (arma, modalidad, feminicidio)?",
     ["sexo", "arma", "modalidad", "delito"]),
    ("P6", "¿Qué perfil de violencia tienen los municipios (ruralidad, conflicto armado, volumen)?",
     ["municipio", "zona", "modalidad"]),
]

COLOR_HECHO = "#F4B183"
COLOR_DIM = "#9DC3E6"
COLOR_TITULO = colors.HexColor("#1F4E79")


# ---------------------------------------------------------------------------
# Diagrama (PNG)
# ---------------------------------------------------------------------------
def _dibujar_tabla(ax, nombre, columnas, centro, color, ancho, filas):
    alto_linea = 0.0205
    alto = alto_linea * (len(columnas) + 1.5)
    x0, y0 = centro[0] - ancho / 2, centro[1] - alto / 2
    ax.add_patch(FancyBboxPatch((x0, y0), ancho, alto, boxstyle="round,pad=0.003",
                                facecolor="white", edgecolor="#333333", lw=1.2, zorder=3))
    ax.add_patch(Rectangle((x0, y0 + alto - alto_linea * 1.35), ancho, alto_linea * 1.35,
                           facecolor=color, edgecolor="#333333", lw=1.2, zorder=4))
    ax.text(centro[0], y0 + alto - alto_linea * 0.68, nombre, ha="center", va="center",
            fontsize=10, fontweight="bold", zorder=5)
    ax.text(x0 + ancho - 0.004, y0 - 0.012, f"{filas:,} filas".replace(",", "."), ha="right",
            fontsize=7, color="#666666", style="italic")
    for i, (rol, col, tipo, _) in enumerate(columnas):
        yy = y0 + alto - alto_linea * (1.95 + i)
        color_rol = {"PK": "#C00000", "FK": "#2E75B6", "M": "#7F3F00"}.get(rol, "#666666")
        ax.text(x0 + 0.006, yy, rol, fontsize=6.5, color=color_rol, va="center", fontweight="bold", zorder=5)
        ax.text(x0 + 0.032, yy, col, fontsize=7.8, va="center", zorder=5,
                fontweight="bold" if rol in ("PK", "M") else "normal")
        ax.text(x0 + ancho - 0.006, yy, tipo, fontsize=6.8, va="center", ha="right", color="#555555", zorder=5)
    return x0, y0, ancho, alto


def _punto_borde(caja, destino):
    x0, y0, w, h = caja
    cx, cy = x0 + w / 2, y0 + h / 2
    dx, dy = destino[0] - cx, destino[1] - cy
    escala = min((w / 2) / abs(dx) if dx else 1e9, (h / 2) / abs(dy) if dy else 1e9)
    return cx + dx * escala, cy + dy * escala


def generar_diagrama():
    fig, ax = plt.subplots(figsize=(16, 11))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.text(0.5, 1.025, "Bodega de datos – Homicidios en Colombia 2020-2025 (esquema estrella, PostgreSQL)",
            ha="center", fontsize=15, fontweight="bold")
    ax.text(0.5, 1.0, "Grupo 1 · " + " · ".join(n for n, _ in INTEGRANTES), ha="center", fontsize=9,
            color="#444444")

    caja_hecho = _dibujar_tabla(ax, HECHO["nombre"], HECHO["columnas"], (0.5, 0.47), COLOR_HECHO, 0.27,
                                HECHO["filas"])
    ax.text(0.5, caja_hecho[1] - 0.04,
            "Grano: 1 registro del reporte oficial\n(fecha × municipio × zona × sexo × arma × modalidad × delito)",
            ha="center", va="top", fontsize=8.5, style="italic", color="#7F3F00")
    centro_hecho = (caja_hecho[0] + caja_hecho[2] / 2, caja_hecho[1] + caja_hecho[3] / 2)

    for dim in DIMENSIONES:
        caja = _dibujar_tabla(ax, dim["nombre"], dim["columnas"], dim["pos"], COLOR_DIM, 0.235, dim["filas"])
        centro_dim = (caja[0] + caja[2] / 2, caja[1] + caja[3] / 2)
        p_dim, p_hecho = _punto_borde(caja, centro_hecho), _punto_borde(caja_hecho, centro_dim)
        ax.plot([p_dim[0], p_hecho[0]], [p_dim[1], p_hecho[1]], color="#555555", lw=1.3, zorder=2)
        ax.text(p_dim[0] + (p_hecho[0] - p_dim[0]) * 0.10, p_dim[1] + (p_hecho[1] - p_dim[1]) * 0.10 + 0.008,
                "1", fontsize=9, color="#C00000", fontweight="bold", zorder=6)
        ax.text(p_hecho[0] - (p_hecho[0] - p_dim[0]) * 0.10, p_hecho[1] - (p_hecho[1] - p_dim[1]) * 0.10 + 0.008,
                "N", fontsize=9, color="#C00000", fontweight="bold", zorder=6)

    ax.text(0.0, -0.035, "PK = clave primaria (subrogada) · FK = clave foránea · NK = llave natural (UNIQUE) · "
            "DD = dimensión degenerada · M = medida · Relaciones 1:N de cada dimensión hacia el hecho",
            fontsize=8.5, color="#444444")
    RUTA_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(RUTA_PNG, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Generado: {RUTA_PNG}")


# ---------------------------------------------------------------------------
# Documento (PDF)
# ---------------------------------------------------------------------------
estilos = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=estilos["Heading1"], fontSize=15, textColor=COLOR_TITULO, spaceBefore=6,
                    spaceAfter=6)
H2 = ParagraphStyle("H2", parent=estilos["Heading2"], fontSize=12, textColor=COLOR_TITULO, spaceBefore=8,
                    spaceAfter=4)
P = ParagraphStyle("P", parent=estilos["BodyText"], fontSize=9.5, leading=13, spaceAfter=4)
CELDA = ParagraphStyle("Celda", parent=P, fontSize=8, leading=10, spaceAfter=0)
CELDA_B = ParagraphStyle("CeldaB", parent=CELDA, fontName="Helvetica-Bold")


def _tabla(datos, anchos, encabezado=True, zebra=True, estilo_encabezado=None):
    estilo_encabezado = estilo_encabezado or CELDA_B
    filas = [[Paragraph(str(c), estilo_encabezado if (encabezado and i == 0) else CELDA) for c in fila]
             for i, fila in enumerate(datos)]
    tabla = Table(filas, colWidths=anchos, repeatRows=1 if encabezado else 0)
    estilo = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFBFBF")),
              ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if encabezado:
        estilo.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEBF7")))
    if zebra:
        estilo += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F7F7F7"))
                   for i in range(2 if encabezado else 1, len(datos), 2)]
    tabla.setStyle(TableStyle(estilo))
    return tabla


def _pie_pagina(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.grey)
    ancho, _ = canvas._pagesize
    canvas.drawString(1.8 * cm, 1.0 * cm, "Proyecto 1 · Fase A – Diseño de la bodega · Grupo 1")
    canvas.drawRightString(ancho - 1.8 * cm, 1.0 * cm, f"Página {doc.page}")
    canvas.restoreState()


def _portada():
    tit = ParagraphStyle("Tit", parent=H1, fontSize=22, leading=28, alignment=TA_CENTER)
    sub = ParagraphStyle("Sub", parent=P, fontSize=12, leading=16, alignment=TA_CENTER)
    elementos = [Spacer(1, 4 * cm),
                 Paragraph("Proyecto 1 – Fase A", sub),
                 Paragraph("Diseño de la bodega de datos:<br/>Homicidios en Colombia 2020-2025", tit),
                 Spacer(1, 0.8 * cm),
                 Paragraph("Modelo dimensional (esquema estrella) implementado en PostgreSQL", sub),
                 Spacer(1, 2.5 * cm)]
    datos = [["Integrante", "Código"]] + [[n, c] for n, c in INTEGRANTES]
    t = _tabla(datos, [8 * cm, 3 * cm], zebra=False)
    t.hAlign = "CENTER"
    elementos += [Paragraph("<b>Grupo 1</b>", sub), Spacer(1, 0.3 * cm), t, Spacer(1, 2.5 * cm),
                  Paragraph(f"Ciencia de Datos · {date.today():%B de %Y}".replace("October", "octubre")
                            .replace("September", "septiembre"), sub),
                  PageBreak()]
    return elementos


def _seccion_contexto():
    e = [Paragraph("1. Contexto y preguntas de negocio", H1),
         Paragraph(
             "La bodega integra el registro oficial de homicidios de la Policía Nacional de Colombia (publicado en "
             "datos.gov.co) entre 2020 y 2025: 31.708 registros, 31.746 víctimas, 33 departamentos y 936 municipios. "
             "Su objetivo es responder la pregunta de negocio del grupo:", P),
         Paragraph("<i>¿Dónde, cuándo, cómo y contra quién se concentran los homicidios en Colombia entre 2020 y 2025, y "
                   "qué municipios y departamentos deberían priorizarse para la asignación de recursos de prevención "
                   "y seguridad?</i>", P),
         Paragraph("De ella se derivan seis preguntas analíticas, que se responden con SQL en la Fase C. La matriz "
                   "muestra qué dimensiones necesita cada pregunta (matriz de bus): todas las dimensiones son usadas "
                   "por al menos una pregunta, así que ninguna sobra.", P)]
    dims = ["fecha", "municipio", "zona", "sexo", "arma", "modalidad", "delito"]
    datos = [["#", "Pregunta analítica"] + [d if len(d) <= 6 else d[:5] + "." for d in dims]]
    for cod, texto, usadas in PREGUNTAS:
        datos.append([cod, texto] + ["X" if d in usadas else "" for d in dims])
    encabezado_pequeno = ParagraphStyle("EncPeq", parent=CELDA_B, fontSize=6.5, leading=8)
    t = _tabla(datos, [0.8 * cm, 7.2 * cm] + [1.34 * cm] * 7, estilo_encabezado=encabezado_pequeno)
    t.setStyle(TableStyle([("ALIGN", (2, 1), (-1, -1), "CENTER")]))
    e += [t]
    return e


def _seccion_grano():
    return [
        Paragraph("2. Proceso de negocio y granularidad", H1),
        Paragraph("<b>Proceso de negocio:</b> registro de homicidios reportados por la Policía Nacional.", P),
        Paragraph("<b>Grano de la tabla de hechos:</b> <u>una fila por cada registro del reporte oficial</u>, es decir, "
                  "por cada combinación de fecha × municipio × zona × sexo de la víctima × arma × modalidad × tipo de "
                  "delito que publica la fuente. La medida <b>cantidad</b> es el número de víctimas del registro; vale 1 "
                  "en el 99,9 % de los casos, así que en la práctica el grano es casi «una víctima».", P),
        Paragraph("<b>Por qué este grano:</b> es el nivel más atómico que ofrece la fuente. Con él se puede agregar a "
                  "cualquier nivel (día, mes, municipio, departamento, región, tipo de arma...) sin perder "
                  "información y sin tener que rediseñar la bodega cuando aparezcan preguntas nuevas. La medida es "
                  "totalmente aditiva en todas las dimensiones. Se conserva una fila de hecho por cada fila de la "
                  "fuente (control: <font face='Courier'>len(hecho) == len(fuente)</font>).", P),
        Paragraph("<b>Filas idénticas:</b> la fuente tiene 4.383 filas idénticas en todos sus atributos. No son "
                  "duplicados, sino víctimas distintas con las mismas características (por ejemplo, dos hombres "
                  "asesinados por sicariato el mismo día en el mismo municipio). Por eso no se eliminan y cada registro "
                  "se identifica con la dimensión degenerada <b>registro_hash</b> (SHA-1 de los atributos más el número "
                  "de ocurrencia), que tiene restricción UNIQUE y permite futuras cargas incrementales.", P),
    ]


def _seccion_diagrama():
    return [NextPageTemplate("horizontal"), PageBreak(),
            Paragraph("3. Diagrama de la bodega", H1),
            Image(str(RUTA_PNG), width=25 * cm, height=15 * cm, kind="proportional"),
            NextPageTemplate("vertical"), PageBreak()]


def _seccion_hecho():
    datos = [["Rol", "Columna", "Tipo", "Descripción"]] + [list(c) for c in HECHO["columnas"]]
    return [Paragraph("4. Tabla de hechos: dw.fact_homicidio", H1),
            Paragraph("Tabla de hechos transaccional con 31.708 filas. Cada clave foránea tiene restricción "
                      "REFERENCES hacia su dimensión y un índice para acelerar los JOIN. <b>cantidad</b> tiene "
                      "CHECK (cantidad &gt; 0).", P),
            _tabla(datos, [1.1 * cm, 3.2 * cm, 2.3 * cm, 10.4 * cm])]


def _seccion_dimensiones():
    e = [Paragraph("5. Dimensiones y su justificación", H1),
         Paragraph("Todas las dimensiones usan una clave subrogada entera generada en el ETL. La llave de negocio se "
                   "conserva como atributo con restricción UNIQUE, y los cambios de atributos se manejan como SCD tipo 1 "
                   "(sobrescritura), porque los catálogos de la fuente son estables.", P)]
    for dim in DIMENSIONES:
        ficha = _tabla([
            ["Pregunta que responde", dim["pregunta"]],
            ["Por qué existe", dim["por_que"]],
            ["Granularidad", dim["grano"]],
            ["Claves", dim["llave"]],
            ["Cardinalidad", f"{dim['filas']:,} filas".replace(",", ".")],
        ], [3.4 * cm, 13.6 * cm], encabezado=False, zebra=False)
        ficha.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#DDEBF7"))]))
        atributos = _tabla([["Rol", "Atributo", "Tipo", "Descripción"]] + [list(c) for c in dim["columnas"]],
                           [1.1 * cm, 3.4 * cm, 2.5 * cm, 10.0 * cm])
        e.append(KeepTogether([Paragraph(dim["nombre"], H2), ficha, Spacer(1, 0.15 * cm), atributos]))
    return e


def _seccion_decisiones():
    decisiones = [
        ["Decisión", "Justificación"],
        ["Estrella y no copo de nieve",
         "La jerarquía geográfica es pequeña (6 regiones, 33 departamentos, 936 municipios). Desnormalizarla en "
         "dim_municipio evita JOINs adicionales y simplifica las consultas, con un costo de almacenamiento despreciable."],
        ["Calendario completo en dim_fecha",
         "Incluir todos los días (y no solo los que tienen registros) permite contar días sin hechos y calcular "
         "promedios diarios correctos. El atributo en_cobertura marca los días que trae la fuente."],
        ["Smart key AAAAMMDD en dim_fecha",
         "Es legible, ordenable y se calcula sin consultar la dimensión; es la práctica estándar (Kimball)."],
        ["dia_semana en formato ISO (1 = lunes)",
         "Coincide con EXTRACT(ISODOW) de PostgreSQL y evita ambigüedades al ordenar."],
        ["Atributos derivados (categorías, región, festivos)",
         "categoria_arma, categoria_modalidad, region y es_festivo / nombre_festivo agregan valor analítico que la "
         "fuente no trae y que el EDA mostró relevantes."],
        ["Dimensiones pequeñas separadas",
         "zona, sexo y delito podrían unirse en una junk dimension (3 × 3 × 2 = 18 combinaciones). Se mantienen "
         "separadas por claridad semántica, porque cada una responde una pregunta distinta."],
        ["Dimensión degenerada registro_hash",
         "Identifica cada registro de la fuente aunque haya filas idénticas; habilita cargas incrementales "
         "idempotentes (INSERT ... ON CONFLICT DO NOTHING)."],
        ["Restricciones en la base de datos",
         "PK, FK, UNIQUE y CHECK (por ejemplo, cod_muni / 1000 = cod_depto) hacen que PostgreSQL garantice la "
         "integridad, no solo el código del ETL."],
    ]
    return [Paragraph("6. Decisiones de diseño", H1), _tabla(decisiones, [4.6 * cm, 12.4 * cm])]


def _seccion_calidad():
    calidad = [
        ["Problema en la fuente", "Tratamiento en el ETL", "Impacto en el diseño"],
        ["La Ñ llega como carácter de reemplazo U+FFFD (se ve «RI?AS», «NARI?O»)", "Reemplazo por Ñ y normalización NFC",
         "Llaves naturales de texto limpias"],
        ["Columna ' MODALIDAD PRESUNTA' con espacio", "Nombres en snake_case", "Nombres de columnas consistentes"],
        ["Municipio 52427 con nombre vacío", "Imputación por código DIVIPOLA", "dim_municipio con 1 nombre por código"],
        ["Fecha con día y mes invertidos (solo días 1-12)", "Intercambio de día y mes, validado con el patrón semanal",
         "dim_fecha.en_cobertura documenta la cobertura parcial"],
        ["4.383 filas idénticas", "Se conservan (son víctimas distintas)", "registro_hash como dimensión degenerada"],
        ["Códigos DIVIPOLA leídos como números", "Se tratan como llaves naturales", "No se usan como medidas"],
    ]
    return [Paragraph("7. Calidad de datos e impacto en el diseño", H1),
            _tabla(calidad, [5.4 * cm, 5.8 * cm, 5.8 * cm]),
            Spacer(1, 0.2 * cm),
            Paragraph("<b>Limitación:</b> la fuente solo contiene los días 1 a 12 de cada mes (864 de 2.192 días, cerca "
                      "del 40 %). Las comparaciones relativas (entre años, meses, territorios o tipos de arma) son válidas "
                      "porque la cobertura es igual en todos los periodos, pero los totales absolutos subestiman la cifra "
                      "real.", P)]


def _seccion_implementacion():
    return [Paragraph("8. Implementación física", H1),
            Paragraph("La bodega vive en el esquema <b>dw</b> de PostgreSQL. El DDL completo está en "
                      "<font face='Courier'>sql/ddl_bodega.sql</font> y lo ejecuta el notebook "
                      "<font face='Courier'>entrega/fase_b_etl.ipynb</font>, que se conecta con SQLAlchemy usando la "
                      "variable DATABASE_URL del archivo .env. La carga es completa, idempotente y transaccional: se "
                      "recrea el esquema, se cargan las dimensiones y después el hecho con COPY, y si algo falla se "
                      "revierte todo. Se crean índices sobre las claves foráneas más usadas (fecha, municipio, arma, "
                      "modalidad).", P),
            Paragraph("<b>Cambios respecto al borrador del avance 2:</b> tipos de datos de PostgreSQL definidos para "
                      "cada columna; dia_semana en formato ISO; nuevo atributo nombre_festivo; restricciones CHECK; "
                      "índices; esquema dedicado dw; y la categoría «conflicto armado / crimen organizado» renombrada "
                      "como «conflicto armado».", P)]


def generar_pdf():
    margen = 1.8 * cm
    doc = BaseDocTemplate(str(RUTA_PDF), pagesize=A4, leftMargin=margen, rightMargin=margen, topMargin=margen,
                          bottomMargin=margen, title="Fase A - Diseño de la bodega - Grupo 1",
                          author="Grupo 1 - Ciencia de Datos")
    ancho_v, alto_v = A4
    ancho_h, alto_h = landscape(A4)
    doc.addPageTemplates([
        PageTemplate("vertical", [Frame(margen, margen, ancho_v - 2 * margen, alto_v - 2 * margen, id="v")],
                     pagesize=A4, onPage=_pie_pagina),
        PageTemplate("horizontal", [Frame(margen, margen, ancho_h - 2 * margen, alto_h - 2 * margen, id="h")],
                     pagesize=landscape(A4), onPage=_pie_pagina),
    ])
    historia = (_portada() + _seccion_contexto() + _seccion_grano() + _seccion_diagrama() + _seccion_hecho()
                + _seccion_dimensiones() + _seccion_decisiones() + _seccion_calidad() + _seccion_implementacion())
    doc.build(historia)
    print(f"Generado: {RUTA_PDF}")


if __name__ == "__main__":
    generar_diagrama()
    generar_pdf()
