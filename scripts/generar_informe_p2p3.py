"""Genera el informe final del Proyecto 2/3: entrega/informe_p2p3.pdf (6-8 páginas).

Requiere haber ejecutado los notebooks fase_a_eda, fase_b_limpieza y fase_c_modelos.

Uso (desde la raíz del repo):
    python scripts/generar_informe_p2p3.py
"""
from __future__ import annotations

from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image, PageBreak, Paragraph, Spacer, Table, TableStyle

from p2p3_pdf import (ANCHO_UTIL, DESTACADO, ENTREGA, FIG_EDA, FIG_LIMPIEZA, FIG_MODELOS, H1, H2, P, PIE, documento,
                      encabezado, fecha_larga, figura, leer_csv, leer_json, num, pct, tabla, vinetas)

MODELOS = ["Regresión logística", "Random Forest", "Gradient Boosting"]


def _celda_figura(ruta, ancho, pie):
    w, h = ImageReader(str(ruta)).getSize()
    return [Image(str(ruta), width=ancho, height=ancho * h / w), Paragraph(pie, PIE)]


def lado_a_lado(izquierda, derecha, proporcion=0.5):
    ancho_izq = ANCHO_UTIL * proporcion - 0.2 * cm
    ancho_der = ANCHO_UTIL * (1 - proporcion) - 0.2 * cm
    t = Table([[_celda_figura(izquierda[0], ancho_izq, izquierda[1]),
                _celda_figura(derecha[0], ancho_der, derecha[1])]],
              colWidths=[ANCHO_UTIL * proporcion, ANCHO_UTIL * (1 - proporcion)])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return t


def seccion_contexto(eda, res):
    final = res["modelo_final"]
    m = res["metricas_test"][final]
    return [
        Paragraph("1. Contexto del dataset y pregunta de negocio", H1),
        Paragraph(
            f"Trabajamos con el registro oficial de homicidios de la Policía Nacional de Colombia (datos.gov.co), el "
            f"mismo caso de negocio del Proyecto 1. En el P2/3 usamos la <b>versión corregida</b> del dataset, aprobada "
            f"para el curso: {num(eda['registros'])} registros y {num(eda['victimas'])} víctimas entre 2020 y 2025, en "
            f"{num(eda['municipios'])} municipios de {eda['departamentos']} departamentos. A diferencia de la versión del "
            "P1, trae el <b>calendario completo</b> (días 1 a 31) y las fechas ya bien orientadas. Cada fila es un hecho "
            "con su fecha, municipio, zona, sexo de la víctima, arma, modalidad presunta y tipo de delito.", P),
        Paragraph(
            "<b>Pregunta de negocio:</b> <i>con lo que se sabe al registrar un homicidio (dónde, cuándo, contra quién, "
            "con qué arma y el contexto reciente del municipio), ¿podemos anticipar si es un <b>sicariato</b>? Y, a "
            "nivel territorial, ¿qué tipos de municipios existen según su perfil de violencia?</i> El sicariato es el "
            "fenómeno dominante y requiere unidades de investigación especializadas. Además, 3.170 casos llegan con la "
            "modalidad «por establecer»: un modelo permite ordenar esa cola y orientar la respuesta por tipo de territorio.",
            P),
        Paragraph(
            f"<b>Resultado en una frase:</b> en datos que no vio al entrenar, un modelo de {final} acierta el "
            f"{pct(m['accuracy'])} de los casos (una regla trivial acierta el "
            f"{pct(res['metricas_test']['Referencia (siempre sicariato)']['accuracy'])}), con un ROC-AUC de "
            f"{num(m['roc_auc'], 3)} y un F1 de {num(m['f1'], 3)}. El arma, el departamento y el historial del municipio son lo que más "
            "pesa, y los municipios se agrupan en tres perfiles: sicariato predominante, violencia mixta y conflicto "
            "armado.", DESTACADO),
        tabla([
            ["Fase", "Entregable", "Resultado principal"],
            ["A. Análisis exploratorio", "fase_a_eda.ipynb · fase_a_hallazgos.pdf",
             "7 gráficos con insight; violencia estancada, concentrada y con perfiles territoriales"],
            ["B. Limpieza y normalización", "fase_b_limpieza.ipynb · fase_b_decisiones.pdf · datos_limpios.parquet",
             "80.181 filas sin nulos; mojibake reparado; 4 estrategias de imputación; encoding y plan de escalado"],
            ["C. Modelos", "fase_c_modelos.ipynb · fase_c_analisis_modelos.pdf",
             "3 modelos supervisados comparados en test + K-Means; modelo final: Gradient Boosting"],
            ["D. Conclusiones", "informe_p2p3.pdf · presentacion.pdf", "Este informe y la presentación oral"],
        ], [3.6 * cm, 6.4 * cm, ANCHO_UTIL - 10 * cm]),
    ]


