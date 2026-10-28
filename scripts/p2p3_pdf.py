"""Estilos y utilidades comunes para los PDF del Proyecto 2/3 (documentos de fase, informe y presentación).

Las cifras se leen de entrega/resultados_p2p3/, que generan los notebooks; así los documentos no se
desincronizan de los resultados.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

RAIZ = Path(__file__).resolve().parents[1]
ENTREGA = RAIZ / "entrega"
RESULTADOS = ENTREGA / "resultados_p2p3"
FIG_EDA = ENTREGA / "figuras_eda"
FIG_LIMPIEZA = ENTREGA / "figuras_limpieza"
FIG_MODELOS = ENTREGA / "figuras_modelos"

INTEGRANTES = [
    ("Bryan Steven Panesso Avila", "2380701"),
    ("Andrés Felipe Castrillón Martínez", "2380664"),
    ("Javier Andrés Muñoz Tavera", "2380421"),
    ("Juan David Turriago Orozco", "2477182"),
]
MARGEN = 1.8 * cm
ANCHO_UTIL = A4[0] - 2 * MARGEN
AZUL = colors.HexColor("#1F4E79")

_base = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=_base["Heading1"], fontSize=14, textColor=AZUL, spaceBefore=4, spaceAfter=5)
H2 = ParagraphStyle("H2", parent=_base["Heading2"], fontSize=11.5, textColor=AZUL, spaceBefore=6, spaceAfter=3)
P = ParagraphStyle("P", parent=_base["BodyText"], fontSize=9.5, leading=13, spaceAfter=4)
PIE = ParagraphStyle("Pie", parent=P, fontSize=8, leading=10, textColor=colors.HexColor("#555555"),
                     alignment=TA_CENTER, spaceAfter=6)
CELDA = ParagraphStyle("Celda", parent=P, fontSize=8, leading=10, spaceAfter=0)
CELDA_B = ParagraphStyle("CeldaB", parent=CELDA, fontName="Helvetica-Bold")
DESTACADO = ParagraphStyle("Destacado", parent=P, backColor=colors.HexColor("#FFF2CC"),
                           borderColor=colors.HexColor("#E0C060"), borderWidth=0.6, borderPadding=5,
                           spaceBefore=4, spaceAfter=8)


def leer_json(nombre: str) -> dict:
    ruta = RESULTADOS / nombre
    if not ruta.exists():
        raise FileNotFoundError(f"No existe {ruta}. Ejecute antes los notebooks de entrega/ (fases A, B y C).")
    return json.loads(ruta.read_text(encoding="utf-8"))


def leer_csv(nombre: str, **kwargs) -> pd.DataFrame:
    return pd.read_csv(RESULTADOS / nombre, **kwargs)


def num(valor, decimales: int = 0) -> str:
    """Formato colombiano: punto de miles y coma decimal."""
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(valor, decimales: int = 0) -> str:
    return f"{num(100 * valor, decimales)} %"


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


def fecha_hoy() -> str:
    hoy = date.today()
    return f"{MESES[hoy.month - 1]} de {hoy.year}"


def fecha_larga(iso: str) -> str:
    """'2024-11-18' → '18 de noviembre de 2024'."""
    f = date.fromisoformat(iso)
    return f"{f.day} de {MESES[f.month - 1]} de {f.year}"


def tabla(datos, anchos, zebra=True, alinear_derecha_desde=None):
    filas = [[Paragraph(str(c), CELDA_B if i == 0 else CELDA) for c in fila] for i, fila in enumerate(datos)]
    t = Table(filas, colWidths=anchos, repeatRows=1)
    estilo = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFBFBF")),
              ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEBF7")),
              ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if zebra:
        estilo += [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F7F7F7")) for i in range(2, len(datos), 2)]
    t.setStyle(TableStyle(estilo))
    return t


def figura(ruta: Path, ancho: float, pie: str | None = None):
    if not ruta.exists():
        raise FileNotFoundError(f"No existe {ruta}. Ejecute antes el notebook que la genera.")
    w, h = ImageReader(str(ruta)).getSize()
    elementos = [Image(str(ruta), width=ancho, height=ancho * h / w)]
    if pie:
        elementos.append(Paragraph(pie, PIE))
    return KeepTogether(elementos)


def vinetas(textos):
    return ListFlowable([ListItem(Paragraph(t, P), leftIndent=12) for t in textos], bulletType="bullet",
                        start="•", leftIndent=12, bulletFontSize=9)


def encabezado(titulo: str, subtitulo: str):
    tit = ParagraphStyle("Tit", parent=H1, fontSize=17, leading=21, alignment=TA_CENTER, spaceAfter=2)
    sub = ParagraphStyle("Sub", parent=P, fontSize=9.5, alignment=TA_CENTER, textColor=colors.HexColor("#444444"))
    return [Paragraph(titulo, tit),
            Paragraph(f"{subtitulo} · Ciencia de Datos · {fecha_hoy()}", sub),
            Paragraph("<b>Grupo 1:</b> " + " · ".join(f"{n} ({c})" for n, c in INTEGRANTES), sub),
            Spacer(1, 0.25 * cm)]


def documento(ruta: Path, titulo: str, pie_texto: str, historia: list):
    def pie_pagina(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.grey)
        canvas.drawString(MARGEN, 1.0 * cm, pie_texto)
        canvas.drawRightString(A4[0] - MARGEN, 1.0 * cm, f"Página {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(str(ruta), pagesize=A4, leftMargin=MARGEN, rightMargin=MARGEN, topMargin=1.5 * cm,
                            bottomMargin=MARGEN, title=titulo, author="Grupo 1 - Ciencia de Datos")
    doc.build(historia, onFirstPage=pie_pagina, onLaterPages=pie_pagina)
    print(f"Generado: {ruta.relative_to(RAIZ)}")
