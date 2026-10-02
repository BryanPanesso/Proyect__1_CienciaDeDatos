"""Genera el entregable de la Fase E: entrega/informe.pdf (informe ejecutivo de 4-6 páginas).

Requiere que existan entrega/diagrama_bodega.png (Fase A) y las figuras de entrega/figuras/ (Fase D).

Uso (desde la raíz del repo):
    python scripts/generar_informe.py
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

RAIZ = Path(__file__).resolve().parents[1]
RUTA_PDF = RAIZ / "entrega" / "informe.pdf"
RUTA_DIAGRAMA = RAIZ / "entrega" / "diagrama_bodega.png"
RUTA_FIGURAS = RAIZ / "entrega" / "figuras"

INTEGRANTES = [
    ("Bryan Steven Panesso Avila", "2380701"),
    ("Andrés Felipe Castrillón Martínez", "2380664"),
    ("Javier Andrés Muñoz Tavera", "2380421"),
    ("Juan David Turriago Orozco", "2477182"),
]

MARGEN = 1.8 * cm
ANCHO_UTIL = A4[0] - 2 * MARGEN
COLOR_TITULO = colors.HexColor("#1F4E79")

estilos = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=estilos["Heading1"], fontSize=14, textColor=COLOR_TITULO, spaceBefore=4,
                    spaceAfter=5)
H2 = ParagraphStyle("H2", parent=estilos["Heading2"], fontSize=11.5, textColor=COLOR_TITULO, spaceBefore=6,
                    spaceAfter=3)
P = ParagraphStyle("P", parent=estilos["BodyText"], fontSize=9.5, leading=13, spaceAfter=4)
PIE = ParagraphStyle("Pie", parent=P, fontSize=8, leading=10, textColor=colors.HexColor("#555555"),
                     alignment=TA_CENTER, spaceAfter=6)
CELDA = ParagraphStyle("Celda", parent=P, fontSize=8, leading=10, spaceAfter=0)
CELDA_B = ParagraphStyle("CeldaB", parent=CELDA, fontName="Helvetica-Bold")
DESTACADO = ParagraphStyle("Destacado", parent=P, backColor=colors.HexColor("#FFF2CC"),
                           borderColor=colors.HexColor("#E0C060"), borderWidth=0.6, borderPadding=5,
                           spaceBefore=4, spaceAfter=8)


def _tabla(datos, anchos, zebra=True):
    filas = [[Paragraph(str(c), CELDA_B if i == 0 else CELDA) for c in fila] for i, fila in enumerate(datos)]
    tabla = Table(filas, colWidths=anchos, repeatRows=1)
    estilo = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFBFBF")),
              ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEBF7")),
              ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if zebra:
        estilo += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F7F7F7")) for i in range(2, len(datos), 2)]
    tabla.setStyle(TableStyle(estilo))
    return tabla


def _figura(ruta: Path, ancho: float, pie: str):
    if not ruta.exists():
        raise FileNotFoundError(f"No existe {ruta}. Ejecute antes la fase que la genera (A o D).")
    w, h = ImageReader(str(ruta)).getSize()
    return KeepTogether([Image(str(ruta), width=ancho, height=ancho * h / w), Paragraph(pie, PIE)])


def _vinetas(textos):
    return ListFlowable([ListItem(Paragraph(t, P), leftIndent=12) for t in textos], bulletType="bullet",
                        start="•", leftIndent=12, bulletFontSize=9)


def _pie_pagina(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.grey)
    canvas.drawString(MARGEN, 1.0 * cm, "Proyecto 1 · Informe final – Homicidios en Colombia 2020-2025 · Grupo 1")
    canvas.drawRightString(A4[0] - MARGEN, 1.0 * cm, f"Página {doc.page}")
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Secciones
# ---------------------------------------------------------------------------
def _encabezado():
    titulo = ParagraphStyle("Tit", parent=H1, fontSize=18, leading=22, alignment=TA_CENTER, spaceAfter=2)
    sub = ParagraphStyle("Sub", parent=P, fontSize=10, alignment=TA_CENTER, textColor=colors.HexColor("#444444"))
    fecha = f"{date.today():%B de %Y}".replace("October", "octubre").replace("September", "septiembre")
    return [Paragraph("¿Dónde, cuándo y cómo se concentran los homicidios en Colombia? (2020-2025)", titulo),
            Paragraph("Proyecto 1 – Bodega de datos, ETL y análisis descriptivo · Ciencia de Datos · " + fecha, sub),
            Paragraph("<b>Grupo 1:</b> " + " · ".join(f"{n} ({c})" for n, c in INTEGRANTES), sub),
            Spacer(1, 0.3 * cm)]


def _seccion_resumen():
    return [
        Paragraph("1. Resumen ejecutivo", H1),
        Paragraph(
            "Construimos una bodega de datos en PostgreSQL (esquema estrella con 1 tabla de hechos y 7 dimensiones) "
            "a partir del registro oficial de homicidios de la Policía Nacional publicado en datos.gov.co: 31.708 "
            "registros y 31.746 víctimas entre 2020 y 2025, en 936 municipios. Un pipeline ETL en Python limpia y "
            "carga los datos, y seis consultas SQL analíticas alimentan ocho visualizaciones.", P),
        Paragraph(
            "<b>En una frase:</b> la violencia homicida en Colombia está <b>estancada</b> en un nivel alto desde 2021, "
            "está <b>muy concentrada</b> en pocas ciudades (38 municipios suman la mitad de las víctimas) y tiene "
            "<b>perfiles distintos</b> según el territorio y el sexo de la víctima: sicariato urbano en las capitales, "
            "conflicto armado en la Orinoquía rural y violencia intrafamiliar contra las mujeres.", DESTACADO),
    ]


def _seccion_preguntas():
    datos = [
        ["#", "Pregunta de negocio", "Consulta SQL (técnica principal)", "Visualización"],
        ["P1", "¿Cómo evolucionan los homicidios mes a mes y cuánto cambian frente al mismo mes del año anterior?",
         "q1: LAG por mes y media móvil de 12 meses", "V1 serie mensual, V2 variación interanual"],
        ["P2", "¿Qué departamentos y municipios concentran las víctimas y cuáles lideran en cada departamento?",
         "q2: RANK / ROW_NUMBER por departamento", "V3 top 10 departamentos"],
        ["P3", "¿Cómo se combinan región, zona y tipo de modalidad?",
         "q3: JOIN explícito y GROUP BY de 3 dimensiones", "V4 mapa de calor"],
        ["P4", "¿Qué días de la semana y qué festivos son más violentos?",
         "q4: LEFT JOIN desde el calendario completo", "V5 barras por día"],
        ["P5", "¿En qué se diferencia el perfil de las víctimas mujeres y hombres?",
         "q5: GROUPING SETS por modalidad y arma", "V6 perfil por sexo"],
        ["P6", "¿Qué perfil de violencia tienen los municipios (volumen, ruralidad, conflicto armado)?",
         "q6: NTILE, suma acumulada y FILTER", "V7 distribución, V8 dispersión"],
    ]
    return [
        Paragraph("2. Preguntas de negocio", H1),
        Paragraph("<b>Pregunta general:</b> <i>¿dónde, cuándo, cómo y contra quién se concentran los homicidios en "
                  "Colombia entre 2020 y 2025, y qué municipios y departamentos deberían priorizarse para la "
                  "asignación de recursos de prevención y seguridad?</i> La desagregamos en seis preguntas "
                  "específicas, cada una respondida por una consulta de la Fase C y graficada en la Fase D:", P),
        _tabla(datos, [0.8 * cm, 7.4 * cm, 5.0 * cm, ANCHO_UTIL - 13.2 * cm]),
    ]


def _seccion_bodega():
    return [
        PageBreak(),
        Paragraph("3. La bodega de datos", H1),
        Paragraph(
            "El modelo es un <b>esquema estrella</b>. La tabla de hechos <font face='Courier'>fact_homicidio</font> "
            "tiene el grano más fino que ofrece la fuente: <b>una fila por registro del reporte oficial</b>, con la "
            "medida aditiva <font face='Courier'>cantidad</font> (número de víctimas). Las siete dimensiones "
            "responden a las preguntas <i>cuándo</i> (fecha, con festivos y calendario completo), <i>dónde</i> "
            "(municipio con la jerarquía región &gt; departamento, y zona), <i>contra quién</i> (sexo), <i>con qué</i> "
            "(arma), <i>cómo</i> (modalidad agrupada en 7 categorías) y <i>qué delito</i> (homicidio o feminicidio).",
            P),
        _figura(RUTA_DIAGRAMA, ANCHO_UTIL,
                "Figura 1. Diagrama de la bodega (esquema dw en PostgreSQL). La justificación de cada dimensión está "
                "en fase_a_diseño.pdf."),
        Paragraph("<b>Pipeline ETL</b> (fase_b_etl.ipynb, un solo Restart &amp; Run All):", P),
        _vinetas([
            "<b>Extracción:</b> lectura del CSV crudo con pandas y verificación de columnas y filas esperadas.",
            "<b>Transformación:</b> corrección de la fecha (día y mes venían invertidos), reparación de la Ñ "
            "dañada por la codificación, normalización de textos, categorías derivadas, festivos de Colombia y "
            "claves subrogadas.",
            "<b>Carga:</b> DDL con PK, FK, UNIQUE y CHECK; carga con COPY en una sola transacción mediante SQLAlchemy "
            "y la variable DATABASE_URL del archivo .env; mensajes claros si la conexión falla.",
            "<b>Validación:</b> 31.708 filas de hecho = 31.708 filas fuente, 31.746 víctimas en ambos lados y cero "
            "claves huérfanas.",
        ]),
    ]


def _seccion_hallazgo_1():
    return [
        PageBreak(),
        Paragraph("4. Hallazgos clave", H1),
        Paragraph("Hallazgo 1. La violencia está muy concentrada en pocas ciudades", H2),
        Paragraph(
            "De los 936 municipios con al menos una víctima, <b>38 (el 4 %) concentran el 50 % de las víctimas y 200 "
            "concentran el 80 %</b>. El 10 % de municipios con más casos reúne el 65,6 % del total. La distribución es "
            "muy asimétrica: la mediana es de 9 víctimas por municipio, pero la media es de 33,9, porque Bogotá "
            "(2.621) y Cali (2.561) suman por sí solas el 16 % del país.", P),
        _figura(RUTA_FIGURAS / "v7_distribucion_municipios.png", ANCHO_UTIL,
                "Figura 2 (V7). Distribución de víctimas por municipio y curva de concentración (Pareto)."),
        Paragraph(
            "El peso de la ciudad principal cambia mucho entre departamentos: Cali tiene el 46 % de las víctimas del "
            "Valle del Cauca y Barranquilla el 52 % del Atlántico, mientras que en Antioquia Medellín solo aporta el "
            "19 % y en Cauca la violencia está repartida en municipios intermedios como Santander de Quilichao (15 %).",
            P),
        _figura(RUTA_FIGURAS / "v3_departamentos.png", ANCHO_UTIL * 0.86,
                "Figura 3 (V3). Top 10 departamentos y peso de sus tres municipios con más víctimas."),
        Paragraph("<b>Implicación:</b> una estrategia focalizada en unas 40 ciudades cubriría la mitad del problema; "
                  "en departamentos como Antioquia o Cauca, en cambio, hace falta una estrategia regional y no solo "
                  "en la capital.", DESTACADO),
    ]


def _seccion_hallazgo_2():
    return [
        PageBreak(),
        Paragraph("Hallazgo 2. Un nivel estancado desde 2021, con picos de fin de semana y festivos", H2),
        Paragraph(
            "Tras la caída de la cuarentena (abril de 2020: 233 víctimas, el mínimo de la serie), los homicidios "
            "volvieron rápido a su nivel previo. <b>Desde 2021 la media móvil de 12 meses se mantiene plana en unas "
            "450 víctimas por mes</b>, y los totales anuales de 2021 a 2025 varían menos del 2,5 % (entre 5.332 y "
            "5.460). Las alzas interanuales de más del 30 % a mediados de 2021 son un rebote estadístico frente a la "
            "cuarentena, no un aumento real.", P),
        _figura(RUTA_FIGURAS / "v1_serie_mensual.png", ANCHO_UTIL,
                "Figura 4 (V1). Víctimas por mes y media móvil de 12 meses."),
        Paragraph(
            "Dentro de la semana el patrón es muy marcado: <b>un domingo promedia 52,2 víctimas frente a unas 30 de "
            "un martes o miércoles</b> (1,7 veces más), y el sábado es el segundo día más violento. Los festivos "
            "elevan todavía más el promedio: 73,8 en domingos festivos y 41,9 en lunes festivos frente a 35,6 en "
            "lunes normales.", P),
        _figura(RUTA_FIGURAS / "v5_dia_semana_festivo.png", ANCHO_UTIL * 0.86,
                "Figura 5 (V5). Promedio de víctimas por día según el día de la semana y si es festivo."),
        Paragraph("<b>Implicación:</b> sin cambios de política, la cifra seguirá en el mismo nivel. Los planes de "
                  "seguridad deberían reforzar el pie de fuerza y el control de consumo de alcohol en las noches de "
                  "sábado, los domingos y los puentes festivos.", DESTACADO),
    ]


def _seccion_hallazgo_3():
    return [
        PageBreak(),
        Paragraph("Hallazgo 3. Cada territorio y cada sexo tiene un perfil de violencia distinto", H2),
        Paragraph(
            "El <b>sicariato</b> explica el 63 % de las víctimas del país y domina en el Pacífico (73 %) y el Caribe "
            "(71 %), sobre todo en las ciudades. La <b>Orinoquía</b> es la excepción: allí el <b>conflicto armado</b> "
            "causa el 31,4 % de las víctimas, frente a menos del 5 % en las regiones Andina, Pacífica y Caribe. A "
            "nivel municipal, la ruralidad y el peso del conflicto armado están asociados (Spearman ρ = 0,54): de "
            "los 9 municipios donde el conflicto explica más de la mitad de los homicidios (Saravena, Tame, "
            "Arauquita, Tibú...), 8 son mayoritariamente rurales.", P),
        _figura(RUTA_FIGURAS / "v8_rural_vs_conflicto.png", ANCHO_UTIL * 0.9,
                "Figura 6 (V8). Ruralidad frente al peso del conflicto armado en los 209 municipios con 30 o más "
                "víctimas."),
        Paragraph(
            "Las mujeres son el 8 % de las víctimas, pero su perfil es muy diferente: <b>el 21,3 % de ellas muere por "
            "violencia intrafamiliar, frente al 1,2 % de los hombres</b>, y con más frecuencia por arma blanca "
            "(25,3 % frente a 17,1 %) o contundente (13,9 % frente a 4,1 %). En los hombres predominan el sicariato "
            "(64 %) y el arma de fuego (78 %).", P),
        _figura(RUTA_FIGURAS / "v6_perfil_sexo.png", ANCHO_UTIL,
                "Figura 7 (V6). Modalidad y arma según el sexo de la víctima (% dentro de cada sexo)."),
        Paragraph("<b>Implicación:</b> no sirve una única política. Las ciudades requieren control de armas de fuego "
                  "e inteligencia contra el sicariato; Arauca y el Catatumbo requieren presencia estatal frente al "
                  "conflicto armado; y la violencia contra las mujeres requiere rutas de atención de violencia "
                  "intrafamiliar.", DESTACADO),
    ]


def _seccion_cierre():
    limitaciones = [
        "<b>Cobertura parcial del calendario:</b> la fuente solo trae los días 1 a 12 de cada mes (cerca del 40 % de "
        "los días). Las comparaciones relativas son válidas porque la cobertura es igual en todos los periodos, pero "
        "los totales absolutos subestiman la cifra real.",
        "<b>Cifras absolutas y no tasas:</b> la bodega no incluye población, así que una ciudad grande aparece con "
        "más víctimas aunque su riesgo por habitante sea menor.",
        "<b>Calidad del registro policial:</b> la modalidad es «presunta» (preliminar) y el 4 % de las víctimas queda "
        "en «otros / por establecer»; puede haber subregistro en zonas rurales con poca presencia institucional.",
        "<b>Muestras pequeñas:</b> algunos promedios de festivos se basan en 1 a 7 días, y la región Insular tiene "
        "solo 81 víctimas; esas cifras son indicativas.",
        "<b>Análisis descriptivo:</b> las asociaciones encontradas (por ejemplo, ruralidad y conflicto armado) no "
        "implican causalidad.",
    ]
    proximos = [
        "Agregar una dimensión de población (proyecciones del DANE) para calcular <b>tasas por 100.000 habitantes</b> "
        "y comparar municipios de distinto tamaño.",
        "Completar los días 13 a 31 con otra fuente (Medicina Legal o la Fiscalía) o validar la cobertura con la "
        "Policía.",
        "Usar el registro_hash para <b>cargas incrementales</b> mensuales y mantener la bodega actualizada.",
        "En los proyectos 2-4: modelos de pronóstico de la serie mensual y de clasificación del riesgo municipal, "
        "y un tablero interactivo para los tomadores de decisión.",
    ]
    return [
        Paragraph("5. Respuesta a la pregunta de negocio", H1),
        Paragraph(
            "Los recursos de prevención deberían <b>priorizar las 38 ciudades que concentran la mitad de las "
            "víctimas</b> (encabezadas por Bogotá, Cali, Barranquilla, Medellín, Cartagena y Cúcuta), con énfasis en "
            "las noches de fin de semana y los festivos, y con estrategias diferenciadas por territorio: control del "
            "sicariato y las armas de fuego en las ciudades del Pacífico y el Caribe, respuesta al conflicto armado en "
            "Arauca y el Catatumbo, y atención de la violencia intrafamiliar contra las mujeres en todo el país.", P),
        Paragraph("6. Limitaciones", H1),
        _vinetas(limitaciones),
        Paragraph("7. Próximos pasos", H1),
        _vinetas(proximos),
        Spacer(1, 0.3 * cm),
        Paragraph("<b>Reproducibilidad:</b> git clone, pip install -r requirements.txt, copiar .env.example como .env "
                  "con la DATABASE_URL y ejecutar los notebooks de entrega/ en orden (B, C y D) con Restart &amp; Run "
                  "All. Este informe se regenera con <font face='Courier'>python scripts/generar_informe.py</font>.",
                  P),
    ]


def generar_pdf():
    doc = SimpleDocTemplate(str(RUTA_PDF), pagesize=A4, leftMargin=MARGEN, rightMargin=MARGEN, topMargin=1.5 * cm,
                            bottomMargin=MARGEN, title="Informe final - Homicidios en Colombia 2020-2025 - Grupo 1",
                            author="Grupo 1 - Ciencia de Datos")
    historia = (_encabezado() + _seccion_resumen() + _seccion_preguntas() + _seccion_bodega()
                + _seccion_hallazgo_1() + _seccion_hallazgo_2() + _seccion_hallazgo_3() + [PageBreak()]
                + _seccion_cierre())
    doc.build(historia, onFirstPage=_pie_pagina, onLaterPages=_pie_pagina)
    print(f"Generado: {RUTA_PDF}")


if __name__ == "__main__":
    generar_pdf()
