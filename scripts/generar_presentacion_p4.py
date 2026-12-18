"""Genera las diapositivas de la presentación oral del Proyecto 4: p4/grupo-1-p4-presentacion.pdf (16:9).

Lee las cifras de p4/resultados/ y las figuras de p4/figuras/ (las produce p4/notebook_final.ipynb).
Uso:  python scripts/generar_presentacion_p4.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Frame, Paragraph, Table, TableStyle

for _n, _a in [("SUI", "segoeui.ttf"), ("SUI-B", "segoeuib.ttf"), ("SUI-I", "segoeuii.ttf"), ("SUI-SB", "seguisb.ttf")]:
    pdfmetrics.registerFont(TTFont(_n, f"C:/Windows/Fonts/{_a}"))
pdfmetrics.registerFontFamily("SUI", normal="SUI", bold="SUI-B", italic="SUI-I", boldItalic="SUI-B")

RAIZ = Path(__file__).resolve().parents[1]
P4 = RAIZ / "p4"
RES, FIG = P4 / "resultados", P4 / "figuras"
SALIDA = P4 / "grupo-1-p4-presentacion.pdf"

ANCHO, ALTO = 33.867 * cm, 19.05 * cm
AZUL, GRIS, OSCURO = colors.HexColor("#1F3B57"), colors.HexColor("#595959"), colors.HexColor("#222222")
ACENTO = colors.HexColor("#B03A2E")
CLARO = colors.HexColor("#F2F2F2")

INTEGRANTES = [("Bryan Steven Panesso Avila", "2380701"), ("Andrés Felipe Castrillón Martínez", "2380664"),
               ("Javier Andrés Muñoz Tavera", "2380421"), ("Juan David Turriago Orozco", "2477182")]
BRYAN, ANDRES, JAVIER, JUAN = "Bryan Panesso", "Andrés Castrillón", "Javier Muñoz", "Juan Turriago"
# Orden de exposición: Juan (1-3), Bryan (4-5), Andrés (6-8), Javier (9-11)
BLOQUE_1, BLOQUE_2, BLOQUE_3, BLOQUE_4 = JUAN, BRYAN, ANDRES, JAVIER

TEXTO = ParagraphStyle("Texto", fontName="SUI", fontSize=17, leading=22.5, textColor=OSCURO, spaceAfter=10,
                       bulletFontSize=17, leftIndent=20, bulletIndent=0)
CHICO = ParagraphStyle("Chico", parent=TEXTO, fontSize=14.5, leading=19, spaceAfter=7, bulletFontSize=14.5)
CELDA = ParagraphStyle("Celda", fontName="SUI", fontSize=13, leading=16, textColor=OSCURO)
CELDA_B = ParagraphStyle("CeldaB", parent=CELDA, fontName="SUI-B", textColor=colors.white)


def llenar(frame, flowables, canvas_, donde):
    pendientes = list(flowables)
    frame.addFromList(pendientes, canvas_)
    if pendientes:
        print(f"AVISO: texto que no cabe en {donde}: {pendientes[0].getPlainText()[:60]}")


def num(v, d=3):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def coma(t):
    return str(t).replace(".", ",")


class Presentacion:
    def __init__(self, ruta):
        self.c = canvas.Canvas(str(ruta), pagesize=(ANCHO, ALTO))
        self.c.setTitle("¿Es un sicariato? - Proyecto 4 - Grupo 1")
        self.c.setAuthor("Grupo 1 - Ciencia de Datos")
        self.numero = 0

    def diapositiva(self, titulo, presenta=None, fase=None):
        if self.numero:
            self.c.showPage()
        self.numero += 1
        c = self.c
        c.setFillColor(AZUL)
        c.rect(0, ALTO - 2.5 * cm, ANCHO, 2.5 * cm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("SUI-B", 26)
        c.drawString(1.5 * cm, ALTO - 1.65 * cm, titulo)
        if fase:
            c.setFont("SUI", 12)
            c.drawRightString(ANCHO - 1.5 * cm, ALTO - 1.35 * cm, f"CRISP-DM · {fase}")
        if presenta:
            c.setFont("SUI-I", 11)
            c.drawRightString(ANCHO - 1.5 * cm, ALTO - 1.95 * cm, f"Presenta: {presenta}")
        c.setFillColor(GRIS)
        c.setFont("SUI", 9)
        c.drawString(1.5 * cm, 0.65 * cm, "Grupo 1 · Proyecto 4 · Clasificación de homicidios en Colombia 2020-2025")
        c.drawRightString(ANCHO - 1.5 * cm, 0.65 * cm, str(self.numero))

    def vinetas(self, textos, x, y_arriba, ancho, alto, estilo=TEXTO):
        parrafos = [Paragraph(t, estilo, bulletText="•") for t in textos]
        llenar(Frame(x, y_arriba - alto, ancho, alto, showBoundary=0, leftPadding=0, rightPadding=0, topPadding=0),
               parrafos, self.c, f"viñetas de la diapositiva {self.numero}")

    def imagen(self, archivo, x, y, ancho_max, alto_max):
        ruta = FIG / archivo
        w, h = ImageReader(str(ruta)).getSize()
        e = min(ancho_max / w, alto_max / h)
        self.c.drawImage(str(ruta), x + (ancho_max - w * e) / 2, y + (alto_max - h * e) / 2, w * e, h * e)

    def cifra(self, x, y, valor, etiqueta, ancho=7 * cm, color=AZUL):
        c = self.c
        c.setFillColor(CLARO)
        c.roundRect(x, y, ancho, 3.0 * cm, 0.25 * cm, stroke=0, fill=1)
        c.setFillColor(color)
        c.setFont("SUI-B", 28)
        c.drawCentredString(x + ancho / 2, y + 1.45 * cm, valor)
        c.setFillColor(GRIS)
        c.setFont("SUI", 11.5)
        c.drawCentredString(x + ancho / 2, y + 0.55 * cm, etiqueta)

    def mensaje(self, texto, y=1.3 * cm, alto=2.2 * cm):
        c = self.c
        c.setFillColor(colors.HexColor("#FBEDEB"))
        c.setStrokeColor(ACENTO)
        c.setLineWidth(1.2)
        c.roundRect(1.5 * cm, y, ANCHO - 3 * cm, alto, 0.2 * cm, stroke=1, fill=1)
        estilo = ParagraphStyle("Msg", parent=TEXTO, fontSize=15, leading=19, leftIndent=0, textColor=OSCURO)
        llenar(Frame(2 * cm, y, ANCHO - 4 * cm, alto, showBoundary=0, topPadding=7), [Paragraph(texto, estilo)], c,
               f"mensaje de la diapositiva {self.numero}")

    def caja(self, x, y, ancho, alto, titulo, cuerpo, relleno=CLARO, borde=AZUL, tam=14):
        c = self.c
        c.setFillColor(relleno)
        c.setStrokeColor(borde)
        c.setLineWidth(1.3)
        c.roundRect(x, y, ancho, alto, 0.2 * cm, stroke=1, fill=1)
        est_t = ParagraphStyle("CT", fontName="SUI-B", fontSize=tam + 2.5, leading=(tam + 2.5) * 1.25, textColor=AZUL,
                               spaceAfter=3)
        est_c = ParagraphStyle("CC", fontName="SUI", fontSize=tam, leading=tam * 1.3, textColor=OSCURO)
        llenar(Frame(x + 0.3 * cm, y + 0.1 * cm, ancho - 0.6 * cm, alto - 0.2 * cm, showBoundary=0, leftPadding=0,
                     rightPadding=0, topPadding=5), [Paragraph(titulo, est_t), Paragraph(cuerpo, est_c)], c,
               f"caja «{titulo}» de la diapositiva {self.numero}")

    def flecha(self, x1, y1, x2, y2):
        c = self.c
        c.setStrokeColor(GRIS)
        c.setFillColor(GRIS)
        c.setLineWidth(2)
        c.line(x1, y1, x2, y2)
        p = c.beginPath()
        if abs(x2 - x1) >= abs(y2 - y1):
            s = 1 if x2 > x1 else -1
            p.moveTo(x2, y2); p.lineTo(x2 - s * 0.35 * cm, y2 + 0.2 * cm); p.lineTo(x2 - s * 0.35 * cm, y2 - 0.2 * cm)
        else:
            s = 1 if y2 > y1 else -1
            p.moveTo(x2, y2); p.lineTo(x2 - 0.2 * cm, y2 - s * 0.35 * cm); p.lineTo(x2 + 0.2 * cm, y2 - s * 0.35 * cm)
        p.close()
        c.drawPath(p, stroke=0, fill=1)

    def tabla(self, datos, x, y_arriba, anchos, resaltar_fila=None):
        filas = [[Paragraph(str(v), CELDA_B if i == 0 else CELDA) for v in fila] for i, fila in enumerate(datos)]
        t = Table(filas, colWidths=anchos)
        estilo = [("BACKGROUND", (0, 0), (-1, 0), AZUL), ("LINEBELOW", (0, 1), (-1, -1), 0.5, colors.HexColor("#BFBFBF")),
                  ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 5),
                  ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
        if resaltar_fila:
            estilo.append(("BACKGROUND", (0, resaltar_fila), (-1, resaltar_fila), colors.HexColor("#E3ECF5")))
        t.setStyle(TableStyle(estilo))
        _, alto = t.wrapOn(self.c, sum(anchos), ALTO)
        t.drawOn(self.c, x, y_arriba - alto)
        return alto

    def guardar(self):
        self.c.save()


# ---------------------------------------------------------------------------------------------------- datos
resumen = json.loads((RES / "resumen_p4.json").read_text(encoding="utf-8"))
tcv = pd.read_csv(RES / "tabla_cv.csv", index_col=0)
ttest = pd.read_csv(RES / "tabla_test.csv", index_col=0)
comp = pd.read_csv(RES / "comparacion_tipo_cv.csv", index_col=0)
eq = pd.read_csv(RES / "equidad_por_grupo.csv", index_col=0)
fpmod = pd.read_csv(RES / "fp_por_modalidad.csv", index_col=0)
conf = pd.read_csv(RES / "error_por_confianza.csv", index_col=0)
gb = ttest.loc["Gradient Boosting"]
MODELOS = ["Regresión logística", "Random Forest", "Gradient Boosting"]

s = Presentacion(SALIDA)
c = s.c

# 1. Portada -----
s.numero = 1
c.setFillColor(AZUL)
c.rect(0, 0, ANCHO, ALTO, stroke=0, fill=1)
c.setFillColor(colors.white)
c.setFont("SUI-B", 42)
c.drawCentredString(ANCHO / 2, ALTO - 6.0 * cm, "¿Es un sicariato?")
c.setFont("SUI", 22)
c.drawCentredString(ANCHO / 2, ALTO - 7.7 * cm, "Clasificación de homicidios en Colombia (2020-2025) con CRISP-DM,")
c.drawCentredString(ANCHO / 2, ALTO - 8.7 * cm, "validación cruzada, búsqueda en grilla y análisis de equidad")
c.setFont("SUI", 14)
c.drawCentredString(ANCHO / 2, ALTO - 10.2 * cm, "Proyecto 4 · Ciencia de Datos · Dataset: homicidios de la Policía "
                                                 "Nacional (datos.gov.co), 80.181 registros")
c.setFont("SUI-B", 14)
c.drawCentredString(ANCHO / 2, 5.4 * cm, "Grupo 1")
c.setFont("SUI", 13)
for i, (nombre, codigo) in enumerate(INTEGRANTES):
    c.drawCentredString(ANCHO / 2, 4.5 * cm - i * 0.65 * cm, f"{nombre} ({codigo})")
c.setFont("SUI", 11)
c.drawCentredString(ANCHO / 2, 1.0 * cm, "Diciembre de 2026")

# 2. Problema -----
s.diapositiva("El problema y la pregunta de investigación", BLOQUE_1, "Business Understanding")
s.vinetas([
    "El <b>sicariato</b> (homicidio por encargo) es la modalidad más frecuente: <b>65 %</b> de los homicidios con "
    "modalidad conocida.",
    "La modalidad se establece durante la investigación: <b>3.170 hechos</b> siguen «por establecer».",
    "Saber si un caso es sicariato define qué unidad investiga y qué recursos se asignan.",
    "Sirve a unidades de investigación criminal y analistas de seguridad para <b>priorizar la cola de casos</b>.",
], 1.5 * cm, ALTO - 3.6 * cm, 18 * cm, 11 * cm)
s.caja(20.5 * cm, 4.6 * cm, 11.9 * cm, 10.9 * cm, "Pregunta de investigación",
       "Con lo que se sabe al <b>registrar</b> un homicidio (dónde, cuándo, contra quién, con qué arma y el contexto "
       "reciente del municipio), <b>¿se puede estimar si es un sicariato?</b><br/><br/>¿Y el modelo funciona "
       "<b>igual de bien</b> para todos los grupos de víctimas y territorios?", relleno=colors.HexColor("#E3ECF5"), tam=17)
s.mensaje("<b>Tarea:</b> clasificación binaria (sicariato sí / no). <b>Éxito:</b> superar con claridad la regla "
          "trivial «siempre sicariato» (ROC-AUC = 0,5) sin brechas grandes entre grupos.")

# 3. Datos + EDA -----
s.diapositiva("Los datos: qué predice el sicariato", BLOQUE_1, "Data Understanding")
for i, (v, e) in enumerate([("80.181", "registros 2020-2025"), ("77.011", "con modalidad conocida"),
                            ("1.037", "municipios, 33 departamentos"), ("16", "variables de entrada")]):
    s.cifra(1.5 * cm + i * 7.85 * cm, ALTO - 6.0 * cm, v, e, ancho=7.35 * cm)
s.imagen("eda1_sicariato_arma_region.png", 1.2 * cm, 3.3 * cm, 20.5 * cm, 9.1 * cm)
s.vinetas([
    "<b>Arma de fuego:</b> 83 % son sicariato; con arma blanca, 5 %.",
    "<b>Territorio:</b> 75 % en el Pacífico, 41 % en la Orinoquía.",
    "Los conteos del municipio son muy asimétricos (log + RobustScaler).",
    "El 14 % de las filas son <b>víctimas repetidas</b> de un mismo hecho.",
], 22.2 * cm, ALTO - 6.9 * cm, 10.3 * cm, 9 * cm, CHICO)
s.mensaje("Objetivo desbalanceado: <b>65 % sicariato / 35 % otras modalidades</b> → no basta con la exactitud.",
          y=1.3 * cm, alto=1.5 * cm)

# 4. Preparación en Pipeline -----
s.diapositiva("Preparación de datos dentro de un Pipeline", BLOQUE_2, "Data Preparation")
y0 = ALTO - 7.6 * cm
ramas = [("Nominales", "zona, sexo, arma, departamento<br/><b>moda → One-Hot</b>"),
         ("Conteos", "4 conteos del municipio<br/><b>mediana + indicador → log1p → RobustScaler</b>"),
         ("Ordinales", "año, nivel de violencia<br/><b>StandardScaler</b>"),
         ("Calendario", "seno/coseno de mes y día, festivo<br/><b>sin cambios</b>")]
s.caja(1.5 * cm, y0 - 0.6 * cm, 5.2 * cm, 5.0 * cm, "Datos crudos", "16 columnas<br/>faltantes reales<br/>outliers", tam=15)
for i, (t, d) in enumerate(ramas):
    x = 8.2 * cm + i * 6.0 * cm
    s.caja(x, y0 - 0.6 * cm, 5.6 * cm, 5.0 * cm, t, d, tam=13.5)
s.flecha(6.7 * cm, y0 + 1.9 * cm, 8.2 * cm, y0 + 1.9 * cm)
c.setFillColor(GRIS)
c.setFont("SUI-I", 12)
c.drawCentredString(20 * cm, y0 + 4.75 * cm, "ColumnTransformer: cada rama se ajusta solo con los datos de entrenamiento")
for i in range(4):
    s.flecha(8.2 * cm + i * 6.0 * cm + 2.8 * cm, y0 - 0.6 * cm, 19.9 * cm, y0 - 1.9 * cm)
s.caja(14.5 * cm, y0 - 4.3 * cm, 10.8 * cm, 2.4 * cm, "55 columnas → modelo",
       "Logística · Random Forest · Gradient Boosting", relleno=colors.HexColor("#E3ECF5"), tam=14)
s.vinetas([
    "Los rellenos que el P2/3 hacía <b>antes</b> de modelar ahora ocurren <b>dentro</b> del Pipeline: la mediana se "
    "calcula en cada fold solo con su parte de entrenamiento.",
    "No se eliminan outliers: son municipios reales con violencia excepcional.",
], 1.5 * cm, 4.6 * cm, ANCHO - 3 * cm, 3.6 * cm, CHICO)

# 5. Diseño de evaluación -----
s.diapositiva("Evaluación rigurosa: CV estratificada K = 5 y GridSearchCV", BLOQUE_2, "Modeling")
# Línea de tiempo
x0, x1, yt = 1.5 * cm, ANCHO - 1.5 * cm, ALTO - 4.6 * cm
xc = x0 + 0.8 * (x1 - x0)
c.setFillColor(colors.HexColor("#E3ECF5")); c.rect(x0, yt, xc - x0, 1.1 * cm, stroke=0, fill=1)
c.setFillColor(AZUL); c.rect(xc, yt, x1 - xc, 1.1 * cm, stroke=0, fill=1)
c.setFont("SUI-B", 13)
c.setFillColor(AZUL); c.drawCentredString((x0 + xc) / 2, yt + 0.38 * cm,
                                          "Entrenamiento: 61.608 casos (ene-2020 a 17-nov-2024) → CV + GridSearch")
c.setFillColor(colors.white); c.drawCentredString((xc + x1) / 2, yt + 0.38 * cm, "Test: 15.403 (último año)")
# Pliegues
yf = yt - 1.0 * cm
c.setFont("SUI", 11)
for k in range(5):
    y = yf - k * 0.62 * cm
    c.setFillColor(GRIS); c.drawRightString(x0 + 1.6 * cm, y + 0.12 * cm, f"Fold {k + 1}")
    ancho_f = (xc - x0 - 2.0 * cm) / 5
    for j in range(5):
        c.setFillColor(ACENTO if j == k else colors.HexColor("#C9D6E3"))
        c.rect(x0 + 2.0 * cm + j * ancho_f, y, ancho_f - 0.08 * cm, 0.45 * cm, stroke=0, fill=1)
c.setFillColor(ACENTO); c.rect(xc + 0.4 * cm, yf - 1.0 * cm, 0.5 * cm, 0.45 * cm, stroke=0, fill=1)
c.setFillColor(OSCURO); c.setFont("SUI", 11)
c.drawString(xc + 1.1 * cm, yf - 0.9 * cm, "= fold de validación")
c.drawString(xc + 0.4 * cm, yf - 1.6 * cm, "estratificado: 64,9 % sicariato en cada uno")
c.drawString(xc + 0.4 * cm, yf - 2.2 * cm, "agrupado: 46.375 grupos municipio-día")
s.vinetas([
    "<b>StratifiedGroupKFold(5)</b>: las víctimas de un mismo hecho nunca quedan repartidas entre entrenamiento y "
    "validación. Sin agrupar, el ROC-AUC de Random Forest se infla <b>0,9 puntos</b>.",
    "<b>GridSearchCV</b> en los 3 modelos: <b>46 combinaciones × 5 folds = 230 ajustes</b>, métrica ROC-AUC, "
    "<i>random_state=42</i>.",
    "El <b>test temporal</b> se usa una sola vez, al final: imita predecir casos futuros.",
], 1.5 * cm, 9.0 * cm, 18.2 * cm, 7.5 * cm, CHICO)
s.tabla([["Modelo", "Grilla", "Elegido"],
         ["Logística", "C: 0,01-100 · class_weight", "C = 10, balanced"],
         ["Random Forest", "profundidad · hoja · max_features", "sin límite, hoja 5, sqrt"],
         ["Gradient Boosting", "tasa · iteraciones · hojas · hoja mín.", "0,1 · 400 · 15 · 20"]],
        20.4 * cm, 9.1 * cm, [3.5 * cm, 4.6 * cm, 4.0 * cm])

# 6. Resultados -----
s.diapositiva("Resultados: validación cruzada y test temporal", BLOQUE_3, "Evaluation")
filas = [["Modelo", "ROC-AUC (CV)", "F1 (CV)", "Exactitud bal. (CV)", "ROC-AUC test", "F1 test"]]
for m in MODELOS:
    filas.append([m, coma(tcv.loc[m, "ROC-AUC"]), coma(tcv.loc[m, "F1"]), coma(tcv.loc[m, "Balanced acc."]),
                  num(ttest.loc[m, "roc_auc"]), num(ttest.loc[m, "f1"])])
filas.append(["Regla trivial", "0,500", coma(tcv.loc["Referencia (siempre sicariato)", "F1"]), "0,500", "0,500",
              num(ttest.loc["Referencia (siempre sicariato)", "f1"])])
s.tabla(filas, 1.5 * cm, ALTO - 3.4 * cm, [6.4 * cm, 5.0 * cm, 4.6 * cm, 5.4 * cm, 4.3 * cm, 3.9 * cm], resaltar_fila=3)
s.vinetas([
    "Los dos ensambles superan a la logística en 1,2-1,6 puntos de ROC-AUC: hay interacciones (arma × "
    "departamento) que un modelo lineal no capta.",
    "Desviaciones pequeñas entre folds (± 0,003): resultados estables.",
    "En casos futuros el orden se mantiene; el AUC cae 1-2 puntos por ser un periodo no visto.",
], 1.5 * cm, 9.6 * cm, ANCHO - 3 * cm, 6 * cm, CHICO)
s.mensaje(f"<b>Media ± desviación de 5 folds</b> (no un solo split). Mejor modelo: <b>Gradient Boosting</b>, ROC-AUC "
          f"{coma(tcv.loc['Gradient Boosting', 'ROC-AUC'])} en CV y {num(gb['roc_auc'])} en el test.")

# 7. Modelo final -----
s.diapositiva("¿Por qué Gradient Boosting? (no solo por la métrica)", BLOQUE_3, "Evaluation")
s.imagen("r3_roc_calibracion.png", 1.0 * cm, 2.0 * cm, 19.5 * cm, 13.6 * cm)
s.vinetas([
    "<b>Mejor ROC-AUC</b> en CV y en el test, y mejor detección de la clase «otra modalidad».",
    "<b>Memoriza menos</b> que Random Forest: brecha train-CV de 0,031 frente a 0,063.",
    "<b>Calibrado:</b> una probabilidad de 0,8 corresponde a ~80 % de sicariatos reales.",
    "<b>Rápido:</b> entrena en ~1,5 s y puntúa 15.403 casos en 0,05 s.",
    "La logística (2,2 puntos menos) queda como <b>modelo explicativo</b>: odds ratio del arma de fuego = 42.",
], 21.0 * cm, ALTO - 3.6 * cm, 11.4 * cm, 14 * cm, CHICO)

# 8. Errores -----
s.diapositiva("¿Dónde se equivoca el modelo?", BLOQUE_3, "Evaluation")
s.imagen("r5_analisis_errores.png", 1.0 * cm, 1.4 * cm, 19.5 * cm, 15.4 * cm)
s.vinetas([
    f"<b>{num(gb['FP'], 0)} falsos positivos</b> frente a <b>{num(gb['FN'], 0)} falsos negativos</b>.",
    f"Todos los falsos positivos tienen <b>arma de fuego</b>: delincuencia común "
    f"({fpmod.loc['DELINCUENCIA COMUN', 'tasa_falso_positivo']:.0%}) y conflicto armado "
    f"({fpmod.loc['CONFLICTO ARMADO', 'tasa_falso_positivo']:.0%}) se confunden con sicariato.".replace("%", " %"),
    "La mitad de los falsos negativos son sicariatos <b>sin</b> arma de fuego: el modelo nunca los detecta.",
    f"<b>Semáforo:</b> error del {conf.iloc[0]['tasa_error']:.0%} en casos dudosos y del "
    f"{conf.iloc[-1]['tasa_error']:.0%} en los de alta confianza (58 % del test).".replace("%", " %"),
    "Sin deterioro mes a mes en el test.",
], 21.0 * cm, ALTO - 3.6 * cm, 11.4 * cm, 14 * cm, CHICO)

# 9. Sesgo -----
s.diapositiva("Análisis de sesgo y equidad", BLOQUE_4, "Evaluation")
s.imagen("r6_equidad_grupos.png", 1.0 * cm, 5.1 * cm, ANCHO - 2 * cm, 11.3 * cm)
g = lambda grupo, col: eq.loc[grupo, col]
s.caja(1.5 * cm, 1.2 * cm, 9.6 * cm, 3.8 * cm, "Sexo: sin sesgo",
       f"Calibrado en ambos grupos; AUC mujeres {num(g('FEMENINO', 'ROC-AUC'), 2)} vs. hombres "
       f"{num(g('MASCULINO', 'ROC-AUC'), 2)}.", tam=14)
s.caja(11.6 * cm, 1.2 * cm, 9.6 * cm, 3.8 * cm, "Zona rural: peor desempeño",
       f"AUC {num(g('RURAL', 'ROC-AUC'), 2)} vs. {num(g('URBANA', 'ROC-AUC'), 2)} urbana; IC 95 % no se solapan.", tam=14)
s.caja(21.7 * cm, 1.2 * cm, 10.7 * cm, 3.8 * cm, "Hallazgo clave: el territorio",
       f"Falsas alarmas: Pacífico {num(g('PACIFICA', 'FPR'), 2)} y Caribe {num(g('CARIBE', 'FPR'), 2)} vs. Andina "
       f"{num(g('ANDINA', 'FPR'), 2)}. En municipios de violencia baja, recall {num(g('BAJO', 'TPR (recall)'), 2)}.",
       relleno=colors.HexColor("#FBEDEB"), borde=ACENTO, tam=14)

# 10. Conclusiones -----
s.diapositiva("Conclusiones y trabajo futuro", BLOQUE_4, "Deployment")
s.caja(1.5 * cm, 9.0 * cm, 15.0 * cm, 7.2 * cm, "Hallazgos",
       "1. <b>Sí se puede anticipar el sicariato</b>: ROC-AUC ~0,9 en CV y en casos futuros, bien calibrado.<br/><br/>"
       "2. <b>El rigor cambia las conclusiones</b>: sin agrupar por hecho, la CV sobreestima a los modelos flexibles.<br/><br/>"
       "3. <b>Equitativo por sexo, no por territorio</b>: el modelo traslada a cada caso la prevalencia de su región.",
       tam=15)
s.caja(17.4 * cm, 9.0 * cm, 15.0 * cm, 7.2 * cm, "Limitaciones",
       "• El registro no trae móvil, número de agresores ni antecedentes: techo de desempeño.<br/>"
       "• La etiqueta es la modalidad <i>presunta</i>.<br/>"
       "• Sin edad ni estrato: equidad evaluada con 4 atributos.<br/>"
       "• Un solo periodo de test.", tam=15)
s.caja(1.5 * cm, 1.4 * cm, ANCHO - 3 * cm, 6.9 * cm, "Trabajo futuro y despliegue",
       "• Agregar variables socioeconómicas (DANE) y de presencia de grupos armados; explicar casos con SHAP.<br/>"
       "• Validación temporal deslizante y umbrales o calibración por región para cerrar brechas de falsas alarmas.<br/>"
       "• <b>Producción:</b> Pipeline serializado con joblib → servicio que puntúa a diario los casos «por establecer» "
       "con probabilidad y confianza; reentrenar cada trimestre y <b>monitorear recall y FPR por región y zona</b>.",
       relleno=colors.HexColor("#E3ECF5"), tam=15)

# 11. Preguntas -----
s.c.showPage()
s.numero += 1
c.setFillColor(AZUL)
c.rect(0, 0, ANCHO, ALTO, stroke=0, fill=1)
c.setFillColor(colors.white)
c.setFont("SUI-B", 46)
c.drawCentredString(ANCHO / 2, ALTO / 2 + 1.2 * cm, "¿Preguntas?")
c.setFont("SUI", 16)
c.drawCentredString(ANCHO / 2, ALTO / 2 - 0.6 * cm, "Código reproducible: notebook_final.ipynb (Pipeline + CV + "
                                                    "GridSearchCV) · grupo-1-p4-codigo.zip")
c.setFont("SUI", 13)
c.drawCentredString(ANCHO / 2, 2.5 * cm, " · ".join(n for n, _ in INTEGRANTES))

s.guardar()
print(f"Generado: {SALIDA.relative_to(RAIZ)} | diapositivas: {s.numero}")