def seccion_eda(eda):
    arma, region = eda["tasa_sicariato_arma"], eda["tasa_sicariato_region"]
    return [
        Paragraph("2. Resumen del análisis exploratorio", H1),
        Paragraph(
            "Como el registro casi no tiene variables numéricas, la exploración se hizo en tres niveles: el hecho, el día "
            "(víctimas por día en el país) y el municipio (perfil de los 401 municipios con 30 o más víctimas). Se "
            "revisaron histogramas, boxplots, correlaciones de Pearson y de Spearman, una serie de tiempo, una curva de "
            "Pareto, tasas por categoría y un diagrama de violín.", P),
        Paragraph("Hallazgo 1 — Estancada y concentrada", H2),
        Paragraph(
            f"Desde 2021 hay unas <b>{num(eda['promedio_mensual_desde_2021'])} víctimas por mes</b>, sin tendencia a la "
            f"baja, y <b>{eda['municipios_50pct']} municipios (el 4 %) concentran la mitad</b>. El domingo promedia "
            f"{num(eda['promedio_domingo'], 1)} víctimas, frente a {num(eda['promedio_martes'], 1)} de un martes; los días "
            "atípicos son casi siempre domingos o festivos (Navidad y Año Nuevo, sobre todo). Son outliers reales, no "
            "errores.", P),
        figura(FIG_EDA / "a4_serie_mensual.png", ANCHO_UTIL * 0.9, "Figura 1. Víctimas por mes y media móvil de 12 meses."),
        figura(FIG_EDA / "a5_pareto.png", ANCHO_UTIL * 0.78,
               "Figura 2. Curva de concentración: % acumulado de víctimas por municipio."),
        Paragraph("Hallazgo 2 — El contexto del hecho cambia mucho la probabilidad de sicariato", H2),
        Paragraph(
            f"El sicariato explica el {pct(eda['pct_sicariato'])} de los casos con modalidad conocida (el "
            f"{pct(eda['pct_sicariato_todas_victimas'])} de todas las víctimas, porque 3.170 siguen «por establecer»). "
            "Con arma de fuego el "
            f"{num(arma['FUEGO'])} % de los homicidios son sicariato; con arma blanca, el {num(arma['BLANCA'])} %. La región "
            f"también discrimina (Pacífica {num(region['PACIFICA'])} %, Orinoquía {num(region['ORINOQUIA'])} %), mientras "
            "que la zona no cambia nada por sí sola. Esto respalda el modelo supervisado.", P),
        figura(FIG_EDA / "a6_tasa_sicariato.png", ANCHO_UTIL,
               "Figura 3. Tasa de sicariato según el contexto del hecho (rojo: sobre el promedio; azul: bajo el promedio)."),
        Paragraph("Hallazgo 3 — Perfiles territoriales que la región no captura", H2),
        Paragraph(
            f"En los municipios, el arma de fuego va con el sicariato (Spearman {num(eda['spearman_fuego_sicariato'], 2)}) y "
            f"la ruralidad con el conflicto armado ({num(eda['spearman_rural_conflicto'], 2)}). Pearson y Spearman difieren "
            "en varias parejas, señal de relaciones no lineales, y dentro de una misma región conviven perfiles "
            "opuestos. Por eso se probaron ensambles de árboles y se segmentaron los municipios.", P),
    ]


