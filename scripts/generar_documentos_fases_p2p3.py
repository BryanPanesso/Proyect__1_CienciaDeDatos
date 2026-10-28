"""Genera los documentos breves de las fases A, B y C del Proyecto 2/3.

    entrega/fase_a_hallazgos.pdf          3 hallazgos clave del EDA (1-2 páginas)
    entrega/fase_b_decisiones.pdf         pasos de limpieza y justificación de cada decisión
    entrega/fase_c_analisis_modelos.pdf   comparación de modelos y justificación del modelo final

Requiere haber ejecutado los notebooks fase_a_eda, fase_b_limpieza y fase_c_modelos.

Uso (desde la raíz del repo):
    python scripts/generar_documentos_fases_p2p3.py          # los tres
    python scripts/generar_documentos_fases_p2p3.py a c      # solo algunos
"""
from __future__ import annotations

import sys

from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, Spacer

from p2p3_pdf import (ANCHO_UTIL, DESTACADO, ENTREGA, FIG_EDA, FIG_LIMPIEZA, FIG_MODELOS, H1, H2, P, documento,
                      encabezado, fecha_larga, figura, leer_csv, leer_json, num, pct, tabla, vinetas)


# ---------------------------------------------------------------------------
# Fase A
# ---------------------------------------------------------------------------
def documento_fase_a():
    eda = leer_json("eda_resumen.json")
    anual = eda["victimas_por_anio"]
    arma, region = eda["tasa_sicariato_arma"], eda["tasa_sicariato_region"]
    historia = encabezado("Fase A — Los 3 hallazgos clave del análisis exploratorio",
                          "Proyecto 2/3 · Asesinatos en Colombia 2020-2025")
    historia += [
        Paragraph(
            f"Se exploraron los {num(eda['registros'])} registros ({num(eda['victimas'])} víctimas, "
            f"{num(eda['municipios'])} municipios) del dataset corregido, que ya trae el calendario completo. "
            "Como el registro casi no tiene variables numéricas, la exploración numérica se hizo en tres niveles: "
            "el hecho, el día (víctimas por día en el país) y el municipio (perfil de los 401 municipios con 30 o "
            "más víctimas). El detalle está en <font face='Courier'>entrega/fase_a_eda.ipynb</font>.", P),
        Paragraph("Hallazgo 1. La violencia homicida está estancada en un nivel alto y muy concentrada", H2),
        Paragraph(
            f"Desde 2021 el país registra unas <b>{num(eda['promedio_mensual_desde_2021'])} víctimas por mes</b>, sin "
            f"tendencia a la baja: los totales anuales de 2021 a 2025 se mueven entre {num(min(list(anual.values())[1:]))} "
            f"y {num(max(anual.values()))}. Además, <b>{eda['municipios_50pct']} municipios (el 4 %) acumulan la mitad "
            f"de las víctimas</b> y {eda['municipios_80pct']} llegan al 80 %. El domingo promedia "
            f"{num(eda['promedio_domingo'], 1)} víctimas, frente a {num(eda['promedio_martes'], 1)} de un martes, y de los "
            f"{eda['dias_atipicos_altos']} días atípicos, {eda['dias_atipicos_altos_domingo_o_festivo']} son domingo o festivo.",
            P),
        figura(FIG_EDA / "a4_serie_mensual.png", ANCHO_UTIL * 0.92, "Víctimas por mes y media móvil de 12 meses."),
        Paragraph("<b>Para el negocio:</b> sin un cambio de estrategia la cifra no va a bajar sola, y una política "
                  "focalizada en unas 40 ciudades cubre la mitad del problema.", DESTACADO),
        Paragraph("Hallazgo 2. El sicariato domina y su probabilidad depende mucho del contexto del hecho", H2),
        Paragraph(
            f"El sicariato explica el <b>{pct(eda['pct_sicariato'])}</b> de los {num(eda['casos_modalidad_conocida'])} "
            f"casos con modalidad conocida (el {pct(eda['pct_sicariato_todas_victimas'])} de todas las víctimas, porque "
            f"{num(eda['registros'] - eda['casos_modalidad_conocida'])} siguen «por establecer»). Con arma de fuego, el "
            f"{num(arma['FUEGO'])} % de los homicidios son sicariato; con arma blanca, solo el {num(arma['BLANCA'])} %. "
            f"La región también discrimina (Pacífica {num(region['PACIFICA'])} %, Orinoquía {num(region['ORINOQUIA'])} %), "
            "mientras que la zona urbana o rural no cambia nada por sí sola. Estas diferencias indican que un modelo "
            "puede anticipar el sicariato con la información del registro.", P),
        figura(FIG_EDA / "a6_tasa_sicariato.png", ANCHO_UTIL, "Tasa de sicariato por región, arma, sexo y zona."),
        Paragraph("Hallazgo 3. Los territorios tienen perfiles de violencia que la región no captura", H2),
        Paragraph(
            f"En los municipios, el arma de fuego se asocia con el sicariato (Spearman {num(eda['spearman_fuego_sicariato'], 2)}) "
            f"y la ruralidad con el conflicto armado ({num(eda['spearman_rural_conflicto'], 2)}). Pearson y Spearman "
            "difieren mucho en algunas parejas (sicariato frente a conflicto: −0,57 y −0,22), señal de relaciones no "
            "lineales y de unos pocos territorios extremos. Dentro de la Orinoquía conviven municipios con 0 % y con "
            "78 % de sicariato: la región no basta para describir un territorio.", P),
        Paragraph("<b>Para el negocio:</b> conviene agrupar los municipios por su perfil de violencia (clustering) "
                  "en lugar de planear solo por región.", DESTACADO),
        Paragraph("Qué implica para las fases siguientes", H2),
        vinetas([
            "Nulos ocultos (municipio vacío, sexo «SIN ESTABLECER», modalidad «POR ESTABLECER») y mojibake: se tratan en "
            "la Fase B.",
            "Variables de conteo muy sesgadas y outliers reales (festivos, grandes ciudades): log1p y RobustScaler, "
            "sin eliminar filas.",
            "Relaciones no lineales: se compara un modelo lineal con ensambles de árboles en la Fase C.",
        ]),
    ]
    documento(ENTREGA / "fase_a_hallazgos.pdf", "Fase A - Hallazgos del EDA - Grupo 1",
              "Proyecto 2/3 · Fase A – Hallazgos del análisis exploratorio · Grupo 1", historia)


