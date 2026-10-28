"""Genera las diapositivas de la presentación oral del Proyecto 2/3: entrega/presentacion.pdf (16:9).

Requiere haber ejecutado los notebooks fase_a_eda, fase_b_limpieza y fase_c_modelos.

Uso (desde la raíz del repo):
    python scripts/generar_presentacion_p2p3.py
"""
from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import Frame, Paragraph

from p2p3_pdf import (ENTREGA, FIG_EDA, FIG_LIMPIEZA, FIG_MODELOS, INTEGRANTES, MESES, RAIZ, fecha_hoy, leer_json,
                      num, pct)

ANCHO, ALTO = 33.867 * cm, 19.05 * cm


def fecha_corta(iso):
    """'2024-11-17' → '17-nov-2024'."""
    anio, mes, dia = iso.split("-")
    return f"{int(dia)}-{MESES[int(mes) - 1][:3]}-{anio}"
AZUL, ROJO, GRIS = colors.HexColor("#1F4E79"), colors.HexColor("#C00000"), colors.HexColor("#595959")
TEXTO = ParagraphStyle("Texto", fontName="Helvetica", fontSize=17, leading=23, textColor=colors.HexColor("#222222"),
                       spaceAfter=9, bulletFontSize=17, leftIndent=18, bulletIndent=0)
TEXTO_CHICO = ParagraphStyle("TextoChico", parent=TEXTO, fontSize=14.5, leading=19, spaceAfter=7, bulletFontSize=14.5)


class Presentacion:
    def __init__(self, ruta):
        self.c = canvas.Canvas(str(ruta), pagesize=(ANCHO, ALTO))
        self.c.setTitle("Presentación P2/3 - Grupo 1")
        self.c.setAuthor("Grupo 1 - Ciencia de Datos")
        self.numero = 0

    def diapositiva(self, titulo, subtitulo=None):
        if self.numero:
            self.c.showPage()
        self.numero += 1
        c = self.c
        c.setFillColor(AZUL)
        c.rect(0, ALTO - 2.6 * cm, ANCHO, 2.6 * cm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 26)
        c.drawString(1.5 * cm, ALTO - 1.75 * cm, titulo)
        if subtitulo:
            c.setFont("Helvetica", 13)
            c.drawRightString(ANCHO - 1.5 * cm, ALTO - 1.7 * cm, subtitulo)
        c.setFillColor(GRIS)
        c.setFont("Helvetica", 9)
        c.drawString(1.5 * cm, 0.7 * cm, "Grupo 1 · Proyecto 2/3 · Asesinatos en Colombia 2020-2025")
        c.drawRightString(ANCHO - 1.5 * cm, 0.7 * cm, str(self.numero))

    def vinetas(self, textos, x, y_arriba, ancho, alto, estilo=TEXTO):
        parrafos = [Paragraph(t, estilo, bulletText="•") for t in textos]
        Frame(x, y_arriba - alto, ancho, alto, showBoundary=0, leftPadding=0, rightPadding=0).addFromList(parrafos, self.c)

    def imagen(self, ruta, x, y, ancho_max, alto_max):
        w, h = ImageReader(str(ruta)).getSize()
        escala = min(ancho_max / w, alto_max / h)
        ancho, alto = w * escala, h * escala
        self.c.drawImage(str(ruta), x + (ancho_max - ancho) / 2, y + (alto_max - alto) / 2, ancho, alto)

    def cifra(self, x, y, valor, etiqueta, color=AZUL, ancho=7 * cm):
        c = self.c
        c.setFillColor(colors.HexColor("#F2F2F2"))
        c.roundRect(x, y, ancho, 3.2 * cm, 0.3 * cm, stroke=0, fill=1)
        c.setFillColor(color)
        c.setFont("Helvetica-Bold", 30)
        c.drawCentredString(x + ancho / 2, y + 1.55 * cm, valor)
        c.setFillColor(GRIS)
        c.setFont("Helvetica", 12)
        c.drawCentredString(x + ancho / 2, y + 0.6 * cm, etiqueta)

    def mensaje(self, texto, y=1.5 * cm):
        c = self.c
        c.setFillColor(colors.HexColor("#FFF2CC"))
        c.roundRect(1.5 * cm, y, ANCHO - 3 * cm, 1.6 * cm, 0.25 * cm, stroke=0, fill=1)
        Frame(2 * cm, y, ANCHO - 4 * cm, 1.6 * cm, showBoundary=0, topPadding=8).addFromList(
            [Paragraph(texto, ParagraphStyle("Msg", parent=TEXTO, fontSize=16, leading=20, leftIndent=0))], c)

    def guardar(self):
        self.c.save()