def seccion_limpieza(lim):
    n = lim["nulos"]
    return [
        Paragraph("3. Técnicas de limpieza y normalización", H1),
        tabla([
            ["Problema", "Técnica aplicada", "Justificación"],
            ["Mojibake (UTF-8 leído como cp1252): «RIÃ‘A», «NARIÃ‘O»", "Reconstrucción de bytes y normalización de "
             "textos", "Unificó 20 municipios con dos nombres, el departamento de Nariño (1.645 víctimas sin región) "
             "y 7 modalidades"],
            [f"{num(lim['duplicados_conservados'])} filas idénticas (14 %)", "Se conservan",
             "Son víctimas distintas (por ejemplo, las 23 del motín de La Modelo); no hay ID de víctima"],
            ["Nulos ocultos y nulos del contexto", "Llave natural (municipio) · moda (sexo) · mediana por municipio "
             "(días desde el último hecho) · KNN k = 5 (víctimas en 30 días)",
             f"Según el tipo de variable; el KNN reduce el error frente a la mediana de {num(n['mediana_mae'], 1)} a "
             f"{num(n['knn_mae'], 1)} víctimas"],
            [f"{num(n['target_desconocido'])} casos con modalidad «POR ESTABLECER»", "No se imputa el target",
             "Se excluyen del entrenamiento y se puntúan con el modelo final"],
            ["Outliers (13-16 % por IQR)", "Se conservan; log1p + RobustScaler",
             "Son ciudades grandes y hechos múltiples reales; se reduce su influencia sin borrarlos"],
            ["Asimetría de hasta 9", "log1p (comparado con Yeo-Johnson)", "Sin parámetros, admite ceros, interpretable"],
            ["Categóricas", "One-Hot drop_first (nominales) · Ordinal (nivel de violencia) · seno/coseno (mes, día)",
             "Sin órdenes falsos; drop_first evita la trampa de las dummies dentro de cada variable y el modelo omite "
             "las dummies de región (combinación lineal de los departamentos); el municipio se resume con variables de "
             "contexto"],
            ["Escalas distintas", "RobustScaler (conteos) · StandardScaler (año, nivel)",
             "Se ajustan en la Fase C solo con el train, dentro del Pipeline"],
        ], [4.2 * cm, 5.6 * cm, ANCHO_UTIL - 9.8 * cm]),
        Spacer(1, 0.2 * cm),
        Paragraph(
            "<b>Variables de contexto sin fuga:</b> como el registro casi no trae números, se construyeron las víctimas del "
            "municipio ese día, los días desde el último homicidio en el municipio, sus víctimas en los 30 días previos y "
            "su historial de víctimas. Ninguna usa la variable objetivo, y nada se aprende del periodo de prueba: el "
            "historial, los cuartiles del nivel de violencia y las imputaciones se calculan solo con los casos anteriores "
            f"a la fecha de corte del split temporal ({fecha_larga(lim['fecha_corte'])}). El resultado es "
            f"<font face='Courier'>datos_limpios.parquet</font>: {num(lim['filas'])} filas, {lim['columnas']} columnas, "
            "cero nulos y la medida de víctimas intacta.", P),
        figura(FIG_LIMPIEZA / "b1_outliers.png", ANCHO_UTIL,
               "Figura 4. Variables de contexto antes (arriba) y después (abajo) de log1p: los outliers se conservan, "
               "pero su influencia baja."),
        Paragraph(
            "<b>Regla anti-fuga:</b> el parquet guarda las variables sin escalar. El escalado se ajusta en la Fase C "
            "dentro de un Pipeline, solo con el conjunto de entrenamiento, después del train_test_split.", DESTACADO),
    ]