# ---------------------------------------------------------------------------
# Fase B
# ---------------------------------------------------------------------------
def documento_fase_b():
    lim = leer_json("limpieza_resumen.json")
    nulos, asim = lim["nulos"], lim["asimetria"]
    historia = encabezado("Fase B — Limpieza y normalización: pasos y justificación",
                          "Proyecto 2/3 · Asesinatos en Colombia 2020-2025")
    historia += [
        Paragraph(
            f"El pipeline de <font face='Courier'>entrega/fase_b_limpieza.ipynb</font> parte del CSV crudo y produce "
            f"<font face='Courier'>entrega/datos_limpios.parquet</font>: {num(lim['filas'])} filas (igual que la fuente), "
            f"{num(lim['victimas'])} víctimas (la medida se conserva), {lim['columnas']} columnas y cero nulos. Cada paso "
            "termina con una validación automática (<font face='Courier'>assert</font>).", P),
        Paragraph("1. Diagnóstico y tratamiento", H1),
        tabla([
            ["Problema detectado", "Evidencia", "Decisión", "Por qué"],
            ["Filas idénticas", f"{num(lim['duplicados_conservados'])} (14 %)", "Se conservan",
             "No hay ID de víctima: son víctimas distintas con el mismo perfil. El grupo mayor (23 filas, Bogotá, "
             "21-mar-2020) es el motín de la cárcel La Modelo, con 23 muertos"],
            ["Mojibake (UTF-8 leído como cp1252)", f"{num(lim['mojibake_filas'])} textos; "
             f"{lim['municipios_con_dos_nombres']} municipios con dos nombres; Nariño partido en dos",
             "Reconstrucción de bytes y normalización (mayúsculas, sin tildes, con Ñ)",
             "Sin esto, 1.645 víctimas de Nariño quedaban sin región y 7 modalidades sin categoría"],
            ["Fecha como texto", "Días 1-31; el domingo es el pico", "datetime64, sin invertir día/mes",
             "El dataset corregido ya viene bien orientado (a diferencia del P1)"],
            ["Nombre de columna con espacio inicial (« MODALIDAD PRESUNTA»)", "Nombre irregular",
             "Nombres en snake_case", "Consistencia"],
            ["Códigos DIVIPOLA numéricos", "Enteros", "Se tratan como identificadores", "No son medidas"],
        ], [3.4 * cm, 3.6 * cm, 3.8 * cm, ANCHO_UTIL - 10.8 * cm]),
        Paragraph("2. Valores nulos: cuatro estrategias según el tipo de variable", H1),
        tabla([
            ["Variable", "Nulos", "Estrategia", "Justificación"],
            ["municipio (categórica)", nulos["municipio_llave_natural"], "Llave natural: moda del nombre en el mismo "
             "código DIVIPOLA", "El código 52427 aparece en otras 21 filas como MAGUI; no hay incertidumbre"],
            ["sexo (categórica nominal)", nulos["sexo_moda"], "Moda (MASCULINO)",
             "Solo 2 filas; el 92 % de las víctimas son hombres; la moda no distorsiona"],
            ["dias_desde_ultimo_muni (numérica, asimetría 9)", num(nulos["dias_desde_ultimo_mediana"]),
             "Mediana del propio municipio y, si no existe, mediana global (periodo de entrenamiento)",
             "La media (24 días) se infla con los saltos de años; la mediana (4 días) es robusta"],
            ["victimas_muni_30d (numérica de conteo)", num(nulos["victimas_30d_knn"]),
             "KNN (k = 5) ajustado con el periodo de entrenamiento",
             f"Validado ocultando 2.000 valores conocidos: error medio {num(nulos['knn_mae'], 1)} frente a "
             f"{num(nulos['mediana_mae'], 1)} con la mediana (−{num(100 * (1 - nulos['knn_mae'] / nulos['mediana_mae']))} %)"],
            ["es_sicariato (modalidad «POR ESTABLECER»)", num(nulos["target_desconocido"]), "No se imputa: "
             "target_conocido = 0", "Imputar la etiqueta inventaría datos; se excluyen del entrenamiento y se "
             "puntúan con el modelo final"],
        ], [3.6 * cm, 1.3 * cm, 4.4 * cm, ANCHO_UTIL - 9.3 * cm]),
        Spacer(1, 0.15 * cm),
        Paragraph("Cada imputación deja una columna indicadora (<font face='Courier'>*_imputado</font>) para "
                  "trazabilidad.", P),
        Paragraph(
            f"<b>Sin información del futuro.</b> La Fase C evalúa con un split temporal: el test son los casos desde el "
            f"{fecha_larga(lim['fecha_corte'])}, fecha en la que se acumula el 80 % de los casos con modalidad conocida. Por "
            "eso todo lo que se aprende de los datos se calcula solo con el periodo anterior: el historial de víctimas de "
            "cada municipio (<i>victimas_muni_hist</i>, que reemplaza al total 2020-2025), los cuartiles del nivel de "
            "violencia, las medianas y el KNN de la imputación. Así el conjunto de prueba no influye en ninguna variable.",
            DESTACADO),
        Paragraph("3. Outliers: IQR y Z-score", H1),
        Paragraph(
            f"Con la regla IQR, las variables de contexto tienen entre el 13 % y el 16 % de filas atípicas "
            f"(por ejemplo, {num(lim['outliers']['victimas_muni_hist'])} en <i>victimas_muni_hist</i>); el Z-score marca "
            "menos porque supone normalidad. <b>Se decidió conservarlos todos</b>: son ciudades grandes (Bogotá, Cali, "
            "Barranquilla), hechos múltiples reales (La Modelo; los enfrentamientos de Teorama y Calamar en enero de 2025) "
            "y municipios rurales con hechos esporádicos. Eliminarlos quitaría justo los casos de mayor interés. En "
            "lugar de borrarlos se reduce su influencia con log1p y RobustScaler.", P),
        Paragraph("4. Transformación de variables sesgadas", H1),
        tabla([["Variable", "Asimetría original", "con log1p", "con Yeo-Johnson"]] +
              [[v, num(a["asimetría original"], 2), num(a["asimetría log1p"], 2), num(a["asimetría Yeo-Johnson"], 2)]
               for v, a in asim.items()], [6.2 * cm, 3.4 * cm, 3.4 * cm, ANCHO_UTIL - 13 * cm]),
        Paragraph("Se eligió <b>log1p</b>: reduce la asimetría a menos de 1,5, admite ceros, no tiene parámetros que "
                  "ajustar (Yeo-Johnson estima λ con los datos, con riesgo de fuga si se hace antes del split) y se "
                  "interpreta en términos de «veces más víctimas».", P),
        Paragraph("5. Encoding de variables categóricas", H1),
        tabla([
            ["Variables", "Encoding", "Por qué"],
            ["zona, sexo, categoria_arma, region, departamento (nominales)",
             f"One-Hot con pd.get_dummies(drop_first=True): {lim['encoding']['one_hot_columnas']} columnas",
             "Un entero inventaría un orden falso; drop_first evita la trampa de las dummies dentro de cada variable. "
             "La región es combinación lineal de los departamentos, así que el modelo usa solo las dummies de "
             "departamento"],
            ["nivel_violencia_muni (BAJO < MEDIO < ALTO < MUY ALTO)", "OrdinalEncoder con el orden explícito (0-3)",
             "El orden tiene significado y cabe en una sola columna"],
            ["mes, dia_semana", "Seno y coseno", "Son cíclicas: el domingo queda junto al lunes"],
            ["municipio (1.037 niveles)", "No se codifica", "Se representa con 4 variables numéricas de contexto"],
            ["modalidad, tipo_delito", "No son predictores", "Definen el target: habría fuga de información"],
        ], [5.6 * cm, 5.2 * cm, ANCHO_UTIL - 10.8 * cm]),
        Paragraph("6. Estandarización y normalización", H1),
        Paragraph(
            "Se compararon Z-score (StandardScaler), Min-Max y RobustScaler. Se eligió <b>RobustScaler</b> para los "
            "cuatro conteos en escala log, porque conservan outliers y la mediana y el IQR no se dejan arrastrar; "
            "<b>StandardScaler</b> para el año y el nivel ordinal, de rango acotado. Las dummies, las binarias y las "
            "cíclicas no se escalan, porque ya están en {0, 1} o en [−1, 1]. Min-Max se descartó porque un outlier "
            "comprime el resto de valores cerca de 0.", P),
        Paragraph(
            "<b>Regla anti-fuga:</b> el parquet guarda las variables <u>sin escalar</u>. El escalado elegido se "
            "registra en <font face='Courier'>plan_escalado.json</font> y la Fase C lo aplica dentro de un "
            "<font face='Courier'>Pipeline</font> ajustado solo con el conjunto de entrenamiento, después del "
            "train_test_split.", DESTACADO),
        figura(FIG_LIMPIEZA / "b1_outliers.png", ANCHO_UTIL, "Outliers antes y después de log1p."),
    ]
    documento(ENTREGA / "fase_b_decisiones.pdf", "Fase B - Decisiones de limpieza - Grupo 1",
              "Proyecto 2/3 · Fase B – Limpieza y normalización · Grupo 1", historia)


