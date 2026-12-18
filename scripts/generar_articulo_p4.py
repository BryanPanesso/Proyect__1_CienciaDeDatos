"""Genera el artículo académico del Proyecto 4 (p4/grupo-1-p4-articulo.pdf).

Las tablas se leen de p4/resultados/ y las figuras de p4/figuras/, que produce p4/notebook_final.ipynb.
Uso:  python scripts/generar_articulo_p4.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

RAIZ = Path(__file__).resolve().parents[1]
P4 = RAIZ / "p4"
RES, FIG = P4 / "resultados", P4 / "figuras"
SALIDA = P4 / "grupo-1-p4-articulo.pdf"

# ---------------------------------------------------------------------------------------------------- tipografía
FUENTES = Path("C:/Windows/Fonts")
try:
    for nombre, archivo in [("TNR", "times.ttf"), ("TNR-B", "timesbd.ttf"), ("TNR-I", "timesi.ttf"),
                            ("TNR-BI", "timesbi.ttf"), ("Mono", "consola.ttf")]:
        pdfmetrics.registerFont(TTFont(nombre, str(FUENTES / archivo)))
    pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-B", italic="TNR-I", boldItalic="TNR-BI")
    SERIF, SERIF_B, SERIF_I, MONO = "TNR", "TNR-B", "TNR-I", "Mono"
except Exception:  # sin fuentes de Windows: tipografías estándar de PDF
    SERIF, SERIF_B, SERIF_I, MONO = "Times-Roman", "Times-Bold", "Times-Italic", "Courier"

MARGEN = 2.0 * cm
ANCHO = A4[0] - 2 * MARGEN
GRIS = colors.HexColor("#444444")

TITULO = ParagraphStyle("Titulo", fontName=SERIF_B, fontSize=16.5, leading=20, alignment=TA_CENTER, spaceAfter=6)
AUTORES = ParagraphStyle("Autores", fontName=SERIF, fontSize=10.5, leading=13, alignment=TA_CENTER)
AFIL = ParagraphStyle("Afil", fontName=SERIF_I, fontSize=9.5, leading=12, alignment=TA_CENTER, textColor=GRIS,
                      spaceAfter=8)
RESUMEN = ParagraphStyle("Resumen", fontName=SERIF, fontSize=9.6, leading=12.2, alignment=TA_JUSTIFY,
                         leftIndent=0.8 * cm, rightIndent=0.8 * cm, spaceAfter=4)
H1 = ParagraphStyle("H1", fontName=SERIF_B, fontSize=12, leading=15, spaceBefore=9, spaceAfter=4, keepWithNext=1)
H2 = ParagraphStyle("H2", fontName=SERIF_B, fontSize=10.5, leading=13, spaceBefore=6, spaceAfter=2, keepWithNext=1)
P = ParagraphStyle("P", fontName=SERIF, fontSize=10.3, leading=13.1, alignment=TA_JUSTIFY, spaceAfter=5,
                   firstLineIndent=0.45 * cm)
P0 = ParagraphStyle("P0", parent=P, firstLineIndent=0)
VINETA = ParagraphStyle("Vineta", parent=P, firstLineIndent=0, leftIndent=0.55 * cm, bulletIndent=0.15 * cm,
                        spaceAfter=2.5)
PIE = ParagraphStyle("Pie", fontName=SERIF, fontSize=8.8, leading=10.8, alignment=TA_JUSTIFY, textColor=GRIS,
                     spaceBefore=2, spaceAfter=8)
CAP_TABLA = ParagraphStyle("CapTabla", parent=PIE, alignment=TA_CENTER, spaceBefore=4, spaceAfter=3)
CELDA = ParagraphStyle("Celda", fontName=SERIF, fontSize=8.6, leading=10.2, alignment=TA_LEFT)
CELDA_B = ParagraphStyle("CeldaB", parent=CELDA, fontName=SERIF_B)
CODIGO = ParagraphStyle("Codigo", fontName=MONO, fontSize=7.6, leading=9.4, leftIndent=0.3 * cm,
                        backColor=colors.HexColor("#F2F2F2"), borderPadding=4, spaceBefore=3, spaceAfter=8)
REF = ParagraphStyle("Ref", fontName=SERIF, fontSize=9.2, leading=11.4, alignment=TA_JUSTIFY, leftIndent=0.6 * cm,
                     firstLineIndent=-0.6 * cm, spaceAfter=2.5)


# ---------------------------------------------------------------------------------------------------- utilidades
def num(v, d=3):
    texto = f"{v:,.{d}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(v, d=1):
    return f"{num(100 * v, d)} %"


def coma(texto):
    """'0.894 ± 0.004' → '0,894 ± 0,004'."""
    return str(texto).replace(".", ",")


def ic(texto):
    """'[0.927, 0.963]' → '[0,927; 0,963]'."""
    return coma(str(texto).replace(", ", "; "))


def leer(nombre, **kw):
    return pd.read_csv(RES / nombre, **kw)


def p(texto, estilo=P):
    return Paragraph(texto, estilo)


def vinetas(textos):
    return [Paragraph(t, VINETA, bulletText="•") for t in textos]


CONT = {"fig": 0, "tab": 0}


def figura(archivo, ancho_rel, pie):
    CONT["fig"] += 1
    ruta = FIG / archivo
    w, h = ImageReader(str(ruta)).getSize()
    ancho = ANCHO * ancho_rel
    return KeepTogether([Image(str(ruta), width=ancho, height=ancho * h / w),
                         Paragraph(f"<b>Fig. {CONT['fig']}.</b> {pie}", PIE)])


def tabla(titulo, datos, anchos, alinear_derecha=()):
    CONT["tab"] += 1
    filas = [[Paragraph(str(c), CELDA_B if i == 0 else CELDA) for c in fila] for i, fila in enumerate(datos)]
    t = Table(filas, colWidths=[ANCHO * a for a in anchos], repeatRows=1)
    estilo = [("LINEABOVE", (0, 0), (-1, 0), 0.9, colors.black), ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
              ("LINEBELOW", (0, -1), (-1, -1), 0.9, colors.black), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("TOPPADDING", (0, 0), (-1, -1), 1.8), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.8),
              ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    t.setStyle(TableStyle(estilo))
    return KeepTogether([Paragraph(f"<b>Tabla {CONT['tab']}.</b> {titulo}", CAP_TABLA), t, Spacer(1, 0.25 * cm)])


# ---------------------------------------------------------------------------------------------------- datos
resumen = json.loads((RES / "resumen_p4.json").read_text(encoding="utf-8"))
tcv = leer("tabla_cv.csv", index_col=0)
ttest = leer("tabla_test.csv", index_col=0)
comp = leer("comparacion_tipo_cv.csv", index_col=0)
grilla = leer("grilla_hiperparametros.csv", keep_default_na=False)
crit = leer("criterios_seleccion.csv", index_col=0)
imp = leer("importancia_permutacion.csv", index_col=0).sort_values("caida_auc", ascending=False)
fpmod = leer("fp_por_modalidad.csv", index_col=0)
conf = leer("error_por_confianza.csv", index_col=0)
eq = leer("equidad_por_grupo.csv", index_col=0)
brechas = leer("brechas_equidad.csv", index_col=0)

MODELOS = ["Regresión logística", "Random Forest", "Gradient Boosting"]
FINAL = resumen["modelo_final"]
gb, rf, lr, ref = ttest.loc["Gradient Boosting"], ttest.loc["Random Forest"], ttest.loc["Regresión logística"], \
    ttest.loc["Referencia (siempre sicariato)"]
cv_auc = resumen["cv_auc"]
n_train, n_test = resumen["train"], resumen["n_test"]
comb = resumen["combinaciones_grid"]
t_grid = resumen["tiempo_grid_s"]


def g(grupo, col):
    return eq.loc[grupo, col]


# ---------------------------------------------------------------------------------------------------- texto
historia = []

historia += [
    p("¿Es un sicariato? Clasificación de homicidios en Colombia (2020-2025) con validación cruzada agrupada, "
      "búsqueda en grilla y análisis de equidad", TITULO),
    p("Bryan Steven Panesso Avila (2380701) · Andrés Felipe Castrillón Martínez (2380664) · "
      "Javier Andrés Muñoz Tavera (2380421) · Juan David Turriago Orozco (2477182)", AUTORES),
    p("Grupo 1 · Ciencia de Datos · Proyecto 4 · Diciembre de 2026", AFIL),
]

ABSTRACT = (
    f"<b>Resumen.</b> En Colombia, dos de cada tres homicidios con modalidad conocida son sicariatos, y miles de "
    f"casos se registran sin modalidad establecida. Este trabajo evalúa si, con la información disponible al "
    f"registrar el hecho, puede estimarse la probabilidad de que un homicidio sea un sicariato. Se usa el registro oficial de la Policía Nacional publicado en datos.gov.co (80.181 registros de "
    f"2020 a 2025, {num(resumen['registros_supervisados'], 0)} con modalidad conocida) con la metodología "
    f"CRISP-DM. El preprocesamiento se encapsula en un <i>Pipeline</i> de scikit-learn; los hiperparámetros de "
    f"una regresión logística, un Random Forest y un Gradient Boosting se eligen con <i>GridSearchCV</i> y validación "
    f"cruzada estratificada de cinco pliegues, agrupada por municipio-día para evitar fugas por víctimas del mismo "
    f"hecho, y el modelo final se evalúa en un periodo de prueba posterior (noviembre de 2024 a diciembre de 2025). "
    f"Gradient Boosting obtiene el mejor desempeño: ROC-AUC de {coma(tcv.loc['Gradient Boosting', 'ROC-AUC'])} en "
    f"validación cruzada y de {num(gb['roc_auc'])} en el periodo futuro, con F1 de {num(gb['f1'])}, frente a 0,5 de la "
    f"regla trivial. El arma de fuego y el departamento dominan las predicciones. El análisis de equidad muestra que el modelo está "
    f"calibrado por sexo de la víctima, pero su desempeño depende del territorio: discrimina peor en zonas rurales, "
    f"duplica las falsas alarmas en el Pacífico y el Caribe y pierde sensibilidad en municipios de baja violencia. "
    f"Se concluye que el modelo es útil para priorizar la investigación, siempre que se monitoreen sus métricas por "
    f"territorio."
)
historia += [p(ABSTRACT, RESUMEN),
             p("<b>Palabras clave:</b> sicariato, homicidios, CRISP-DM, Gradient Boosting, validación cruzada, "
               "GridSearchCV, equidad algorítmica.", RESUMEN), Spacer(1, 0.15 * cm)]

# ---------------------------------------------------------------------------------------------------- 1
historia += [p("1. Introducción (Business Understanding)", H1)]
historia += [
    p("El homicidio es el delito de mayor impacto social en Colombia y su modalidad más frecuente es el sicariato, "
      "es decir, el asesinato por encargo, generalmente con arma de fuego y asociado a economías ilegales y a "
      "disputas entre estructuras criminales. Distinguir un sicariato de una riña, de un atraco o de un ataque de un "
      "grupo armado determina qué unidad investiga, qué hipótesis se priorizan y qué recursos se asignan. Sin "
      "embargo, la modalidad se establece durante la investigación y, al cierre del periodo analizado, más de 3.000 "
      "hechos seguían registrados como «por establecer»."),
    p("La pregunta de investigación es la siguiente: <i>con la información disponible al registrar un homicidio "
      "(lugar, fecha, características de la víctima, arma y contexto reciente del municipio), ¿se puede estimar si "
      "el hecho corresponde a un sicariato, y el modelo resultante funciona igual de bien para todos los grupos de "
      "víctimas y territorios?</i> El análisis sirve a las unidades de investigación criminal y a los analistas de "
      "seguridad territorial, que necesitan ordenar la cola de casos pendientes, y a quienes evalúan si una "
      "herramienta de este tipo puede usarse sin reproducir sesgos territoriales o de género."),
    p("Los datos provienen del registro oficial de homicidios de la Policía Nacional de Colombia, publicado en el "
      "portal de datos abiertos datos.gov.co [9]: 80.181 registros (80.321 víctimas) de 1.037 municipios entre el "
      "1 de enero de 2020 y el 31 de diciembre de 2025. Es el mismo conjunto de datos usado en los proyectos "
      "anteriores del curso, en los que se construyó una bodega de datos (P1) y se limpiaron los datos y se "
      "entrenaron los primeros modelos (P2/3). Este artículo integra ese trabajo bajo la metodología CRISP-DM [2] y "
      "aporta tres elementos: (i) un <i>Pipeline</i> que encapsula todo el preprocesamiento, (ii) una evaluación "
      "con validación cruzada agrupada y búsqueda en grilla, y (iii) un análisis de errores y de equidad del modelo "
      "final."),
]

# ---------------------------------------------------------------------------------------------------- 2
historia += [p("2. Datos (Data Understanding)", H1)]
historia += [
    p(f"Cada registro corresponde a un hecho con una o más víctimas (el 99,8 % tiene una sola) y contiene la fecha, "
      f"el departamento y el municipio, la zona (urbana o rural), el sexo de la víctima, el arma o medio empleado, la "
      f"modalidad presunta y la tipificación del delito. La variable objetivo, <i>es_sicariato</i>, vale 1 cuando la "
      f"modalidad es sicariato. Se excluyen del modelo los {num(resumen['registros_totales'] - resumen['registros_supervisados'], 0)} "
      f"registros con modalidad «por establecer», de modo que el conjunto supervisado tiene "
      f"{num(resumen['registros_supervisados'], 0)} registros, con un 65,4 % de sicariatos: un desbalance moderado "
      f"que no exige remuestreo, pero sí métricas distintas de la exactitud. La modalidad y la tipificación no se "
      f"usan como predictores, porque el objetivo se deriva de ellas."),
    p("A partir de la fecha y del municipio se construyeron en P2/3 variables de contexto: víctimas del municipio el "
      "mismo día, días desde el homicidio anterior en el municipio, víctimas en los 30 días previos, historial "
      "acumulado del municipio y su nivel de violencia (bajo, medio, alto o muy alto), además de variables de "
      "calendario (año, mes y día de la semana codificados con seno y coseno, fin de semana y festivo). El historial "
      "y el nivel de violencia se calcularon <b>solo con el periodo de entrenamiento</b>, para no usar información "
      "del futuro. El modelo recibe así 16 variables de entrada (Tabla 1)."),
    p("El análisis exploratorio arroja tres hallazgos relevantes para el modelado. Primero, el arma es la variable más "
      "asociada con el objetivo: el 83 % de los homicidios con arma de fuego son sicariatos, frente a menos del 6 % "
      "con arma blanca o contundente y ninguno con explosivos (Fig. 1, izquierda); su correlación de Spearman con el "
      "objetivo es de 0,68, mientras que ninguna de las demás variables numéricas o binarias supera 0,10 en valor "
      "absoluto. Segundo, el territorio "
      "importa: el sicariato supera el 73 % en el Pacífico y el Caribe y no llega al 42 % en la Orinoquía, donde "
      "pesa más el conflicto armado (Fig. 1, derecha). Tercero, los cuatro conteos del municipio son muy asimétricos "
      "(asimetría de 1,7 a 9,1) y están correlacionados entre sí (ρ = 0,93 entre las víctimas de 30 días y el "
      "historial), aunque individualmente casi no se correlacionan con el objetivo, lo que sugiere que su aporte "
      "se da mediante interacciones con el territorio y el arma, y justifica probar modelos no lineales."),
]
historia += [figura("eda1_sicariato_arma_region.png", 0.84,
                    "Proporción de homicidios clasificados como sicariato según la categoría de arma (izquierda) y "
                    "la región (derecha), con el número de casos; la línea discontinua marca el promedio nacional "
                    "(65,4 %). Fuente: elaboración propia con datos de la Policía Nacional.")]
historia += [
    p("La serie mensual (Fig. 2) muestra entre 600 y 1.300 víctimas por mes con modalidad conocida (el mínimo, en "
      "abril de 2020, coincide con el confinamiento) y una proporción de sicariato estable, entre el 56 % y el 71 %, con un leve aumento a partir de 2023. Esta estabilidad permite "
      "reservar el último año como periodo de prueba sin un cambio estructural evidente, aunque el periodo de prueba "
      "tiene algo más de sicariatos (67,3 %) que el de entrenamiento (64,9 %)."),
]
historia += [figura("eda2_evolucion_mensual.png", 0.84,
                    "Víctimas mensuales con modalidad conocida (barras, eje izquierdo) y porcentaje de sicariato "
                    "(línea, eje derecho). La línea vertical marca el inicio del periodo de prueba temporal "
                    "(18 de noviembre de 2024).")]

# ---------------------------------------------------------------------------------------------------- 3
historia += [p("3. Metodología (Data Preparation y Modeling)", H1), p("3.1 Preparación de los datos", H2)]
historia += [
    p("<b>Limpieza (heredada de P2/3).</b> Se repararon los textos de 3.234 registros con errores de codificación (por ejemplo, "
      "«NARIÃ‘O» por «NARIÑO»), se normalizaron mayúsculas y tildes, se unificaron 20 municipios con dos nombres "
      "para el mismo código y se agruparon las modalidades detalladas en siete categorías y las armas en cuatro."
      " Se conservaron los 11.262 registros duplicados exactos, porque corresponden a víctimas distintas de "
      "un mismo hecho y no a errores de carga; esa decisión obliga, como se verá, a cuidar la validación."),
    p("<b>Valores faltantes.</b> Hay tres tipos: el sexo (2 registros), los días desde el homicidio anterior (1.064 "
      "en el conjunto supervisado, cuando es el primer homicidio registrado del municipio) y las víctimas de los 30 "
      "días previos (986, en los primeros días de la serie). En P2/3 se imputaron antes de modelar; en este trabajo "
      "esas imputaciones se deshicieron y se rehicieron <b>dentro del Pipeline</b>: moda para el sexo y mediana más "
      "una columna indicadora para los conteos, porque se trata de faltantes estructurales con significado propio. "
      "Así, la mediana se calcula en cada pliegue solo con los datos de entrenamiento."),
    p("<b>Valores atípicos y transformación.</b> Los conteos tienen colas largas (hasta 1.826 días sin homicidios o "
      "25 víctimas en un día), pero son valores reales de municipios excepcionales, por lo que no se eliminan: se "
      "transforman con log(1 + x), que reduce la asimetría a menos de 1, y se escalan con <i>RobustScaler</i> "
      "(mediana y rango intercuartílico), menos sensible a los extremos que la estandarización. <b>Codificación.</b> "
      "Las variables nominales (zona, sexo, arma y departamento) se codifican con One-Hot "
      "(<i>handle_unknown=\"ignore\"</i>, para tolerar categorías nuevas); la región se omite porque es una "
      "combinación exacta de los departamentos. El año y el nivel de violencia, ordinales, se estandarizan, y las "
      "variables cíclicas y binarias se dejan sin cambios. El resultado son 55 columnas (Tabla 1)."),
]
historia += [tabla("Variables de entrada y su tratamiento dentro del Pipeline.", [
    ["Grupo", "Variables", "Pasos en el Pipeline", "Justificación"],
    ["Nominales (4)", "zona, sexo, categoría de arma, departamento", "Imputación por moda → One-Hot",
     "Sin orden natural; 33 departamentos"],
    ["Conteos del municipio (4)", "víctimas el mismo día, días desde el último homicidio, víctimas en 30 días, "
     "historial", "Mediana + indicador → log(1+x) → RobustScaler", "Asimetría de 1,7 a 9,1; outliers reales"],
    ["Ordinales (2)", "año, nivel de violencia del municipio", "StandardScaler", "Orden con significado, sin colas"],
    ["Calendario (6)", "seno y coseno de mes y día de la semana, fin de semana, festivo", "Sin cambios",
     "Ya están en [-1, 1] o {0, 1}"],
], [0.17, 0.33, 0.27, 0.23])]

historia += [p("3.2 Diseño de la evaluación", H2)]
historia += [
    p(f"La evaluación tiene dos niveles. El primero es un <b>conjunto de prueba temporal</b>: el 20 % más reciente "
      f"({num(n_test, 0)} registros, del 18 de noviembre de 2024 al 31 de diciembre de 2025) se reserva y se usa una "
      f"sola vez, al final. Imita el uso real del modelo, que se entrena con el pasado y se aplica a casos nuevos. El "
      f"segundo es una <b>validación cruzada estratificada de cinco pliegues</b> sobre los {num(n_train, 0)} "
      f"registros de entrenamiento, con la que se eligen los hiperparámetros y se comparan los modelos."),
    p("Se usó <i>StratifiedGroupKFold</i> (K = 5, <i>shuffle=True</i>, <i>random_state=42</i>), que conserva en cada "
      "pliegue la proporción de sicariatos (64,9 % en los cinco) y además agrupa por municipio-día (46.375 grupos). "
      "Sin agrupar, dos víctimas idénticas de un mismo hecho pueden quedar una en entrenamiento y otra en "
      "validación, y el modelo acierta por memoria; este tipo de fuga de información está bien documentado en la "
      "literatura [5], [6]. Todas las transformaciones están dentro del <i>Pipeline</i>, de modo que "
      "<i>GridSearchCV</i> las reajusta en cada pliegue y ninguna estadística del pliegue de validación ni del "
      "conjunto de prueba se filtra al entrenamiento [1]. El fragmento esencial del código es:"),
]
historia += [Preformatted(
    "prep = ColumnTransformer([\n"
    "    (\"categoricas\", Pipeline([(\"imputar\", SimpleImputer(strategy=\"most_frequent\")),\n"
    "                                 (\"onehot\", OneHotEncoder(handle_unknown=\"ignore\"))]), CATEGORICAS),\n"
    "    (\"conteos\", Pipeline([(\"imputar\", SimpleImputer(strategy=\"median\", add_indicator=True)),\n"
    "                             (\"log1p\", FunctionTransformer(np.log1p)), (\"escalar\", RobustScaler())]), CONTEOS),\n"
    "    (\"ordinales\", StandardScaler(), ORDINALES), (\"directas\", \"passthrough\", DIRECTAS)])\n"
    "cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)\n"
    "pliegues = list(cv.split(X_train, y_train, groups=municipio_dia))  # folds fijos para todos los modelos\n"
    "gs = GridSearchCV(Pipeline([(\"prep\", prep), (\"modelo\", HistGradientBoostingClassifier(random_state=42))]),\n"
    "                  grilla, scoring=[\"roc_auc\", \"f1\", ...], refit=\"roc_auc\", cv=pliegues)\n"
    "gs.fit(X_train, y_train)", CODIGO)]

historia += [p("3.3 Modelos y búsqueda de hiperparámetros", H2)]
historia += [
    p("Se comparan tres modelos de dos familias. La <b>regresión logística</b> regularizada (L2) es el modelo lineal "
      "de referencia: rápida e interpretable mediante <i>odds ratios</i>. El <b>Random Forest</b> [3] promedia "
      "árboles entrenados sobre muestras <i>bootstrap</i> (<i>bagging</i>) y capta interacciones no lineales. El "
      "<b>Gradient Boosting</b> [4], en la implementación por histogramas de scikit-learn inspirada en LightGBM [7], "
      "ajusta árboles poco profundos de forma secuencial sobre los residuos y suele ser el más preciso en datos "
      "tabulares. Como referencia se incluye un clasificador trivial que siempre predice «sicariato»."),
    p(f"Cada modelo se ajustó con <i>GridSearchCV</i> sobre la grilla de la Tabla 2 ({comb['Regresión logística']}, "
      f"{comb['Random Forest']} y {comb['Gradient Boosting']} combinaciones; 230 ajustes en total, unos "
      f"{num((sum(t_grid.values())) / 60, 0)} minutos). La métrica de selección es el ROC-AUC, porque el uso previsto "
      f"es <i>ordenar</i> casos por probabilidad y esa métrica no depende del umbral; también se registraron "
      f"exactitud, precisión, sensibilidad (<i>recall</i>), F1 y exactitud balanceada. La grilla se diseñó así: en la "
      f"regresión logística, <i>C</i> recorre cuatro órdenes de magnitud en escala logarítmica, y "
      f"<i>class_weight</i> prueba si compensar el desbalance mejora la clase minoritaria; en Random Forest, la "
      f"profundidad, el tamaño mínimo de hoja y la fracción de variables por división controlan el sobreajuste, un "
      f"riesgo alto con registros duplicados; en Gradient Boosting, la tasa de aprendizaje y el número de "
      f"iteraciones se compensan entre sí, y el número de hojas y su tamaño mínimo regulan la complejidad de cada "
      f"árbol. Todos los modelos, particiones y búsquedas usan <i>random_state=42</i>."),
]
filas_g = [["Modelo", "Hiperparámetro", "Valores probados", "Seleccionado"]]
for _, f in grilla.iterrows():
    filas_g.append([f["modelo"], f["hiperparámetro"], coma(f["valores probados"]).replace(", ", "; "),
                    f"<b>{coma(f['seleccionado'])}</b>"])
historia += [tabla("Grilla de hiperparámetros probada con GridSearchCV y valores seleccionados (máximo ROC-AUC "
                   "medio en validación cruzada). Random Forest usa 200 árboles.", filas_g, [0.27, 0.23, 0.32, 0.18])]
historia += [
    p("La búsqueda mostró que, con una validación agrupada, los ensambles son poco sensibles a sus hiperparámetros: "
      "las 24 combinaciones de Gradient Boosting obtienen un ROC-AUC medio entre 0,905 y 0,910, con desviaciones "
      "entre pliegues de 0,002 a 0,003 que se solapan, y solo las más complejas (63 hojas y 400 iteraciones con tasa "
      "de 0,1) pierden algo por sobreajuste. En la regresión logística, el ROC-AUC es prácticamente igual para todo "
      "<i>C</i> ≥ 0,1 (0,8933 a 0,8937), y <i>class_weight=\"balanced\"</i> gana menos de una milésima frente a no "
      "ponderar; esa elección, casi indiferente para el ROC-AUC, sí afecta la calibración (sección 4.2). El detalle de las 46 combinaciones se incluye en el código adjunto."),
]
# ---------------------------------------------------------------------------------------------------- 4
historia += [p("4. Resultados y evaluación (Evaluation)", H1), p("4.1 Comparación con validación cruzada", H2)]
historia += [
    p(f"La Tabla 3 resume las métricas de los cinco pliegues de validación con los hiperparámetros elegidos. Los "
      f"tres modelos superan ampliamente la referencia trivial (ROC-AUC de 0,5 y exactitud balanceada de 0,5). Los "
      f"dos ensambles superan a la regresión logística en 1,2 a 1,6 puntos de ROC-AUC, lo que confirma que existen "
      f"interacciones (por ejemplo, entre el arma y el departamento) que un modelo lineal no capta. Gradient "
      f"Boosting obtiene el mejor ROC-AUC ({coma(tcv.loc['Gradient Boosting', 'ROC-AUC'])}), F1, exactitud y "
      f"exactitud balanceada, con una desviación entre pliegues igual o menor que la de los demás. Su ventaja sobre Random Forest es pequeña, "
      f"del orden de una desviación estándar."),
]
filas_cv = [["Modelo", "ROC-AUC", "F1", "Exactitud", "Precisión", "Sensibilidad", "Exactitud bal."]]
for m in MODELOS + ["Referencia (siempre sicariato)"]:
    fila = tcv.loc[m]
    filas_cv.append([m.replace("Referencia (siempre sicariato)", "Referencia trivial")] +
                    [coma(fila[c]) for c in ["ROC-AUC", "F1", "Accuracy", "Precision", "Recall", "Balanced acc."]])
historia += [tabla("Métricas de validación cruzada (StratifiedGroupKFold, K = 5): media ± desviación estándar "
                   "entre pliegues.", filas_cv, [0.22, 0.13, 0.13, 0.13, 0.13, 0.13, 0.13])]
historia += [
    p(f"Para medir el efecto de agrupar, se repitió la validación con <i>StratifiedKFold</i> sin grupos. El ROC-AUC "
      f"sube {num(comp.loc['Random Forest', 'optimismo (puntos de AUC)'], 2)} puntos en Random Forest y "
      f"{num(comp.loc['Gradient Boosting', 'optimismo (puntos de AUC)'], 2)} en Gradient Boosting, pero solo "
      f"{num(comp.loc['Regresión logística', 'optimismo (puntos de AUC)'], 2)} en la regresión logística: los modelos "
      f"más flexibles memorizan las víctimas repetidas de un mismo hecho. Con una validación ingenua, la ventaja de "
      f"los ensambles parecería mayor de lo que es."),
]

historia += [p("4.2 Desempeño en el periodo de prueba temporal", H2)]
historia += [
    p(f"En los {num(n_test, 0)} casos posteriores al 18 de noviembre de 2024, el orden de los modelos se mantiene "
      f"(Tabla 4). Gradient Boosting alcanza un ROC-AUC de {num(gb['roc_auc'])}, un F1 de {num(gb['f1'])} y una "
      f"exactitud de {num(gb['accuracy'])}, frente a {num(ref['accuracy'])} de la regla trivial. El ROC-AUC del "
      f"periodo de prueba es 1 a 2 puntos menor que el de validación cruzada, una caída esperable al evaluar un "
      f"periodo no visto y con mayor prevalencia de sicariato. Las matrices de confusión (Fig. 3) muestran que los "
      f"tres modelos se equivocan del mismo lado: detectan más del 96 % de los sicariatos, pero confunden con "
      f"sicariato cerca de un tercio de los demás homicidios (sensibilidad de la clase «otra modalidad» de "
      f"{num(gb['especificidad'])} en Gradient Boosting y de {num(lr['especificidad'])} en la regresión logística)."),
]
filas_t = [["Modelo", "ROC-AUC", "F1", "Exactitud", "Sens. «otra»", "FP", "FN", "Brecha AUC train-CV",
            "Entrenar (s)"]]
for m in MODELOS:
    f, c = ttest.loc[m], crit.loc[m]
    filas_t.append([m, num(f["roc_auc"]), num(f["f1"]), num(f["accuracy"]), num(f["especificidad"]),
                    num(f["FP"], 0), num(f["FN"], 0), num(c["Brecha AUC train − CV"]), num(f["entrenar (s)"], 1)])
filas_t.append(["Referencia trivial", "0,500", num(ref["f1"]), num(ref["accuracy"]), "0,000",
                num(ref["FP"], 0), "0", "-", "-"])
historia += [tabla(f"Desempeño en el periodo de prueba temporal ({num(n_test, 0)} casos, umbral de 0,5). FP: falsos "
                   f"positivos; FN: falsos negativos.", filas_t, [0.2, 0.1, 0.08, 0.09, 0.1, 0.08, 0.07, 0.16, 0.12])]
historia += [figura("r2_matrices_confusion.png", 0.9,
                    "Matrices de confusión de los tres modelos en el periodo de prueba (umbral de 0,5). Filas: valor "
                    "real; columnas: predicción.")]
historia += [
    p("La Fig. 4 complementa la evaluación con la curva ROC y la curva de calibración (predicho frente a real). Las "
      "curvas ROC de los ensambles dominan a la de la regresión logística en la zona de baja tasa de falsos "
      "positivos, que es la relevante para priorizar. En calibración, Gradient Boosting y Random Forest siguen la "
      "diagonal: una probabilidad predicha de 0,8 corresponde a cerca de un 80 % de sicariatos reales, por lo que la "
      "salida puede leerse como un riesgo. La regresión logística subestima el riesgo en los valores intermedios, "
      "efecto de la ponderación <i>class_weight=\"balanced\"</i> que eligió la búsqueda en grilla."),
]
historia += [figura("r3_roc_calibracion.png", 0.86,
                    "Izquierda: curvas ROC en el periodo de prueba. Derecha: curva de calibración por deciles de "
                    "probabilidad (proporción real de sicariatos frente a la probabilidad media predicha).")]

historia += [p("4.3 Selección del modelo final", H2)]
historia += [
    p(f"Se seleccionó <b>{FINAL}</b> (<i>learning_rate</i> = 0,1; 400 iteraciones; 15 hojas por árbol; 20 casos "
      f"mínimos por hoja) con criterios que van más allá de la métrica: (i) tiene el mejor ROC-AUC en validación "
      f"cruzada y en el periodo futuro, y la mayor sensibilidad de la clase minoritaria; (ii) su brecha entre el "
      f"ROC-AUC de entrenamiento y el de validación ({num(crit.loc['Gradient Boosting', 'Brecha AUC train − CV'])}) "
      f"es la mitad de la de Random Forest ({num(crit.loc['Random Forest', 'Brecha AUC train − CV'])}), es decir, "
      f"memoriza menos; (iii) está bien calibrado; y (iv) entrena en poco más de un segundo y puntúa los "
      f"{num(n_test, 0)} casos de prueba en una fracción de segundo. Su desventaja es la interpretabilidad, que se "
      f"compensa con importancia por permutación. La regresión logística, 2,2 puntos de ROC-AUC por debajo pero "
      f"instantánea y explicable mediante <i>odds ratios</i>, se conserva como modelo explicativo complementario: "
      f"sería la opción razonable si un comité exigiera justificar cada predicción con coeficientes."),
    p(f"La importancia por permutación sobre el periodo de prueba (Fig. 5) confirma lo observado en el análisis "
      f"exploratorio: permutar la categoría de arma reduce el ROC-AUC en {num(imp.loc['categoria_arma', 'caida_auc'])} "
      f"puntos y el departamento en {num(imp.loc['departamento', 'caida_auc'])}, seguidos a distancia por el "
      f"historial del municipio ({num(imp.loc['victimas_muni_hist', 'caida_auc'])}) y la zona "
      f"({num(imp.loc['zona', 'caida_auc'])}). El sexo y las variables de calendario aportan muy poco. En la regresión "
      f"logística, la <i>odds ratio</i> del arma de fuego es de 42, y las de Córdoba, Sucre, Chocó y Antioquia están "
      f"entre 3 y 6: son los departamentos donde, a igualdad de lo demás, un homicidio tiene más chances de ser "
      f"sicariato."),
]
historia += [figura("r4_importancia_permutacion.png", 0.56,
                    "Importancia por permutación del modelo final en el periodo de prueba: caída media del ROC-AUC "
                    "al desordenar cada variable de entrada (cinco repeticiones; las barras de error son la "
                    "desviación estándar).")]

historia += [p("4.4 Análisis de errores", H2)]
historia += [
    p(f"De los {num(n_test, 0)} casos de prueba, el modelo final comete {num(gb['FP'], 0)} falsos positivos y "
      f"{num(gb['FN'], 0)} falsos negativos (Fig. 6). Se identifican cuatro patrones:"),
]
historia += vinetas([
    f"<b>Todos los falsos positivos tienen arma de fuego.</b> El modelo nunca predice sicariato sin arma de fuego. "
    f"Entre los homicidios que no son sicariato, los más confundidos son la delincuencia común "
    f"({pct(fpmod.loc['DELINCUENCIA COMUN', 'tasa_falso_positivo'], 0)} clasificados como sicariato) y el conflicto "
    f"armado ({pct(fpmod.loc['CONFLICTO ARMADO', 'tasa_falso_positivo'], 0)}), mientras que las riñas "
    f"({pct(fpmod.loc['RIÑAS', 'tasa_falso_positivo'], 0)}) y la violencia intrafamiliar "
    f"({pct(fpmod.loc['VIOLENCIA INTRAFAMILIAR', 'tasa_falso_positivo'], 0)}) se distinguen mejor. Un atraco o un "
    f"ataque de un grupo armado con arma de fuego se parece a un sicariato con la información del registro.",
    "<b>La mitad de los falsos negativos son sicariatos sin arma de fuego</b> (188 de 368, con arma blanca o "
    "contundente), que el modelo no detecta nunca; el resto son sicariatos con arma de fuego en territorios donde "
    "esa modalidad es poco frecuente.",
    f"<b>El error depende de la confianza.</b> La tasa de error baja de {pct(conf.iloc[0]['tasa_error'], 0)} en los "
    f"casos dudosos (probabilidad cercana a 0,5) a {pct(conf.iloc[-1]['tasa_error'], 0)} en los de alta confianza, "
    f"que son el {pct(conf.iloc[-1]['casos'] / conf['casos'].sum(), 0)} del periodo de prueba. La probabilidad "
    f"funciona como semáforo: los casos de alta confianza pueden priorizarse con poco riesgo y los dudosos requieren "
    f"revisión humana.",
    "<b>No hay deterioro temporal.</b> La exactitud mensual se mantiene entre 0,85 y 0,90 y el ROC-AUC entre 0,86 "
    "y 0,91 a lo largo de los 14 meses de prueba, sin tendencia descendente.",
])
historia += [figura("r5_analisis_errores.png", 0.88,
                    "Análisis de errores del modelo final en el periodo de prueba: (a) proporción de falsos positivos "
                    "según la modalidad real de los casos que no son sicariato; (b) tasas de falsos positivos y "
                    "negativos por arma; (c) tasa de error según la confianza |2p - 1|; (d) exactitud y ROC-AUC "
                    "mensuales.")]

historia += [p("4.5 Análisis de sesgo y equidad", H2)]
historia += [
    p("Se evaluó si el modelo funciona igual para distintos grupos, siguiendo los criterios de igualdad de "
      "oportunidad (igual sensibilidad) y de probabilidades igualadas (igual sensibilidad e igual tasa de falsos "
      "positivos) [8]. Para cada grupo se calcularon la sensibilidad (TPR), la tasa de falsos positivos (FPR) y el "
      "ROC-AUC, con intervalos de confianza del 95 % obtenidos por <i>bootstrap</i> (500 remuestreos), además de la "
      "calibración (probabilidad media predicha frente a la proporción real). Los atributos fueron el sexo de la "
      "víctima, la zona, la región y el nivel de violencia del municipio; el registro no incluye edad ni estrato. "
      "La región Insular (34 casos de prueba) se excluyó por tamaño. La Tabla 5 y la Fig. 7 resumen los resultados."),
]
filas_e = [["Atributo", "Grupo", "Casos", "% sicariato real", "Prob. media predicha", "TPR [IC 95 %]",
            "FPR [IC 95 %]", "ROC-AUC"]]
for grupo, f in eq.iterrows():
    filas_e.append([f["atributo"].replace("Nivel de violencia del municipio", "Violencia del municipio"),
                    grupo.title(), num(f["casos"], 0), pct(f["% sicariato real"], 1), pct(f["prob. media predicha"], 1),
                    f"{num(f['TPR (recall)'])} {ic(f['TPR IC95'])}", f"{num(f['FPR'])} {ic(f['FPR IC95'])}",
                    num(f["ROC-AUC"])])
historia += [tabla("Desempeño del modelo final por grupo en el periodo de prueba (umbral de 0,5). TPR: sensibilidad; "
                   "FPR: tasa de falsos positivos.", filas_e, [0.14, 0.1, 0.07, 0.1, 0.1, 0.185, 0.185, 0.1])]
historia += vinetas([
    f"<b>Sexo: no hay sesgo en contra de las mujeres.</b> El sicariato es menos frecuente en víctimas mujeres "
    f"({pct(g('FEMENINO', '% sicariato real'), 0)} frente a {pct(g('MASCULINO', '% sicariato real'), 0)}) y el "
    f"modelo lo refleja con precisión: la probabilidad media predicha coincide con la real en ambos grupos. Además, "
    f"en mujeres el ROC-AUC es mayor ({num(g('FEMENINO', 'ROC-AUC'))} frente a {num(g('MASCULINO', 'ROC-AUC'))}) y "
    f"la FPR menor ({num(g('FEMENINO', 'FPR'))} frente a {num(g('MASCULINO', 'FPR'))}); la sensibilidad es apenas 2 "
    f"puntos menor.",
    f"<b>Zona: el modelo funciona peor en lo rural.</b> Allí la sensibilidad es menor "
    f"({num(g('RURAL', 'TPR (recall)'))} frente a {num(g('URBANA', 'TPR (recall)'))}), la FPR mayor "
    f"({num(g('RURAL', 'FPR'))} frente a {num(g('URBANA', 'FPR'))}) y el ROC-AUC menor ({num(g('RURAL', 'ROC-AUC'))} "
    f"frente a {num(g('URBANA', 'ROC-AUC'))}), con intervalos de confianza que no se solapan. La diferencia no se "
    f"explica por la prevalencia: en las zonas rurales conviven el sicariato y el conflicto armado, ambos con arma de "
    f"fuego, y el modelo discrimina peor entre ellos.",
    f"<b>Región: falsas alarmas concentradas en el Pacífico y el Caribe.</b> En estas regiones, donde el sicariato "
    f"supera el 74 %, la FPR es de {num(g('PACIFICA', 'FPR'), 2)} a {num(g('CARIBE', 'FPR'), 2)}, el doble que en la "
    f"región Andina ({num(g('ANDINA', 'FPR'), 2)}), la Orinoquía o la Amazonía. Un homicidio que no es sicariato "
    f"tiene el doble de probabilidad de ser marcado como tal si ocurre en el Pacífico o el Caribe: el modelo aprende "
    f"la prevalencia del territorio.",
    f"<b>Nivel de violencia: menor sensibilidad en municipios tranquilos.</b> En los municipios de violencia baja la "
    f"sensibilidad cae a {num(g('BAJO', 'TPR (recall)'), 2)} (IC 95 %: {ic(g('BAJO', 'TPR IC95'))}), frente a "
    f"{num(g('MUY ALTO', 'TPR (recall)'), 2)} en los de violencia muy alta: cerca de 3 de cada 10 sicariatos en "
    f"municipios tranquilos pasan inadvertidos.",
])
historia += [figura("r6_equidad_grupos.png", 0.98,
                    "Sensibilidad (TPR), tasa de falsos positivos (FPR) y ROC-AUC del modelo final por grupo, con "
                    "intervalos de confianza del 95 % por <i>bootstrap</i>. La línea discontinua marca el valor "
                    "global.")]
historia += [
    p("En síntesis, ninguna brecha proviene de usar el sexo como atajo, pero el modelo <b>traslada a cada caso la "
      "prevalencia de su territorio</b>: genera más falsas alarmas donde el sicariato es común y detecta peor los "
      "casos donde es raro. Si se usa para priorizar investigaciones, deben monitorearse la sensibilidad y la FPR "
      "por región y zona, evaluar umbrales o una recalibración por región solo si las diferencias persisten, y "
      "emplear la probabilidad como criterio de orden y nunca como prueba."),
]

# ---------------------------------------------------------------------------------------------------- 5
historia += [p("5. Conclusiones y trabajo futuro (Deployment)", H1)]
historia += vinetas([
    f"<b>El sicariato se puede anticipar con la información del registro.</b> El modelo final ordena correctamente "
    f"un par formado por un sicariato y otro homicidio en cerca de 9 de cada 10 casos (ROC-AUC de "
    f"{coma(tcv.loc['Gradient Boosting', 'ROC-AUC']).split(' ')[0]} en validación cruzada y de {num(gb['roc_auc'])} "
    f"en el periodo futuro) y está bien calibrado. Su principal señal es el arma de fuego, seguida del departamento.",
    "<b>El rigor de la evaluación cambia las conclusiones.</b> Validar sin agrupar los hechos con varias víctimas "
    "sobreestima el desempeño de los modelos flexibles, y la búsqueda en grilla muestra que, con una validación "
    "honesta, los ensambles son poco sensibles a sus hiperparámetros.",
    "<b>El modelo es equitativo por sexo, pero no por territorio.</b> Discrimina peor en zonas rurales, duplica las "
    "falsas alarmas en el Pacífico y el Caribe y pierde sensibilidad en municipios de baja violencia.",
])
historia += [
    p("<b>Limitaciones.</b> (i) El registro no contiene información del hecho que distinga un sicariato de un atraco "
      "o de un ataque armado (móvil, número de agresores, uso de vehículo, antecedentes de la víctima), lo que fija "
      "un techo al desempeño. (ii) La etiqueta es la modalidad <i>presunta</i>, que puede cambiar durante la "
      "investigación. (iii) No hay edad ni estrato de la víctima, de modo que la equidad solo se evaluó con cuatro "
      "atributos. (iv) Se evaluó un único periodo de prueba; una validación con varias ventanas temporales daría una "
      "idea más completa de la estabilidad.", P0),
    p("<b>Trabajo futuro y despliegue.</b> Con más tiempo, se propone incorporar variables socioeconómicas del "
      "municipio (DANE) y de presencia de grupos armados, probar una validación cruzada temporal deslizante, "
      "explorar umbrales o calibración por región para cerrar las brechas de FPR y explicar predicciones "
      "individuales con valores SHAP. Para producción, el <i>Pipeline</i> completo (preprocesamiento y modelo) se "
      "serializaría con <i>joblib</i> y se expondría como un servicio que puntúe a diario los casos «por "
      "establecer», devolviendo la probabilidad y su nivel de confianza. Se reentrenaría cada trimestre y se "
      "monitorearían, además del ROC-AUC, la sensibilidad y la FPR por región y zona como métricas de equidad, con "
      "alertas ante desviaciones.", P0),
]

# ---------------------------------------------------------------------------------------------------- refs
historia += [p("Referencias", H1)]
REFERENCIAS = [
    "F. Pedregosa <i>et al.</i>, «Scikit-learn: Machine learning in Python», <i>Journal of Machine Learning "
    "Research</i>, vol. 12, pp. 2825-2830, 2011. Documentación: «Cross-validation: evaluating estimator "
    "performance» y «Pipelines and composite estimators», https://scikit-learn.org/stable/user_guide.html.",
    "P. Chapman, J. Clinton, R. Kerber, T. Khabaza, T. Reinartz, C. Shearer y R. Wirth, <i>CRISP-DM 1.0: "
    "Step-by-step data mining guide</i>. SPSS Inc., 2000.",
    "L. Breiman, «Random forests», <i>Machine Learning</i>, vol. 45, n.º 1, pp. 5-32, 2001.",
    "J. H. Friedman, «Greedy function approximation: A gradient boosting machine», <i>The Annals of Statistics</i>, "
    "vol. 29, n.º 5, pp. 1189-1232, 2001.",
    "S. Kaufman, S. Rosset, C. Perlich y O. Stitelman, «Leakage in data mining: Formulation, detection, and "
    "avoidance», <i>ACM Transactions on Knowledge Discovery from Data</i>, vol. 6, n.º 4, art. 15, 2012.",
    "D. R. Roberts <i>et al.</i>, «Cross-validation strategies for data with temporal, spatial, hierarchical, or "
    "phylogenetic structure», <i>Ecography</i>, vol. 40, n.º 8, pp. 913-929, 2017.",
    "G. Ke <i>et al.</i>, «LightGBM: A highly efficient gradient boosting decision tree», en <i>Advances in Neural "
    "Information Processing Systems 30</i>, 2017.",
    "M. Hardt, E. Price y N. Srebro, «Equality of opportunity in supervised learning», en <i>Advances in Neural "
    "Information Processing Systems 29</i>, 2016.",
    "Policía Nacional de Colombia, «Homicidios en Colombia 2020-2025» [conjunto de datos], Portal de Datos Abiertos "
    "del Estado colombiano, https://www.datos.gov.co. Consultado en octubre de 2026.",
]
historia += [p(f"[{i}] {r}", REF) for i, r in enumerate(REFERENCIAS, 1)]


# ---------------------------------------------------------------------------------------------------- PDF
def pie_pagina(canvas, doc):
    canvas.saveState()
    canvas.setFont(SERIF, 8.5)
    canvas.setFillColor(GRIS)
    canvas.drawString(MARGEN, 1.1 * cm, "Grupo 1 · Ciencia de Datos · Proyecto 4: artículo académico")
    canvas.drawRightString(A4[0] - MARGEN, 1.1 * cm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(SALIDA), pagesize=A4, leftMargin=MARGEN, rightMargin=MARGEN, topMargin=1.7 * cm,
                        bottomMargin=1.8 * cm, title="¿Es un sicariato? Clasificación de homicidios en Colombia",
                        author="Grupo 1 - Ciencia de Datos")
doc.build(historia, onFirstPage=pie_pagina, onLaterPages=pie_pagina)

palabras = len(Paragraph(ABSTRACT, P).getPlainText().split()) - 1  # sin «Resumen.»
print(f"Generado: {SALIDA.relative_to(RAIZ)} | páginas: {doc.page} | palabras del resumen: {palabras}")