def seccion_modelos(res):
    met, final = res["metricas_test"], res["modelo_final"]
    cv = leer_csv("cv_supervisados.csv", index_col=0)
    pe = res["por_establecer"]
    imp = res["importancia_grupos"]
    puntuados = leer_csv("puntuacion_por_establecer.csv")
    alta_por_depto = puntuados[puntuados["prob_sicariato"] >= 0.8].groupby("departamento").size().sort_values()
    depto_top, n_top = alta_por_depto.index[-1], int(alta_por_depto.iloc[-1])
    ref = met["Referencia (siempre sicariato)"]
    comp = res["comparacion_split"]
    m_final, m_log = met[final], met["Regresión logística"]
    casos_otro = res["test"] * (1 - ref["accuracy"])
    menos_fp = round(casos_otro * (m_final["recall_clase_0"] - m_log["recall_clase_0"]), -1)
    return [
        Paragraph("4. Modelos entrenados y comparación de desempeño", H1),
        Paragraph(
            f"<b>Diseño experimental:</b> clasificación binaria con {num(res['registros_supervisados'])} registros "
            f"({pct(res['balance_sicariato'])} sicariato). Un único <b>split temporal 80/20</b> (train_test_split sin "
            "barajar, con los casos ordenados por fecha) se usa para todos los modelos: el train va del "
            f"{fecha_larga(res['periodo_train'][0])} al {fecha_larga(res['periodo_train'][1])} y el test, del "
            f"{fecha_larga(res['periodo_test'][0])} al {fecha_larga(res['periodo_test'][1])}. El preprocesamiento va dentro "
            "de un Pipeline, así que el escalado se aprende solo del train. Los hiperparámetros se eligieron con "
            "RandomizedSearchCV (3 folds agrupados por municipio-día, ROC-AUC) solo en el train, y la estabilidad se midió "
            "con 5 folds. <b>Todas las métricas de la tabla son del conjunto de test.</b>", P),
        tabla([["Modelo (test)", "Accuracy", "Precision", "Recall", "F1", "AUC", "Recall «otro»", "AUC en CV de 5 folds"]] +
              [[m, num(met[m]["accuracy"], 3), num(met[m]["precision"], 3), num(met[m]["recall"], 3),
                num(met[m]["f1"], 3), num(met[m]["roc_auc"], 3), num(met[m]["recall_clase_0"], 3),
                str(cv.loc[m].iloc[2]).replace(".", ",")] for m in MODELOS] +
              [["Referencia: siempre «sicariato»", num(ref["accuracy"], 3), num(ref["precision"], 3), "1,000",
                num(ref["f1"], 3), "0,500", "0,000", "—"]],
              [3.7 * cm] + [1.75 * cm] * 6 + [ANCHO_UTIL - 3.7 * cm - 10.5 * cm]),
        Spacer(1, 0.2 * cm),
        Paragraph(
            "<b>¿Por qué un split temporal?</b> Es el uso real (entrenar con el pasado y aplicar a casos nuevos) y evita una "
            "fuga: con un split aleatorio, el "
            f"{pct(res['filas_test_identicas_a_train_split_aleatorio'] / res['test'])} de las filas de test son copias "
            "exactas de filas de train (víctimas del mismo día, municipio y perfil). Con los mismos hiperparámetros, el "
            "split aleatorio infla el ROC-AUC en "
            + ", ".join(f"{num(100 * comp[m]['optimismo ROC-AUC'], 1)} puntos ({m.lower() if m.startswith('Reg') else m})"
                        for m in MODELOS) + ".", P),
        figura(FIG_MODELOS / "c1_comparacion_metricas.png", ANCHO_UTIL,
               "Figura 5. Métricas de los tres modelos en el test; la línea punteada es la accuracy de la regla trivial."),
        figura(FIG_MODELOS / "c2_matrices_confusion.png", ANCHO_UTIL, "Figura 6. Matrices de confusión (test)."),
        lado_a_lado((FIG_MODELOS / "c3_curvas_roc.png", "Figura 7. Curvas ROC (test)."),
                    (FIG_MODELOS / "c4_importancia_variables.png",
                     "Figura 8. Importancia por permutación agrupada del modelo final."), 0.42),
        Paragraph(f"Modelo elegido: {final}", H2),
        vinetas([
            "<b>Por precisión:</b> el mejor ROC-AUC, F1 y recall «otro» en test, y también el mejor ROC-AUC en la "
            "validación cruzada. Supera a la regresión logística en "
            f"{num(100 * (m_final['roc_auc'] - m_log['roc_auc']), 1)} puntos de ROC-AUC y comete unos {num(menos_fp)} "
            "falsos positivos menos.",
            "<b>Por robustez en el tiempo:</b> con un split aleatorio Random Forest parecía igual o mejor, pero en casos "
            f"futuros pierde más ({num(comp['Random Forest']['optimismo ROC-AUC'], 3)} de AUC frente a "
            f"{num(comp[final]['optimismo ROC-AUC'], 3)}).",
            "<b>Por generalización:</b> su brecha de F1 entre train y test es la mitad de la de Random Forest.",
            "<b>Por velocidad:</b> entrena en segundos y puntúa miles de casos en una fracción de segundo.",
            "<b>Interpretabilidad:</b> media. Se explica con importancia por permutación, y la regresión logística "
            "queda como modelo explicativo de respaldo (odds ratios).",
        ]),
        Paragraph(
            f"<b>¿Qué aprendió?</b> Al desordenar el arma, el ROC-AUC cae {num(imp['Arma'], 2)}; con el departamento cae "
            f"{num(imp['Departamento'], 2)} y con el historial del municipio, "
            f"{num(imp['Historial del municipio'], 2)}. El sexo casi no aporta una vez se conoce el arma. En la "
            f"regresión logística, el arma de fuego multiplica las odds de sicariato por más de 100, y Arauca las reduce "
            "drásticamente, porque allí domina el conflicto armado.", P),
        figura(FIG_MODELOS / "c5_casos_por_establecer.png", ANCHO_UTIL,
               "Figura 9. Probabilidad de sicariato de los casos sin modalidad y casos de prioridad alta por departamento."),
        Paragraph(
            f"<b>Aplicación:</b> de los {num(pe['casos'])} casos con modalidad «POR ESTABLECER», "
            f"{num(pe['prioridad']['Alta (≥ 80 %)'])} quedan con prioridad alta (probabilidad ≥ 80 %), y el modelo espera "
            f"unos {num(pe['sicariatos_esperados'])} sicariatos en total. {depto_top.title()} es el departamento con más "
            f"casos de prioridad alta ({n_top}).", DESTACADO),
    ]