# ---------------------------------------------------------------------------
# Fase C
# ---------------------------------------------------------------------------
def documento_fase_c():
    res = leer_json("modelos_resumen.json")
    met = res["metricas_test"]
    cv = leer_csv("cv_supervisados.csv", index_col=0)
    clu = res["clustering"]
    modelos = ["Regresión logística", "Random Forest", "Gradient Boosting"]
    final = res["modelo_final"]
    m_final, m_log = met[final], met["Regresión logística"]
    comp = res["comparacion_split"]
    pe = res["por_establecer"]
    imp = res["importancia_grupos"]
    # La accuracy de la referencia trivial es la proporción de sicariatos del test
    casos_otro = res["test"] * (1 - met["Referencia (siempre sicariato)"]["accuracy"])

    def fp(m):
        return casos_otro * (1 - m["recall_clase_0"])

    historia = encabezado("Fase C — Análisis de modelos y modelo final",
                          "Proyecto 2/3 · Asesinatos en Colombia 2020-2025")
    historia += [
        Paragraph(
            f"<b>Problema:</b> clasificación binaria. ¿El homicidio es un sicariato (1) o no (0)? Se usan "
            f"{num(res['registros_supervisados'])} registros con modalidad conocida ({pct(res['balance_sicariato'])} "
            f"sicariato) y {res['n_features']} variables, sin la modalidad ni el tipo de delito (fuga). Hay "
            f"<b>un único split temporal 80/20</b> (train_test_split sin barajar sobre los casos ordenados por fecha) para "
            f"los tres modelos: {num(res['train'])} filas de train, del {fecha_larga(res['periodo_train'][0])} al "
            f"{fecha_larga(res['periodo_train'][1])}, y {num(res['test'])} de test, del "
            f"{fecha_larga(res['periodo_test'][0])} al {fecha_larga(res['periodo_test'][1])}. El escalado se ajusta dentro "
            "del Pipeline solo con el train, y los hiperparámetros se eligen con RandomizedSearchCV (3 folds agrupados por "
            "municipio-día) <b>solo en el train</b>. Todas las métricas son de <b>test</b>.", P),
        Paragraph("1. Tabla comparativa (conjunto de test)", H1),
        tabla([["Modelo", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "Recall «otro»", "Brecha F1 train-test"]] +
              [[m, num(met[m]["accuracy"], 3), num(met[m]["precision"], 3), num(met[m]["recall"], 3),
                num(met[m]["f1"], 3), num(met[m]["roc_auc"], 3), num(met[m]["recall_clase_0"], 3),
                num(met[m]["brecha_f1_train_test"], 3)] for m in modelos] +
              [["Referencia trivial (siempre sicariato)", num(met["Referencia (siempre sicariato)"]["accuracy"], 3),
                num(met["Referencia (siempre sicariato)"]["precision"], 3), "1,000",
                num(met["Referencia (siempre sicariato)"]["f1"], 3), "0,500", "0,000", "—"]],
              [4.2 * cm] + [(ANCHO_UTIL - 4.2 * cm) / 7] * 7),
        Spacer(1, 0.15 * cm),
        tabla([["Validación cruzada, 5 folds en el train"] + list(cv.columns)] +
              [[m] + [str(v).replace(".", ",") for v in cv.loc[m]] for m in modelos],
              [4.2 * cm] + [(ANCHO_UTIL - 4.2 * cm) / 3] * 3),
        Spacer(1, 0.15 * cm),
        tabla([["¿Por qué split temporal?", "ROC-AUC split aleatorio", "ROC-AUC split temporal", "Optimismo del aleatorio"]] +
              [[m, num(comp[m]["ROC-AUC split aleatorio"], 3), num(comp[m]["ROC-AUC split temporal"], 3),
                "+" + num(comp[m]["optimismo ROC-AUC"], 3)] for m in modelos],
              [4.2 * cm] + [(ANCHO_UTIL - 4.2 * cm) / 3] * 3),
        Paragraph(
            f"Con un split aleatorio, {pct(res['filas_test_identicas_a_train_split_aleatorio'] / res['test'])} de las filas "
            "de test son copias exactas de filas de train (víctimas del mismo día, municipio y perfil) y las métricas "
            "salen infladas. El split temporal mide cómo funciona el modelo con casos nuevos.", P),
        figura(FIG_MODELOS / "c2_matrices_confusion.png", ANCHO_UTIL, "Matrices de confusión en el test."),
        Paragraph(f"2. Modelo elegido: {final}", H1),
        vinetas([
            f"<b>Precisión:</b> tiene el mejor ROC-AUC ({num(m_final['roc_auc'], 3)}), F1 ({num(m_final['f1'], 3)}) y "
            f"recall «otro» ({num(m_final['recall_clase_0'], 3)}) en test, y también el mejor ROC-AUC en la validación "
            f"cruzada. Frente a la regresión logística gana "
            f"{num(100 * (m_final['roc_auc'] - m_log['roc_auc']), 1)} puntos de ROC-AUC y comete unos "
            f"{num(round(fp(m_log) - fp(m_final), -1))} falsos positivos menos.",
            f"<b>Robustez en el tiempo:</b> con un split aleatorio Random Forest parecía igual o mejor, pero en casos "
            f"futuros cae más (−{num(comp['Random Forest']['optimismo ROC-AUC'], 3)} frente a "
            f"−{num(comp[final]['optimismo ROC-AUC'], 3)}).",
            "<b>Generalización:</b> su brecha entre train y test es la mitad de la de Random Forest.",
            "<b>Velocidad:</b> entrena en segundos y puntúa miles de casos en una fracción de segundo.",
            "<b>Interpretabilidad:</b> media. Se explica con importancia por permutación agrupada, y la regresión "
            "logística (alta interpretabilidad, odds ratios) se mantiene como modelo explicativo complementario.",
        ]),
        Paragraph(
            f"<b>¿Qué mira el modelo?</b> Al desordenar el arma, el ROC-AUC cae {num(imp['Arma'], 2)}; con el "
            f"departamento cae {num(imp['Departamento'], 2)} y con el historial del municipio, "
            f"{num(imp['Historial del municipio'], 2)}. El sexo de la víctima casi no aporta una vez se conoce el arma. "
            f"<b>Limitación:</b> el {pct(1 - m_final['recall_clase_0'])} de los casos que no son sicariato (riñas o atracos "
            "con arma de fuego) se confunden con él; separarlos requeriría información como la hora o la relación entre "
            "víctima y agresor.", P),
        figura(FIG_MODELOS / "c4_importancia_variables.png", ANCHO_UTIL * 0.8,
               "Importancia por permutación agrupada del modelo final."),
        Paragraph(
            f"<b>Aplicación:</b> el modelo puntuó los {num(pe['casos'])} casos con modalidad «POR ESTABLECER»: "
            f"{num(pe['prioridad']['Alta (≥ 80 %)'])} quedan con prioridad alta (probabilidad ≥ 80 %) y se esperan unos "
            f"{num(pe['sicariatos_esperados'])} sicariatos en total. Esto permite ordenar la cola de investigación.",
            DESTACADO),
        Paragraph("3. Modelo no supervisado: segmentación de municipios", H1),
        Paragraph(
            f"K-Means sobre el perfil de {clu['municipios']} municipios (7 variables escaladas con StandardScaler). Se "
            f"eligió K = {clu['K']} con el codo, el Silhouette ({num(clu['silhouette_kmeans'], 3)}, casi igual al "
            f"máximo de K = 2) y el Davies-Bouldin ({num(clu['davies_bouldin_kmeans'], 2)}). El clustering jerárquico "
            f"de Ward obtiene métricas equivalentes (Silhouette {num(clu['silhouette_ward'], 3)}, Davies-Bouldin "
            f"{num(clu['davies_bouldin_ward'], 2)}) y coincide en gran parte (ARI {num(clu['ari_kmeans_ward'], 2)}), "
            "señal de que los grupos son robustos.", P),
        tabla([["Cluster", "N.º munic.", "% víctimas", "% sicariato", "% conflicto", "% rural", "Ejemplos"]] +
              [[c["nombre"], c["municipios"], num(c["% víctimas del grupo"], 1), num(c["pct_sicariato"], 1),
                num(c["pct_conflicto"], 1), num(c["pct_rural"], 1), c["ejemplos"]] for c in clu["perfil"]],
              [3.6 * cm, 1.6 * cm, 1.6 * cm, 1.7 * cm, 1.7 * cm, 1.4 * cm, ANCHO_UTIL - 11.6 * cm]),
        Spacer(1, 0.15 * cm),
        Paragraph("Cada grupo pide una estrategia distinta: inteligencia contra estructuras de sicarios y control de "
                  "armas de fuego; prevención de riñas y atención a mujeres los fines de semana; y presencia del Estado "
                  "en los territorios de conflicto (Arauca, Catatumbo).", P),
    ]
    documento(ENTREGA / "fase_c_analisis_modelos.pdf", "Fase C - Análisis de modelos - Grupo 1",
              "Proyecto 2/3 · Fase C – Modelos predictivos · Grupo 1", historia)


DOCUMENTOS = {"a": documento_fase_a, "b": documento_fase_b, "c": documento_fase_c}

if __name__ == "__main__":
    for clave in (sys.argv[1:] or DOCUMENTOS):
        DOCUMENTOS[clave.lower()]()