def generar():
    eda, lim, res = leer_json("eda_resumen.json"), leer_json("limpieza_resumen.json"), leer_json("modelos_resumen.json")
    met, final, clu, pe = res["metricas_test"], res["modelo_final"], res["clustering"], res["por_establecer"]
    comp = res["comparacion_split"]
    m = met[final]
    s = Presentacion(ENTREGA / "presentacion.pdf")

    # 1. Portada
    s.numero = 0
    s.numero += 1
    c = s.c
    c.setFillColor(AZUL)
    c.rect(0, 0, ANCHO, ALTO, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 40)
    c.drawCentredString(ANCHO / 2, ALTO - 6.5 * cm, "¿Podemos anticipar un sicariato?")
    c.setFont("Helvetica", 21)
    c.drawCentredString(ANCHO / 2, ALTO - 8.2 * cm, "Modelos predictivos y segmentación sobre los homicidios en Colombia, 2020-2025")
    c.setFont("Helvetica", 15)
    c.drawCentredString(ANCHO / 2, ALTO - 9.6 * cm, "Proyecto 2/3 — Análisis, limpieza y modelado · Ciencia de Datos")
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(ANCHO / 2, 5.3 * cm, "Grupo 1")
    c.setFont("Helvetica", 13)
    for i, (nombre, codigo) in enumerate(INTEGRANTES):
        c.drawCentredString(ANCHO / 2, 4.4 * cm - i * 0.65 * cm, f"{nombre} ({codigo})")
    c.setFont("Helvetica", 11)
    c.drawCentredString(ANCHO / 2, 1.0 * cm, fecha_hoy().capitalize())

    # 2. Pregunta y datos
    s.diapositiva("La pregunta de negocio", "Contexto")
    s.vinetas([
        "Registro oficial de homicidios de la Policía Nacional (datos.gov.co): mismo caso del Proyecto 1, ahora con la "
        "<b>versión corregida</b> (calendario completo, días 1 a 31).",
        "<b>Pregunta:</b> con lo que se sabe al registrar un homicidio (dónde, cuándo, contra quién, con qué arma), "
        "<b>¿podemos anticipar si es un sicariato?</b>",
        f"¿Para qué? Hay <b>{num(pe['casos'])} casos</b> con modalidad «por establecer»: un modelo permite priorizar su "
        "investigación. Y ¿qué <b>tipos de municipio</b> existen según su violencia?",
    ], 1.5 * cm, ALTO - 3.4 * cm, 17.5 * cm, 13 * cm)
    for i, (valor, etiqueta, color) in enumerate([
        (num(eda["registros"]), "registros", AZUL), (num(eda["victimas"]), "víctimas", AZUL),
        (num(eda["municipios"]), "municipios", AZUL), (pct(eda["pct_sicariato"]), "sicariato (modalidad conocida)", ROJO)]):
        s.cifra(20.2 * cm + (i % 2) * 6.4 * cm, 10.8 * cm - (i // 2) * 3.8 * cm, valor, etiqueta, color, 6 * cm)

    # 3. EDA: estancada y concentrada
    s.diapositiva("Hallazgo 1: estancada y concentrada", "Fase A · Análisis exploratorio")
    s.imagen(FIG_EDA / "a4_serie_mensual.png", 1.2 * cm, 4.2 * cm, 20 * cm, 12 * cm)
    s.vinetas([
        f"<b>{num(eda['promedio_mensual_desde_2021'])}</b> víctimas al mes desde 2021, sin tendencia a la baja.",
        f"<b>{eda['municipios_50pct']} municipios</b> (4 %) concentran la mitad de las víctimas.",
        f"Domingo: {num(eda['promedio_domingo'], 1)} víctimas por día frente a {num(eda['promedio_martes'], 1)} un martes. "
        "Los días atípicos son domingos y festivos: <b>se conservan</b>.",
    ], 21.8 * cm, ALTO - 3.6 * cm, 10.6 * cm, 12 * cm, TEXTO_CHICO)
    s.mensaje("El problema no mejora solo y se concentra en pocas ciudades: vale la pena focalizar.")

    # 4. EDA: qué distingue un sicariato
    s.diapositiva("Hallazgo 2: el contexto delata al sicariato", "Fase A · Análisis exploratorio")
    s.imagen(FIG_EDA / "a6_tasa_sicariato.png", 1.2 * cm, 7.2 * cm, ANCHO - 2.4 * cm, 8.8 * cm)
    arma, region = eda["tasa_sicariato_arma"], eda["tasa_sicariato_region"]
    s.vinetas([
        f"Con arma de fuego, el <b>{num(arma['FUEGO'])} %</b> es sicariato; con arma blanca, el {num(arma['BLANCA'])} %.",
        f"Pacífica {num(region['PACIFICA'])} % frente a Orinoquía {num(region['ORINOQUIA'])} %, donde pesa el conflicto. "
        "La zona no discrimina por sí sola.",
        "Pearson ≠ Spearman en los municipios: hay relaciones no lineales, así que conviene probar árboles.",
    ], 1.5 * cm, 7.0 * cm, ANCHO - 3 * cm, 5.2 * cm, TEXTO_CHICO)

    # 5. Limpieza
    s.diapositiva("Limpieza: el problema real era la codificación", "Fase B · Limpieza y normalización")
    s.vinetas([
        "<b>Mojibake</b> («RIÃ‘A», «NARIÃ‘O»): partía 20 municipios en dos nombres y dejaba a Nariño (1.645 víctimas) "
        "sin región. Se reconstruyeron los bytes y se normalizaron los textos.",
        f"<b>{num(lim['duplicados_conservados'])} filas idénticas</b>: son víctimas distintas (las 23 del motín de La "
        "Modelo, por ejemplo). Se conservan.",
        "<b>Outliers</b> (13-16 % por IQR): ciudades grandes y hechos múltiples reales. Se conservan, con log1p y "
        f"RobustScaler. Resultado: <b>datos_limpios.parquet</b> con {num(lim['filas'])} filas, {lim['columnas']} "
        "columnas y 0 nulos.",
    ], 1.5 * cm, ALTO - 3.2 * cm, ANCHO - 3 * cm, 6.2 * cm, TEXTO_CHICO)
    s.imagen(FIG_LIMPIEZA / "b1_outliers.png", 1.5 * cm, 1.3 * cm, ANCHO - 3 * cm, 9.6 * cm)

    # 6. Nulos, encoding, escalado
    n = lim["nulos"]
    s.diapositiva("Nulos, encoding y escalado", "Fase B · Limpieza y normalización")
    s.vinetas([
        "<b>Cuatro estrategias de imputación según la variable:</b> llave DIVIPOLA (municipio) · moda (sexo) · mediana por "
        f"municipio (días desde el último hecho) · <b>KNN</b> (víctimas en 30 días): error {num(n['knn_mae'], 1)} frente a "
        f"{num(n['mediana_mae'], 1)} con la mediana.",
        f"<b>Target desconocido</b> ({num(n['target_desconocido'])} casos «por establecer»): no se imputa; se puntúa al final.",
        "<b>Encoding:</b> One-Hot con drop_first (nominales) · Ordinal (nivel de violencia del municipio) · seno/coseno "
        "(mes, día de la semana).",
        "<b>Escalado:</b> RobustScaler (conteos) y StandardScaler (año, nivel). <b>Sin fuga:</b> se ajusta dentro del "
        "Pipeline, solo con el train; el historial del municipio y la imputación usan solo el periodo de entrenamiento.",
    ], 1.5 * cm, ALTO - 3.2 * cm, ANCHO - 3 * cm, 9 * cm, TEXTO_CHICO)
    s.imagen(FIG_LIMPIEZA / "b3_escaladores.png", 1.5 * cm, 1.3 * cm, ANCHO - 3 * cm, 6.6 * cm)

    # 7. Diseño experimental
    s.diapositiva("Diseño experimental", "Fase C · Modelos")
    cajas = [
        ("Datos", f"{num(res['registros_supervisados'])} casos con modalidad conocida · {res['n_features']} variables "
                  "· sin modalidad ni tipo de delito (fuga)"),
        ("Split temporal", f"80/20 por fecha · train hasta {fecha_corta(res['periodo_train'][1])}, test desde "
                           f"{fecha_corta(res['periodo_test'][0])} · el mismo para los 3 modelos"),
        ("Pipeline", "ColumnTransformer (Robust + Standard) ajustado solo con el train"),
        ("Ajuste", "RandomizedSearchCV con 3 folds solo en el train · estabilidad con CV de 5 folds"),
        ("Evaluación", "Solo en TEST: accuracy, precision, recall, F1, ROC-AUC y matriz de confusión"),
    ]
    for i, (titulo, texto) in enumerate(cajas):
        y = ALTO - 5.3 * cm - i * 2.5 * cm
        c.setFillColor(AZUL)
        c.roundRect(1.5 * cm, y, 6 * cm, 2.1 * cm, 0.2 * cm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 16)
        c.drawCentredString(4.5 * cm, y + 0.8 * cm, titulo)
        Frame(8 * cm, y, 13.5 * cm, 2.1 * cm, showBoundary=0, topPadding=4).addFromList(
            [Paragraph(texto, ParagraphStyle("Caja", parent=TEXTO_CHICO, leftIndent=0))], c)
    c.setFillColor(AZUL)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(22.5 * cm, ALTO - 3.9 * cm, "Los 3 modelos supervisados")
    s.vinetas([
        "<b>Regresión logística:</b> baseline lineal e interpretable.",
        "<b>Random Forest:</b> ensamble de bagging.",
        "<b>Gradient Boosting:</b> ensamble de boosting.",
        "Mismas filas, mismas variables y mismo preprocesamiento: la comparación es justa.",
    ], 22.5 * cm, ALTO - 4.5 * cm, 10.2 * cm, 11 * cm, TEXTO_CHICO)

    # 8. Comparación
    s.diapositiva("Los 3 modelos superan con amplitud la regla trivial", "Fase C · Resultados en test")
    s.imagen(FIG_MODELOS / "c1_comparacion_metricas.png", 1.2 * cm, 4.0 * cm, 21.5 * cm, 12.5 * cm)
    filas = [("", "AUC", "F1")] + [(nombre.replace("Regresión logística", "Logística"), num(met[nombre]["roc_auc"], 3),
                                     num(met[nombre]["f1"], 3)) for nombre in
                                    ["Regresión logística", "Random Forest", "Gradient Boosting"]]
    filas.append(("Regla trivial", "0,500", num(met["Referencia (siempre sicariato)"]["f1"], 3)))
    for i, fila in enumerate(filas):
        y = ALTO - 4.5 * cm - i * 1.25 * cm
        c.setFont("Helvetica-Bold" if i == 0 or "Gradient" in fila[0] else "Helvetica", 15)
        c.setFillColor(ROJO if "Gradient" in fila[0] else colors.HexColor("#222222"))
        c.drawString(23.3 * cm, y, fila[0])
        c.drawRightString(29.8 * cm, y, fila[1])
        c.drawRightString(32.4 * cm, y, fila[2])
    s.mensaje(f"{final}: acierta el {pct(m['accuracy'])} de los casos de test, frente al "
              f"{pct(met['Referencia (siempre sicariato)']['accuracy'])} de la regla trivial.")

    # 9. Matrices y ROC
    s.diapositiva("Dónde acierta y dónde se equivoca", "Fase C · Resultados en test")
    s.imagen(FIG_MODELOS / "c2_matrices_confusion.png", 1.0 * cm, 6.0 * cm, 21.5 * cm, 10.5 * cm)
    s.imagen(FIG_MODELOS / "c3_curvas_roc.png", 22.6 * cm, 5.0 * cm, 10.4 * cm, 11.5 * cm)
    s.vinetas([
        f"Detecta el <b>{pct(m['recall'])}</b> de los sicariatos con una precisión del {pct(m['precision'])}.",
        f"Debilidad: el {pct(1 - m['recall_clase_0'])} de los casos que no son sicariato (riñas o atracos con arma de "
        "fuego) se confunden con él.",
    ], 1.5 * cm, 5.6 * cm, ANCHO - 3 * cm, 4 * cm, TEXTO_CHICO)

    # 10. Modelo final
    imp = res["importancia_grupos"]
    s.diapositiva(f"Modelo final: {final}", "Fase C · Elección")
    s.vinetas([
        "<b>Precisión:</b> el mejor AUC, F1 y recall «otro» en test, y el mejor AUC en la CV.",
        f"<b>Robustez:</b> con split aleatorio Random Forest parecía igual; en casos futuros pierde más "
        f"(−{num(comp['Random Forest']['optimismo ROC-AUC'], 3)} frente a −{num(comp[final]['optimismo ROC-AUC'], 3)}).",
        "<b>Generalización:</b> la mitad de la brecha train-test de Random Forest.",
        "<b>Velocidad:</b> entrena en segundos y puntúa miles de casos al instante.",
        "<b>Interpretabilidad:</b> media. Se explica con importancia por permutación y la logística queda como modelo "
        "explicativo.",
        f"Lo que más pesa: <b>arma</b> (−{num(imp['Arma'], 2)} de AUC al desordenarla), departamento "
        f"(−{num(imp['Departamento'], 2)}) e historial del municipio.",
    ], 1.5 * cm, ALTO - 3.4 * cm, 14.5 * cm, 14 * cm, TEXTO_CHICO)
    s.imagen(FIG_MODELOS / "c4_importancia_variables.png", 16.3 * cm, 3.5 * cm, 16.4 * cm, 11.5 * cm)

    # 11. Aplicación
    s.diapositiva("Aplicación: priorizar los casos sin modalidad", "Fase C · Valor de negocio")
    s.imagen(FIG_MODELOS / "c5_casos_por_establecer.png", 1.2 * cm, 5.8 * cm, ANCHO - 2.4 * cm, 10.5 * cm)
    s.cifra(2.5 * cm, 2.0 * cm, num(pe["casos"]), "casos «por establecer»", AZUL, 8.5 * cm)
    s.cifra(12.7 * cm, 2.0 * cm, num(pe["prioridad"]["Alta (≥ 80 %)"]), "con prioridad alta (≥ 80 %)", ROJO, 8.5 * cm)
    s.cifra(22.9 * cm, 2.0 * cm, f"≈ {num(pe['sicariatos_esperados'])}", "sicariatos esperados", AZUL, 8.5 * cm)

    # 12. Clustering
    s.diapositiva("Tres tipos de municipio (K-Means)", "Fase C · Modelo no supervisado")
    s.imagen(FIG_MODELOS / "c7_clusters.png", 1.0 * cm, 6.3 * cm, ANCHO - 2 * cm, 10.2 * cm)
    perfil = sorted(clu["perfil"], key=lambda p: -p["victimas"])
    s.vinetas([f"<b>{p['nombre']}</b> ({p['municipios']} municipios): {p['ejemplos']}." for p in perfil] + [
        f"K = {clu['K']} por codo, Silhouette {num(clu['silhouette_kmeans'], 2)} y Davies-Bouldin "
        f"{num(clu['davies_bouldin_kmeans'], 2)}; Ward coincide (ARI {num(clu['ari_kmeans_ward'], 2)}).",
    ], 1.5 * cm, 6.2 * cm, ANCHO - 3 * cm, 5 * cm, ParagraphStyle("Mini", parent=TEXTO_CHICO, fontSize=13, leading=16,
                                                                  spaceAfter=3, bulletFontSize=13))

    # 13. Conclusiones y mejoras
    s.diapositiva("Conclusiones y próximos pasos", "Fase D")
    s.vinetas([
        "La violencia está <b>estancada, concentrada</b> y tiene <b>perfiles territoriales</b> distintos.",
        "La limpieza resolvió la codificación sin perder filas ni víctimas, y sin fuga de información.",
        f"<b>{final}</b> anticipa el sicariato (AUC {num(m['roc_auc'], 3)}) y permite priorizar "
        f"{num(pe['prioridad']['Alta (≥ 80 %)'])} casos sin modalidad.",
        "Los municipios se segmentan en sicariato, violencia mixta y conflicto armado: <b>una estrategia para cada uno</b>.",
    ], 1.5 * cm, ALTO - 3.4 * cm, 15.5 * cm, 14 * cm, TEXTO_CHICO)
    c.setFillColor(AZUL)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(18 * cm, ALTO - 3.9 * cm, "Mejoras")
    s.vinetas([
        "<b>Más datos:</b> hora del hecho, población (tasas) y relación víctima-agresor.",
        "<b>Más features:</b> historial municipal en ventanas móviles (90 y 365 días).",
        "<b>Hiperparámetros:</b> búsqueda más amplia, calibración y ajuste del umbral.",
        "<b>Otros algoritmos:</b> LightGBM o CatBoost, y backtesting con varias fechas de corte.",
    ], 18 * cm, ALTO - 4.4 * cm, 14.3 * cm, 10 * cm, TEXTO_CHICO)
    s.mensaje("Del P1 al P2/3: de describir la violencia a anticiparla y segmentarla.", y=2.0 * cm)

    # 14. Cierre
    s.diapositiva("Gracias · ¿Preguntas?")
    s.vinetas([
        "Todo es reproducible: git clone → pip install -r requirements.txt → Restart &amp; Run All en fase_a_eda, "
        "fase_b_limpieza y fase_c_modelos.",
        "Entregables en <b>entrega/</b>: 3 notebooks, datos_limpios.parquet, informe_p2p3.pdf, presentacion.pdf y los "
        "documentos de cada fase.",
    ], 1.5 * cm, ALTO - 4.5 * cm, ANCHO - 3 * cm, 8 * cm)
    c.setFont("Helvetica", 14)
    c.setFillColor(GRIS)
    for i, (nombre, codigo) in enumerate(INTEGRANTES):
        c.drawString(1.5 * cm, 6.5 * cm - i * 0.8 * cm, f"{nombre} ({codigo})")

    s.guardar()
    print(f"Generado: {(ENTREGA / 'presentacion.pdf').relative_to(RAIZ)} ({s.numero} diapositivas)")


if __name__ == "__main__":
    generar()