ESTRATEGIA = {
    "Sicariato predominante": "Inteligencia contra estructuras de sicarios y control de armas de fuego",
    "Violencia mixta: riñas y arma blanca": "Prevención de riñas, control del alcohol y rutas de atención a mujeres",
    "Territorios de conflicto armado": "Presencia del Estado y de la Fuerza Pública",
}


def seccion_clustering(res):
    clu = res["clustering"]
    filas = [["Cluster", "N.º munic.", "% víct.", "Rasgos (promedio del grupo)", "Ejemplos", "Estrategia sugerida"]]
    for c in sorted(clu["perfil"], key=lambda c: -c["victimas"]):
        rasgos = (f"{num(c['pct_sicariato'])} % sicariato · {num(c['pct_conflicto'])} % conflicto · "
                  f"{num(c['pct_arma_fuego'])} % arma de fuego · {num(c['pct_rural'])} % rural · "
                  f"{num(c['pct_fin_semana'])} % fin de semana")
        filas.append([c["nombre"], c["municipios"], num(c["% víctimas del grupo"], 1), rasgos, c["ejemplos"],
                      ESTRATEGIA.get(c["nombre"], "")])
    return [
        Paragraph("5. Segmentación de municipios (modelo no supervisado)", H1),
        Paragraph(
            f"Se aplicó K-Means a {clu['municipios']} municipios con 7 variables de perfil (volumen en log, % rural, % "
            "sicariato, % conflicto, % arma de fuego, % mujeres y % fin de semana), estandarizadas con StandardScaler. "
            f"K = {clu['K']} se eligió con el codo, el Silhouette ({num(clu['silhouette_kmeans'], 3)}, casi igual al máximo "
            f"de K = 2) y el Davies-Bouldin ({num(clu['davies_bouldin_kmeans'], 2)}). El jerárquico de Ward llega a "
            f"métricas equivalentes (Silhouette {num(clu['silhouette_ward'], 3)}) y a grupos parecidos (ARI "
            f"{num(clu['ari_kmeans_ward'], 2)}): la segmentación es robusta.", P),
        figura(FIG_MODELOS / "c6_seleccion_k.png", ANCHO_UTIL * 0.85,
               "Figura 10. Elección de K: método del codo, Silhouette y Davies-Bouldin."),
        figura(FIG_MODELOS / "c7_clusters.png", ANCHO_UTIL,
               "Figura 11. Clusters en PCA 2D y perfil estandarizado de cada uno."),
        tabla(filas, [3.0 * cm, 1.4 * cm, 1.5 * cm, 3.6 * cm, 4.0 * cm, ANCHO_UTIL - 13.5 * cm]),
        Spacer(1, 0.15 * cm),
        Paragraph("Lo inesperado: Bogotá y Medellín no quedan con Cali y Barranquilla, sino en el grupo de violencia "
                  "mixta, porque en ellas el sicariato pesa menos del 45 % y las riñas mucho más.", P),
    ]


def seccion_conclusiones(res, lim):
    final = res["modelo_final"]
    m = res["metricas_test"][final]
    mejora_knn = 1 - lim["nulos"]["knn_mae"] / lim["nulos"]["mediana_mae"]
    return [
        Paragraph("6. Conclusiones y posibles mejoras", H1),
        Paragraph("Conclusiones por etapa", H2),
        vinetas([
            "<b>Análisis:</b> la violencia homicida está estancada en unas 1.140 víctimas al mes, concentrada en pocas "
            "ciudades y con perfiles territoriales distintos. El arma y la región cambian mucho la probabilidad de "
            "sicariato.",
            "<b>Limpieza:</b> el mayor problema no eran los nulos sino la codificación de textos, que partía municipios y "
            "dejaba a Nariño sin región. Se resolvió sin perder filas ni víctimas, con imputaciones justificadas y "
            f"validadas (el KNN es {pct(mejora_knn)} más preciso que la mediana) y sin fuga de información: todo lo que "
            "se aprende de los datos sale del periodo de entrenamiento.",
            f"<b>Modelado:</b> los tres modelos superan con amplitud a la referencia trivial en casos futuros. {final} es "
            f"el elegido (accuracy {num(m['accuracy'], 3)}, F1 {num(m['f1'], 3)}, ROC-AUC {num(m['roc_auc'], 3)}), estable "
            "en la validación cruzada, el más robusto en el tiempo y apto para puntuar casos sin modalidad. K-Means aporta "
            "una segmentación de municipios útil para diferenciar estrategias.",
        ]),
        Paragraph("Efectividad y limitaciones", H2),
        vinetas([
            f"El modelo detecta el {pct(m['recall'])} de los sicariatos, con una precisión del {pct(m['precision'])}. Su "
            f"debilidad es la clase «otro»: el {pct(1 - m['recall_clase_0'])} de las riñas, atracos u homicidios de "
            "conflicto se confunden con sicariato, sobre todo cuando hubo arma de fuego.",
            "Las métricas vienen de un único corte temporal (el test es el periodo más reciente, con más sicariato que el "
            "train). Repetir la evaluación con varias fechas de corte (backtesting) daría una idea de su variabilidad.",
            "La modalidad es «presunta» (preliminar), así que el target tiene ruido de etiquetado; y el análisis "
            "describe asociaciones, no causas.",
        ]),
        Paragraph("Posibles mejoras", H2),
        tabla([
            ["Línea", "Propuesta"],
            ["Más datos", "Hora del hecho, población del DANE (para tasas por 100.000 habitantes), antecedentes de la "
             "víctima y relación víctima-agresor, que separarían mejor el sicariato de las riñas con arma de fuego"],
            ["Más features", "Historial del municipio en ventanas móviles (90 y 365 días previos), presencia de grupos "
             "armados y economías ilegales"],
            ["Hiperparámetros", "Búsqueda más amplia (más iteraciones u Optuna), calibración de probabilidades y ajuste "
             "del umbral de decisión según el costo de cada error"],
            ["Otros algoritmos", "LightGBM, XGBoost o CatBoost (categóricas nativas), MLP con datos escalados y "
             "backtesting con varias fechas de corte"],
            ["Clustering", "K = 4 separa el sicariato urbano del rural (Silhouette 0,22); útil si se quiere distinguir "
             "las responsabilidades de la Policía y del Ejército"],
        ], [3.2 * cm, ANCHO_UTIL - 3.2 * cm]),
        Spacer(1, 0.2 * cm),
        Paragraph("<b>Reproducibilidad:</b> git clone (o descomprimir el zip), pip install -r requirements.txt (versiones "
                  "fijas) y Restart &amp; Run All en "
                  "fase_a_eda, fase_b_limpieza y fase_c_modelos (en ese orden). Los PDF se regeneran con los scripts "
                  "de <font face='Courier'>scripts/</font>. El P2/3 no necesita la base de datos: parte del CSV crudo.",
                  P),
    ]


def generar():
    eda, lim, res = leer_json("eda_resumen.json"), leer_json("limpieza_resumen.json"), leer_json("modelos_resumen.json")
    historia = encabezado("¿Podemos anticipar un sicariato? Modelos predictivos sobre los homicidios en Colombia",
                          "Proyecto 2/3 – Análisis, limpieza y modelado")
    historia += (seccion_contexto(eda, res) + seccion_eda(eda) + seccion_limpieza(lim) + [PageBreak()]
                 + seccion_modelos(res) + seccion_clustering(res) + seccion_conclusiones(res, lim))
    documento(ENTREGA / "informe_p2p3.pdf", "Informe final P2/3 - Grupo 1",
              "Proyecto 2/3 · Informe final – Asesinatos en Colombia 2020-2025 · Grupo 1", historia)


if __name__ == "__main__":
    generar()
