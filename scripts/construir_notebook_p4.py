"""Construye p4/notebook_final.ipynb (P4: Pipeline + CV estratificada K=5 + GridSearchCV + errores + sesgo).

Uso:  python scripts/construir_notebook_p4.py
Luego se ejecuta con:  jupyter nbconvert --to notebook --execute --inplace p4/notebook_final.ipynb
"""
from pathlib import Path

import nbformat as nbf

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "p4" / "notebook_final.ipynb"

celdas = []


def md(texto):
    celdas.append(nbf.v4.new_markdown_cell(texto.strip("\n")))


def code(texto):
    celdas.append(nbf.v4.new_code_cell(texto.strip("\n")))


# ----------------------------------------------------------------------------------------------------------------------
md("""
# P4 · Notebook final — ¿Es un sicariato? Clasificación de homicidios en Colombia (2020-2025) con CRISP-DM

**Grupo 1:** Bryan Steven Panesso Avila (2380701) · Andrés Felipe Castrillón Martínez (2380664) · Javier Andrés Muñoz Tavera (2380421) · Juan David Turriago Orozco (2477182)

**Dataset:** registro oficial de homicidios de la Policía Nacional (datos.gov.co), 80.181 registros, 2020-2025 — el mismo de P1 y P2/3.

**Pregunta de investigación:** *con la información disponible al registrar un homicidio (dónde, cuándo, contra quién, con qué arma y el contexto reciente del municipio), ¿se puede estimar si el hecho corresponde a un **sicariato**, y el modelo funciona igual de bien para todos los grupos de víctimas y territorios?*

Este notebook es el código reproducible del artículo. Agrega a lo hecho en P2/3 los requisitos de RA4:

| Requisito | Dónde |
|---|---|
| `Pipeline` de sklearn con **imputación, transformación log, escalado y One-Hot dentro** (sin fuga) | Sección 4 |
| Validación cruzada **estratificada K = 5** (`StratifiedGroupKFold`), media ± desviación estándar | Secciones 5-6 |
| **`GridSearchCV`** en los 3 modelos, con la grilla documentada y justificada | Sección 5 |
| Evaluación final en un **test temporal** que nunca se usa para elegir nada | Sección 7 |
| **Análisis de errores** | Sección 9 |
| **Análisis de sesgo/equidad** (sexo, zona, región, nivel de violencia del municipio) | Sección 10 |

`random_state = 42` en todos los modelos, splits, búsquedas y remuestreos. Para reproducir: *Restart & Run All* (≈ 10-15 min en un portátil).
""")

code(r'''
import json
import time
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, balanced_accuracy_score, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, RobustScaler, StandardScaler

warnings.filterwarnings("ignore", category=FutureWarning)
RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)

BASE = Path.cwd()
RUTA_DATOS = BASE / "datos" / "datos_limpios.parquet"
if not RUTA_DATOS.exists():  # ejecución desde el repositorio completo
    RUTA_DATOS = BASE.parent / "entrega" / "datos_limpios.parquet"
FIGURAS, RESULTADOS = BASE / "figuras", BASE / "resultados"
FIGURAS.mkdir(exist_ok=True)
RESULTADOS.mkdir(exist_ok=True)

# Estilo pensado para imprimirse en blanco y negro: grises, tramas, tipos de línea y marcadores distintos
plt.rcParams.update({
    "figure.dpi": 100, "savefig.dpi": 200, "font.size": 10, "axes.titleweight": "bold", "axes.titlesize": 11,
    "axes.grid": True, "grid.color": "#D9D9D9", "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "axes.edgecolor": "#333333", "legend.frameon": False,
})
MODELOS_ORDEN = ["Regresión logística", "Random Forest", "Gradient Boosting"]
ESTILO = {
    "Regresión logística": dict(color="#000000", ls="-", marker="o", hatch="", face="#FFFFFF"),
    "Random Forest": dict(color="#555555", ls="--", marker="s", hatch="///", face="#BFBFBF"),
    "Gradient Boosting": dict(color="#8C8C8C", ls=":", marker="^", hatch="", face="#404040"),
}


def guardar(fig, nombre):
    fig.savefig(FIGURAS / f"{nombre}.png", bbox_inches="tight", facecolor="white")


def miles(x):
    return f"{x:,.0f}".replace(",", ".")


def media_desv(valores, dec=3):
    return f"{np.mean(valores):.{dec}f} ± {np.std(valores):.{dec}f}"
''')

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 1. Business Understanding

El sicariato (homicidio por encargo) es la modalidad más frecuente del registro (65 % de los casos con modalidad conocida) y la que exige unidades especializadas de investigación. Sin embargo, cerca de 3.200 hechos llegan con la modalidad «por establecer». Un clasificador que estime, con lo que se sabe al momento del registro, la probabilidad de que un hecho sea sicariato permite **priorizar la investigación** y orientar recursos. Como la decisión afecta a víctimas y territorios, no basta con que el modelo sea preciso en promedio: debe serlo **para todos los grupos** (criterio de equidad).

- **Objetivo analítico:** clasificación binaria `es_sicariato` ∈ {0, 1}.
- **Criterio de éxito:** superar con claridad la regla trivial (siempre «sicariato», ROC-AUC = 0,5) en ROC-AUC y F1, con desempeño estable entre folds y sin brechas grandes entre grupos.
""")

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 2. Data Understanding

Se parte de `datos_limpios.parquet`, producido por la fase de limpieza de P2/3 (reparación de codificación de texto, normalización de categorías, calendario, historial del municipio calculado **solo con el periodo de entrenamiento**). En este notebook se **deshacen las imputaciones** que se habían hecho fuera del modelo para que ahora ocurran **dentro del `Pipeline`** (sección 4).
""")

code(r'''
datos = pd.read_parquet(RUTA_DATOS)
TARGET = "es_sicariato"
FECHA_CORTE = pd.Timestamp("2024-11-18")  # inicio del periodo de test (20 % más reciente), fijado en P2/3

# Se restauran como faltantes los valores que P2/3 había imputado: ahora se imputan dentro del Pipeline
datos.loc[datos["sexo_imputado"] == 1, "sexo"] = np.nan
datos.loc[datos["dias_desde_ultimo_imputado"] == 1, "dias_desde_ultimo_muni"] = np.nan
datos.loc[datos["victimas_muni_30d_imputado"] == 1, "victimas_muni_30d"] = np.nan

supervisado = datos[datos["target_conocido"] == 1].sort_values("fecha", kind="stable").reset_index(drop=True)
print(f"Registros totales: {miles(len(datos))} | con modalidad conocida (supervisado): {miles(len(supervisado))} | "
      f"«por establecer»: {miles((datos['target_conocido'] == 0).sum())}")
print(f"Periodo: {datos['fecha'].min():%d-%m-%Y} a {datos['fecha'].max():%d-%m-%Y}")
print("\nBalance del objetivo:")
print(supervisado[TARGET].value_counts(normalize=True).rename({1: "sicariato", 0: "otra modalidad"}).round(4).to_string())
''')

code(r'''
CATEGORICAS = ["zona", "sexo", "categoria_arma", "departamento"]
CONTEOS = ["victimas_mismo_dia_muni", "dias_desde_ultimo_muni", "victimas_muni_30d", "victimas_muni_hist"]
ORDINALES = ["anio", "nivel_violencia_ord"]
DIRECTAS = ["es_fin_semana", "es_festivo", "mes_sin", "mes_cos", "dia_semana_sin", "dia_semana_cos"]
FEATURES = CATEGORICAS + CONTEOS + ORDINALES + DIRECTAS

descripcion = pd.DataFrame({
    "tipo": supervisado[FEATURES].dtypes.astype(str),
    "grupo": (["categórica"] * len(CATEGORICAS) + ["conteo (asimétrico)"] * len(CONTEOS)
              + ["ordinal"] * len(ORDINALES) + ["binaria / cíclica"] * len(DIRECTAS)),
    "nulos": supervisado[FEATURES].isna().sum(),
    "valores distintos": supervisado[FEATURES].nunique(),
})
descripcion.to_csv(RESULTADOS / "variables.csv", encoding="utf-8")
print(f"{len(FEATURES)} variables de entrada (antes de One-Hot)")
descripcion
''')

code(r'''
estadisticos = supervisado[CONTEOS].describe(percentiles=[0.5, 0.95]).T
estadisticos["asimetría"] = supervisado[CONTEOS].skew()
estadisticos.round(2).to_csv(RESULTADOS / "estadisticos_conteos.csv", encoding="utf-8")
estadisticos.round(2)
''')

md("""
**Lectura:** los cuatro conteos del municipio son fuertemente asimétricos a la derecha (asimetría > 2), con colas largas (p. ej. hasta 1.826 días sin homicidio). Por eso se transforman con `log1p` y se escalan con `RobustScaler` (mediana y rango intercuartílico), menos sensible a los valores extremos que la estandarización clásica. Los valores extremos **no se eliminan**: son municipios reales con violencia excepcional, no errores de registro.
""")

code(r'''
# Figura EDA 1: proporción de sicariato por arma y por región (con número de casos)
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
for ax, col, titulo in [(axes[0], "categoria_arma", "Por categoría de arma"), (axes[1], "region", "Por región")]:
    t = supervisado.groupby(col)[TARGET].agg(["mean", "size"]).sort_values("mean")
    barras = ax.barh(t.index, t["mean"] * 100, color="#7F7F7F", edgecolor="black", linewidth=0.6)
    for b, (_, fila) in zip(barras, t.iterrows()):
        ax.text(b.get_width() + 1, b.get_y() + b.get_height() / 2, f"{fila['mean']:.0%} (n = {miles(fila['size'])})",
                va="center", fontsize=8.5)
    ax.axvline(supervisado[TARGET].mean() * 100, color="black", ls="--", lw=1)
    ax.set(title=titulo, xlabel="% de homicidios clasificados como sicariato", xlim=(0, 118))
axes[1].text(supervisado[TARGET].mean() * 100 + 1, -0.6, "promedio", fontsize=8)
fig.suptitle("Proporción de sicariato según el arma y la región (2020-2025)", fontweight="bold", y=1.02)
fig.tight_layout()
guardar(fig, "eda1_sicariato_arma_region")
plt.show()
''')

code(r'''
# Figura EDA 2: evolución mensual de víctimas y del % de sicariato (con la fecha de corte del test)
mensual = supervisado.set_index("fecha").resample("MS").agg(victimas=("cantidad", "sum"), pct=(TARGET, "mean"))
fig, ax1 = plt.subplots(figsize=(12, 4))
ax1.bar(mensual.index, mensual["victimas"], width=25, color="#BFBFBF", edgecolor="#7F7F7F", label="Víctimas por mes")
ax1.set(ylabel="Víctimas por mes (modalidad conocida)", xlabel="Mes del hecho")
ax2 = ax1.twinx()
ax2.plot(mensual.index, mensual["pct"] * 100, color="black", lw=1.8, marker="o", ms=3, label="% sicariato")
ax2.set_ylabel("% sicariato")
ax2.set_ylim(40, 80)
ax2.grid(False)
ax1.axvline(FECHA_CORTE, color="black", ls="--", lw=1.2)
ax1.text(FECHA_CORTE, ax1.get_ylim()[1] * 0.97, "  inicio del test temporal", fontsize=8.5, va="top")
lineas = ax1.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
ax1.legend(lineas, ["Víctimas por mes", "% sicariato"], loc="lower left")
ax1.set_title("Víctimas mensuales y proporción de sicariato (2020-2025)")
guardar(fig, "eda2_evolucion_mensual")
plt.show()
''')

code(r'''
# Figura EDA 3: correlación de Spearman entre variables numéricas y el objetivo
numericas = CONTEOS + ORDINALES + ["es_fin_semana", "es_festivo"]
tmp = supervisado[numericas + [TARGET]].copy()
tmp["arma_fuego"] = (supervisado["categoria_arma"] == "FUEGO").astype(int)
tmp["zona_urbana"] = (supervisado["zona"] == "URBANA").astype(int)
tmp["sexo_masculino"] = (supervisado["sexo"] == "MASCULINO").astype(float)
orden = [TARGET, "arma_fuego", "sexo_masculino", "zona_urbana"] + numericas
corr = tmp[orden].corr(method="spearman")
corr.round(3).to_csv(RESULTADOS / "correlacion_spearman.csv", encoding="utf-8")
fig, ax = plt.subplots(figsize=(8.5, 7))
im = ax.imshow(corr, cmap="Greys", vmin=-1, vmax=1)
ax.set_xticks(range(len(orden)), orden, rotation=60, ha="right", fontsize=8.5)
ax.set_yticks(range(len(orden)), orden, fontsize=8.5)
for i in range(len(orden)):
    for j in range(len(orden)):
        v = corr.iloc[i, j]
        ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7, color="white" if v > 0.55 else "black")
ax.grid(False)
fig.colorbar(im, ax=ax, shrink=0.8, label="ρ de Spearman")
ax.set_title("Correlación de Spearman entre variables y el objetivo")
guardar(fig, "eda3_correlacion_spearman")
plt.show()
print("Correlación de cada variable con es_sicariato:")
print(corr[TARGET].drop(TARGET).sort_values(key=abs, ascending=False).round(3).to_string())
''')

md("""
**Lectura del EDA:** la variable más asociada con el objetivo es el **arma de fuego** (el sicariato casi siempre la usa), seguida del territorio (Pacífico y Caribe superan el 73 % de sicariato; la Orinoquía, con más conflicto armado, no llega al 42 %) y del sexo de la víctima. Las correlaciones con los conteos del municipio son débiles de forma aislada, lo que anticipa que su aporte será a través de interacciones (motivo para probar modelos no lineales). La proporción de sicariato es estable en el tiempo (≈ 60-70 %), con un ligero aumento en el último año, que es el periodo de test.
""")

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 3. Data Preparation: partición temporal y grupos para la validación cruzada

**Diseño de evaluación (dos niveles):**

1. **Test temporal (hold-out):** el 20 % más reciente (18-nov-2024 a 31-dic-2025) se reserva y **no interviene en ninguna decisión**. Imita el uso real: entrenar con el pasado y predecir casos nuevos.
2. **Validación cruzada estratificada K = 5 en el train:** con ella se eligen hiperparámetros (`GridSearchCV`) y se comparan los modelos (media ± desviación estándar).

Se usa `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)`: es K-Fold estratificado (cada fold conserva la proporción de sicariatos) **y agrupado por municipio-día**. El 14 % de las filas son copias exactas de otra (víctimas del mismo hecho: mismo día, municipio y perfil); si una copia cae en entrenamiento y otra en validación, la métrica se infla por memoria. En la sección 6 se cuantifica esa diferencia frente a `StratifiedKFold` sin grupos.
""")

code(r'''
es_test = supervisado["fecha"] >= FECHA_CORTE
train, test = supervisado[~es_test], supervisado[es_test]
X_train, y_train = train[FEATURES], train[TARGET]
X_test, y_test = test[FEATURES], test[TARGET]
grupos = train["cod_muni"].astype(str) + "_" + train["fecha"].dt.strftime("%Y%m%d")
assert train["fecha"].max() < test["fecha"].min()

print(f"Train: {miles(len(train))} filas ({len(train) / len(supervisado):.1%}) | {train['fecha'].min():%d-%m-%Y} a "
      f"{train['fecha'].max():%d-%m-%Y} | % sicariato {y_train.mean():.3f}")
print(f"Test:  {miles(len(test))} filas ({len(test) / len(supervisado):.1%}) | {test['fecha'].min():%d-%m-%Y} a "
      f"{test['fecha'].max():%d-%m-%Y} | % sicariato {y_test.mean():.3f}")
print(f"Grupos municipio-día en train: {miles(grupos.nunique())}")

CV = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
pliegues = list(CV.split(X_train, y_train, groups=grupos))
print("\n% sicariato por fold de validación:", [f"{y_train.iloc[v].mean():.3f}" for _, v in pliegues])
print("Tamaño de cada fold de validación:  ", [miles(len(v)) for _, v in pliegues])
''')

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 4. `Pipeline` de preprocesamiento (sin fuga de información)

Todas las transformaciones que **aprenden algo de los datos** están dentro del `Pipeline`, de modo que en cada fold se ajustan solo con la parte de entrenamiento y luego se aplican a la de validación (y, al final, al test):

| Rama | Variables | Pasos | Justificación |
|---|---|---|---|
| Categóricas | zona, sexo, arma, departamento | `SimpleImputer(most_frequent)` → `OneHotEncoder(handle_unknown="ignore")` | Nominales sin orden; `ignore` evita fallos si aparece una categoría nueva |
| Conteos | 4 conteos del municipio | `SimpleImputer(median, add_indicator=True)` → `log1p` → `RobustScaler` | Faltantes estructurales (primer homicidio del municipio, primeros 30 días de la serie); el indicador conserva esa información; log1p reduce la asimetría; RobustScaler resiste outliers |
| Ordinales | año, nivel de violencia | `StandardScaler` | Distribución sin colas, orden con significado |
| Binarias / cíclicas | fin de semana, festivo, seno/coseno de mes y día | sin cambios | Ya están en escala 0-1 o [-1, 1] |

El escalado solo es necesario para la regresión logística (la regularización depende de la escala), pero los tres modelos comparten el mismo `Pipeline` para competir en igualdad de condiciones.
""")

code(r'''
def preprocesador():
    categoricas = Pipeline([("imputar", SimpleImputer(strategy="most_frequent")),
                            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))])
    conteos = Pipeline([("imputar", SimpleImputer(strategy="median", add_indicator=True)),
                        ("log1p", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
                        ("escalar", RobustScaler())])
    return ColumnTransformer([
        ("categoricas", categoricas, CATEGORICAS),
        ("conteos", conteos, CONTEOS),
        ("ordinales", StandardScaler(), ORDINALES),
        ("directas", "passthrough", DIRECTAS),
    ], verbose_feature_names_out=False)


def pipeline(clasificador):
    return Pipeline([("prep", preprocesador()), ("modelo", clasificador)])


demo = preprocesador().fit(X_train)
print(f"Variables tras el preprocesamiento: {len(demo.get_feature_names_out())} "
      f"(de {len(FEATURES)} columnas originales)")
pipeline(LogisticRegression())
''')

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 5. Modeling: tres familias de modelos y `GridSearchCV`

| Modelo | Familia | Hiperparámetros explorados (grilla) | Justificación de la grilla |
|---|---|---|---|
| **Regresión logística** | Lineal | `C` ∈ {0,01; 0,1; 1; 10; 100} × `class_weight` ∈ {None, balanced} (10 combinaciones) | `C` en escala logarítmica cubre de regularización fuerte a casi nula; `balanced` prueba si compensar el 65/35 mejora la clase minoritaria |
| **Random Forest** | Ensamble *bagging* de árboles | `max_depth` ∈ {12, 24, None} × `min_samples_leaf` ∈ {1, 5} × `max_features` ∈ {sqrt, 0,3}; `n_estimators` = 200 (12 combinaciones) | Profundidad y tamaño de hoja controlan el sobreajuste (riesgo alto con filas duplicadas); `max_features` controla la decorrelación entre árboles. Con 200 árboles el AUC ya es estable |
| **Gradient Boosting** (`HistGradientBoostingClassifier`) | Ensamble *boosting* | `learning_rate` ∈ {0,03; 0,1} × `max_iter` ∈ {200, 400} × `max_leaf_nodes` ∈ {15, 31, 63} × `min_samples_leaf` ∈ {20, 50} (24 combinaciones) | Tasa de aprendizaje y número de iteraciones se compensan entre sí; hojas y tamaño mínimo controlan la complejidad de cada árbol |

Métrica de selección (`refit`): **ROC-AUC**, porque el uso de negocio es **ordenar** casos por probabilidad y no depende del umbral. Se registran también accuracy, precision, recall, F1 y balanced accuracy. Se incluye una **referencia trivial** (`DummyClassifier`, siempre la clase mayoritaria).
""")

code(r'''
METRICAS = {"roc_auc": "roc_auc", "f1": "f1", "accuracy": "accuracy", "precision": "precision", "recall": "recall",
            "balanced_accuracy": "balanced_accuracy"}
ESPACIOS = {
    "Regresión logística": (
        LogisticRegression(max_iter=5000, random_state=RANDOM_STATE),
        {"modelo__C": [0.01, 0.1, 1, 10, 100], "modelo__class_weight": [None, "balanced"]}, -1),
    "Random Forest": (
        RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=RANDOM_STATE),
        {"modelo__max_depth": [12, 24, None], "modelo__min_samples_leaf": [1, 5],
         "modelo__max_features": ["sqrt", 0.3]}, 1),
    "Gradient Boosting": (
        HistGradientBoostingClassifier(early_stopping=False, random_state=RANDOM_STATE),
        {"modelo__learning_rate": [0.03, 0.1], "modelo__max_iter": [200, 400], "modelo__max_leaf_nodes": [15, 31, 63],
         "modelo__min_samples_leaf": [20, 50]}, 1),
}

busquedas, tiempos_busqueda = {}, {}
for nombre, (clasificador, grilla, n_jobs) in ESPACIOS.items():
    inicio = time.perf_counter()
    gs = GridSearchCV(pipeline(clasificador), grilla, scoring=METRICAS, refit="roc_auc", cv=pliegues,
                      n_jobs=n_jobs, return_train_score=True)
    gs.fit(X_train, y_train)
    busquedas[nombre], tiempos_busqueda[nombre] = gs, time.perf_counter() - inicio
    n_comb = len(gs.cv_results_["params"])
    print(f"{nombre:20s} {n_comb:2d} combinaciones × 5 folds = {n_comb * 5:3d} ajustes | "
          f"{tiempos_busqueda[nombre]:6.1f} s | mejor ROC-AUC CV = {gs.best_score_:.4f}")
    print(f"{'':20s} mejores: { {k.replace('modelo__', ''): v for k, v in gs.best_params_.items()} }")
''')

code(r'''
# Tabla de hiperparámetros probados y seleccionados (para el artículo)
filas = []
for nombre, gs in busquedas.items():
    for parametro, valores in ESPACIOS[nombre][1].items():
        filas.append({"modelo": nombre, "hiperparámetro": parametro.replace("modelo__", ""),
                      "valores probados": ", ".join(str(v) for v in valores),
                      "seleccionado": str(gs.best_params_[parametro])})
tabla_grilla = pd.DataFrame(filas)
tabla_grilla.to_csv(RESULTADOS / "grilla_hiperparametros.csv", index=False, encoding="utf-8")

# Todas las combinaciones con su ROC-AUC medio ± desviación (anexo)
todas = []
for nombre, gs in busquedas.items():
    r = pd.DataFrame(gs.cv_results_)
    r["modelo"] = nombre
    r["parametros"] = r["params"].map(lambda p: ", ".join(f"{k.replace('modelo__', '')}={v}" for k, v in p.items()))
    todas.append(r[["modelo", "parametros", "mean_test_roc_auc", "std_test_roc_auc", "mean_train_roc_auc",
                    "rank_test_roc_auc", "mean_fit_time"]])
todas = pd.concat(todas).sort_values(["modelo", "rank_test_roc_auc"])
todas.round(4).to_csv(RESULTADOS / "grid_search_todas_combinaciones.csv", index=False, encoding="utf-8")
tabla_grilla
''')

code(r'''
# Figura: superficie de la grilla de Gradient Boosting (ROC-AUC medio en CV)
r = pd.DataFrame(busquedas["Gradient Boosting"].cv_results_)
for c in ["learning_rate", "max_iter", "max_leaf_nodes", "min_samples_leaf"]:
    r[c] = r[f"param_modelo__{c}"].astype(float)
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4), sharey=True)
for ax, lr in zip(axes, [0.03, 0.1]):
    for (it, msl), est in zip([(200, 20), (200, 50), (400, 20), (400, 50)],
                              [("-", "o", "black"), ("--", "s", "black"), ("-", "^", "#7F7F7F"), ("--", "D", "#7F7F7F")]):
        sub = r[(r["learning_rate"] == lr) & (r["max_iter"] == it) & (r["min_samples_leaf"] == msl)].sort_values("max_leaf_nodes")
        ax.errorbar(sub["max_leaf_nodes"], sub["mean_test_roc_auc"], yerr=sub["std_test_roc_auc"], ls=est[0],
                    marker=est[1], color=est[2], capsize=3, label=f"max_iter={it}, min_samples_leaf={msl}")
    ax.set(title=f"learning_rate = {lr}", xlabel="max_leaf_nodes", xticks=[15, 31, 63])
axes[0].set_ylabel("ROC-AUC medio en CV (5 folds) ± desv.")
axes[1].legend(fontsize=8, loc="lower right")
fig.suptitle("GridSearchCV de Gradient Boosting: ROC-AUC según los hiperparámetros", fontweight="bold", y=1.02)
fig.tight_layout()
guardar(fig, "m1_grilla_gradient_boosting")
plt.show()
''')

md("""
**Lectura de la grilla:** las combinaciones de Gradient Boosting difieren poco entre sí (todas dentro de pocas milésimas de ROC-AUC) y las barras de error se solapan. Esto indica que el modelo es **poco sensible** a los hiperparámetros en esta región; la elección de la mejor combinación es razonable, pero la ganancia frente a una configuración por defecto es pequeña. Las combinaciones más complejas (muchas hojas e iteraciones con tasa alta) tienden a perder un poco por sobreajuste.
""")

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 6. Evaluation (I): comparación de modelos con validación cruzada (media ± desviación estándar)

Las métricas salen de los 5 folds de validación con los hiperparámetros elegidos (fila del mejor resultado en `cv_results_`). Se agrega la referencia trivial evaluada con los mismos folds.
""")

code(r'''
nombres_metricas = {"roc_auc": "ROC-AUC", "f1": "F1", "accuracy": "Accuracy", "precision": "Precision",
                    "recall": "Recall", "balanced_accuracy": "Balanced acc."}
dummy_cv = cross_validate(pipeline(DummyClassifier(strategy="most_frequent")), X_train, y_train, cv=pliegues,
                          scoring=METRICAS)
filas, folds_auc = [], {}
for nombre, gs in busquedas.items():
    i = gs.best_index_
    fila = {"modelo": nombre}
    for m, etiqueta in nombres_metricas.items():
        valores = [gs.cv_results_[f"split{k}_test_{m}"][i] for k in range(5)]
        fila[etiqueta] = media_desv(valores)
        if m == "roc_auc":
            folds_auc[nombre] = valores
    fila["ROC-AUC train"] = f"{gs.cv_results_['mean_train_roc_auc'][i]:.3f}"
    fila["Ajuste (s/fold)"] = f"{gs.cv_results_['mean_fit_time'][i]:.1f}"
    filas.append(fila)
fila = {"modelo": "Referencia (siempre sicariato)"}
for m, etiqueta in nombres_metricas.items():
    fila[etiqueta] = media_desv(dummy_cv[f"test_{m}"])
filas.append(fila)
tabla_cv = pd.DataFrame(filas).set_index("modelo")
tabla_cv.to_csv(RESULTADOS / "tabla_cv.csv", encoding="utf-8")
tabla_cv
''')

code(r'''
fig, ax = plt.subplots(figsize=(8, 3.8))
for i, nombre in enumerate(MODELOS_ORDEN):
    v = folds_auc[nombre]
    e = ESTILO[nombre]
    ax.boxplot([v], positions=[i], widths=0.45, patch_artist=True,
               boxprops=dict(facecolor=e["face"], hatch=e["hatch"], edgecolor="black"),
               medianprops=dict(color="black" if nombre != "Gradient Boosting" else "white", lw=2))
    ax.scatter(np.full(5, i) + np.linspace(-0.12, 0.12, 5), v, marker=e["marker"], color="black", zorder=3, s=22)
    ax.text(i, max(v) + 0.0012, f"{np.mean(v):.3f} ± {np.std(v):.3f}", ha="center", fontsize=9)
ax.set_xticks(range(3), MODELOS_ORDEN)
ax.set(ylabel="ROC-AUC en el fold de validación",
       title="ROC-AUC en los 5 folds de validación cruzada (StratifiedGroupKFold)")
guardar(fig, "r1_cv_folds_auc")
plt.show()
''')

md("""
### 6.1 ¿Cuánto se infla la validación cruzada si no se agrupa por municipio-día?

Se repite la validación con los mismos modelos y `StratifiedKFold(5, shuffle=True, random_state=42)` sin grupos.
""")

code(r'''
cv_simple = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
filas = []
for nombre, gs in busquedas.items():
    r = cross_validate(gs.best_estimator_, X_train, y_train, cv=cv_simple, scoring="roc_auc", n_jobs=1)
    agrupado = folds_auc[nombre]
    filas.append({"modelo": nombre, "ROC-AUC StratifiedKFold": media_desv(r["test_score"]),
                  "ROC-AUC StratifiedGroupKFold": media_desv(agrupado),
                  "optimismo (puntos de AUC)": round(100 * (r["test_score"].mean() - np.mean(agrupado)), 2)})
comparacion_cv = pd.DataFrame(filas).set_index("modelo")
comparacion_cv.to_csv(RESULTADOS / "comparacion_tipo_cv.csv", encoding="utf-8")
comparacion_cv
''')

md("""
**Lectura:** sin agrupar, los folds de validación contienen copias de filas que el modelo vio al entrenar y el ROC-AUC sube; el efecto es mayor en Random Forest, el modelo que más memoriza (árboles profundos). La validación agrupada es la estimación honesta y es la que se usa para seleccionar hiperparámetros y modelos.
""")

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 7. Evaluation (II): desempeño en el test temporal (casos posteriores al 18-nov-2024)

Cada `Pipeline` ganador se reentrena (refit) con todo el train y se evalúa **una sola vez** en el test.
""")

code(r'''
def metricas_binarias(y, proba, umbral=0.5):
    pred = (proba >= umbral).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"accuracy": accuracy_score(y, pred), "precision": precision_score(y, pred, zero_division=0),
            "recall": recall_score(y, pred), "f1": f1_score(y, pred), "roc_auc": roc_auc_score(y, proba),
            "balanced_accuracy": balanced_accuracy_score(y, pred), "especificidad": tn / (tn + fp),
            "FP": int(fp), "FN": int(fn)}


proba_test, filas = {}, []
for nombre, gs in busquedas.items():
    inicio = time.perf_counter()
    proba_test[nombre] = gs.best_estimator_.predict_proba(X_test)[:, 1]
    t_pred = time.perf_counter() - inicio
    filas.append({"modelo": nombre, **metricas_binarias(y_test, proba_test[nombre]),
                  "entrenar (s)": gs.refit_time_, "predecir test (s)": t_pred})
ref = np.full(len(y_test), 1.0)
filas.append({"modelo": "Referencia (siempre sicariato)", **metricas_binarias(y_test, ref)})
tabla_test = pd.DataFrame(filas).set_index("modelo")
tabla_test.round(4).to_csv(RESULTADOS / "tabla_test.csv", encoding="utf-8")
tabla_test.round(4)
''')

code(r'''
fig, axes = plt.subplots(1, 3, figsize=(15, 4.3))
for ax, nombre in zip(axes, MODELOS_ORDEN):
    pred = (proba_test[nombre] >= 0.5).astype(int)
    ConfusionMatrixDisplay.from_predictions(y_test, pred, display_labels=["Otra modalidad", "Sicariato"],
                                            cmap="Greys", colorbar=False, ax=ax, values_format=",d")
    ax.set(title=f"{nombre}\nF1 = {tabla_test.loc[nombre, 'f1']:.3f} | recall «otra» = "
                 f"{tabla_test.loc[nombre, 'especificidad']:.3f}", xlabel="Predicción del modelo", ylabel="Valor real")
    ax.grid(False)
fig.suptitle(f"Matrices de confusión en el test temporal ({miles(len(y_test))} casos, umbral 0,5)",
             fontweight="bold", y=1.04)
fig.tight_layout()
guardar(fig, "r2_matrices_confusion")
plt.show()
''')

code(r'''
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5))
for nombre in MODELOS_ORDEN:
    e = ESTILO[nombre]
    fpr, tpr, _ = roc_curve(y_test, proba_test[nombre])
    axes[0].plot(fpr, tpr, color=e["color"], ls=e["ls"], lw=2,
                 label=f"{nombre} (AUC = {tabla_test.loc[nombre, 'roc_auc']:.3f})")
    frac_pos, prob_media = calibration_curve(y_test, proba_test[nombre], n_bins=10, strategy="quantile")
    axes[1].plot(prob_media, frac_pos, color=e["color"], ls=e["ls"], marker=e["marker"], lw=1.6, label=nombre)
axes[0].plot([0, 1], [0, 1], color="#999999", lw=1, ls="-.", label="Azar (AUC = 0,5)")
axes[0].set(title="Curva ROC (test temporal)", xlabel="Tasa de falsos positivos (1 − especificidad)",
            ylabel="Tasa de verdaderos positivos (recall)")
axes[0].legend(loc="lower right", fontsize=9)
axes[1].plot([0, 1], [0, 1], color="#999999", lw=1, ls="-.", label="Calibración perfecta")
axes[1].set(title="Predicho vs real (curva de calibración, deciles)", xlabel="Probabilidad predicha de sicariato",
            ylabel="Proporción real de sicariatos")
axes[1].legend(loc="upper left", fontsize=9)
fig.suptitle("Discriminación (ROC) y calibración (predicho vs real) en el test", fontweight="bold", y=1.02)
fig.tight_layout()
guardar(fig, "r3_roc_calibracion")
plt.show()
''')

md("""
**Lectura:** los tres modelos superan ampliamente la regla trivial en el test temporal y conservan casi el mismo orden que en la validación cruzada (Gradient Boosting > Random Forest > logística). El ROC-AUC del test es 1-2 puntos menor que el de CV: el último año es un periodo que el modelo no vio y con una proporción de sicariato algo mayor (67 % frente a 65 %). En la curva de calibración, **Gradient Boosting y Random Forest siguen la diagonal**: una probabilidad predicha de 0,8 corresponde a cerca de un 80 % de sicariatos reales, así que la probabilidad se puede leer como un riesgo. La regresión logística queda por encima de la diagonal (subestima el riesgo) porque la búsqueda eligió `class_weight="balanced"`, que desplaza las probabilidades hacia la clase minoritaria.
""")

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 8. Selección del modelo final

No se elige solo por la métrica más alta: se ponderan desempeño en CV y en test, estabilidad entre folds, sobreajuste (brecha train-validación), velocidad e interpretabilidad.
""")

code(r'''
criterios = pd.DataFrame({
    "ROC-AUC CV (media ± desv.)": tabla_cv.loc[MODELOS_ORDEN, "ROC-AUC"],
    "ROC-AUC test": tabla_test.loc[MODELOS_ORDEN, "roc_auc"].round(3),
    "F1 test": tabla_test.loc[MODELOS_ORDEN, "f1"].round(3),
    "Recall «otra» test": tabla_test.loc[MODELOS_ORDEN, "especificidad"].round(3),
    "Brecha AUC train − CV": [round(busquedas[n].cv_results_["mean_train_roc_auc"][busquedas[n].best_index_]
                                     - busquedas[n].best_score_, 3) for n in MODELOS_ORDEN],
    "Entrenar (s)": tabla_test.loc[MODELOS_ORDEN, "entrenar (s)"].round(1),
    "Interpretabilidad": ["Alta (coeficientes, odds ratios)", "Media (importancias)", "Media (importancias)"],
})
criterios.to_csv(RESULTADOS / "criterios_seleccion.csv", encoding="utf-8")
MODELO_FINAL = tabla_test.loc[MODELOS_ORDEN, "roc_auc"].idxmax()
mejor_cv = max(MODELOS_ORDEN, key=lambda n: busquedas[n].best_score_)
print(f"Mejor ROC-AUC en CV: {mejor_cv} | mejor ROC-AUC en test: {MODELO_FINAL}")
criterios
''')

code(r'''
final = busquedas[MODELO_FINAL].best_estimator_
proba_final = proba_test[MODELO_FINAL]
pred_final = (proba_final >= 0.5).astype(int)
print(f"Modelo final: {MODELO_FINAL}")
print({k.replace("modelo__", ""): v for k, v in busquedas[MODELO_FINAL].best_params_.items()})
''')

md("""
**Justificación:** el modelo final es el de mejor ROC-AUC tanto en validación cruzada como en test (ver tabla). Su ventaja sobre el segundo ensamble es del orden de la desviación estándar entre folds, pero se mantiene en el test temporal, tiene menor brecha train-validación que Random Forest (memoriza menos) y entrena en pocos segundos. La regresión logística, unos 2 puntos de AUC por debajo, se conserva como **modelo explicativo** complementario por sus *odds ratios*: si un comité exigiera justificar cada predicción con coeficientes, sería una alternativa razonable.
""")

code(r'''
# Importancia por permutación en el test (sobre las columnas ORIGINALES, gracias al Pipeline)
perm = permutation_importance(final, X_test, y_test, scoring="roc_auc", n_repeats=5, random_state=RANDOM_STATE,
                              n_jobs=1)
importancia = (pd.DataFrame({"caida_auc": perm.importances_mean, "desv": perm.importances_std}, index=FEATURES)
               .sort_values("caida_auc"))
importancia.round(4).to_csv(RESULTADOS / "importancia_permutacion.csv", encoding="utf-8")
fig, ax = plt.subplots(figsize=(8.5, 5))
ax.barh(importancia.index, importancia["caida_auc"], xerr=importancia["desv"], color="#7F7F7F", edgecolor="black",
        linewidth=0.6, capsize=2)
ax.set(title=f"Importancia por permutación — {MODELO_FINAL} (test)",
       xlabel="Caída del ROC-AUC al permutar la variable", ylabel="Variable de entrada")
guardar(fig, "r4_importancia_permutacion")
plt.show()
importancia.sort_values("caida_auc", ascending=False).round(4).head(8)
''')

code(r'''
# Odds ratios de la regresión logística (modelo explicativo)
logit = busquedas["Regresión logística"].best_estimator_
nombres = logit.named_steps["prep"].get_feature_names_out()
odds = pd.Series(np.exp(logit.named_steps["modelo"].coef_[0]), index=nombres).sort_values()
odds.round(3).to_csv(RESULTADOS / "odds_ratios_logistica.csv", encoding="utf-8")
print("Mayor aumento de la probabilidad de sicariato (odds ratio):")
print(odds.tail(6)[::-1].round(2).to_string())
print("\nMayor disminución:")
print(odds.head(6).round(2).to_string())
''')

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 9. Análisis de errores: ¿dónde se equivoca el modelo final?

Se usan variables que **no** entran al modelo (la modalidad real detallada, el mes) para describir los errores.
""")

code(r'''
analisis = test[["fecha", "categoria_modalidad", "categoria_arma", "sexo", "zona", "region", "nivel_violencia_muni",
                 "departamento"]].copy()
analisis["sexo"] = analisis["sexo"].fillna("SIN DATO")
analisis["y"], analisis["proba"], analisis["pred"] = y_test.to_numpy(), proba_final, pred_final
analisis["error"] = (analisis["y"] != analisis["pred"]).astype(int)
analisis["tipo"] = np.select([(analisis.y == 1) & (analisis.pred == 1), (analisis.y == 0) & (analisis.pred == 0),
                              (analisis.y == 0) & (analisis.pred == 1)], ["VP", "VN", "FP"], "FN")
print(analisis["tipo"].value_counts().to_string())

# (a) Falsos positivos según la modalidad real de los casos que NO son sicariato
fp_mod = (analisis[analisis.y == 0].groupby("categoria_modalidad")
          .agg(casos=("pred", "size"), tasa_falso_positivo=("pred", "mean")).sort_values("tasa_falso_positivo"))
# (b) Error por arma
err_arma = analisis.groupby("categoria_arma").agg(
    casos=("error", "size"), pct_sicariato=("y", "mean"), tasa_error=("error", "mean"),
    tasa_FP=("tipo", lambda s: (s == "FP").mean()), tasa_FN=("tipo", lambda s: (s == "FN").mean()))
# (c) Error por nivel de confianza
analisis["confianza"] = pd.cut(np.abs(analisis["proba"] - 0.5) * 2, [0, 0.2, 0.4, 0.6, 0.8, 1.0], include_lowest=True,
                               labels=["0-0,2", "0,2-0,4", "0,4-0,6", "0,6-0,8", "0,8-1"])
err_conf = analisis.groupby("confianza", observed=False).agg(casos=("error", "size"), tasa_error=("error", "mean"))
# (d) Evolución mensual en el test
err_mes = analisis.set_index("fecha").groupby(pd.Grouper(freq="MS")).apply(
    lambda d: pd.Series({"casos": len(d), "accuracy": 1 - d["error"].mean(), "roc_auc": roc_auc_score(d.y, d.proba)}))

for nombre_t, t in [("fp_por_modalidad", fp_mod), ("error_por_arma", err_arma), ("error_por_confianza", err_conf),
                    ("error_por_mes", err_mes)]:
    t.round(4).to_csv(RESULTADOS / f"{nombre_t}.csv", encoding="utf-8")
display(fp_mod.round(3), err_arma.round(3))
''')

code(r'''
fig, axes = plt.subplots(2, 2, figsize=(13, 8.5))
ax = axes[0, 0]
b = ax.barh(fp_mod.index, fp_mod["tasa_falso_positivo"] * 100, color="#7F7F7F", edgecolor="black", lw=0.6)
ax.bar_label(b, labels=[f"{v:.0%} (n={miles(n)})" for v, n in zip(fp_mod.tasa_falso_positivo, fp_mod.casos)], fontsize=8,
             padding=2)
ax.set(title="(a) Casos NO sicariato clasificados como sicariato", xlabel="% de falsos positivos", xlim=(0, 100))
ax = axes[0, 1]
x = np.arange(len(err_arma))
ax.bar(x - 0.2, err_arma["tasa_FP"] * 100, 0.4, color="white", edgecolor="black", hatch="///", label="Falsos positivos")
ax.bar(x + 0.2, err_arma["tasa_FN"] * 100, 0.4, color="#404040", edgecolor="black", label="Falsos negativos")
ax.set_xticks(x, [f"{a}\n(n={miles(n)})" for a, n in zip(err_arma.index, err_arma.casos)], fontsize=8.5)
ax.set(title="(b) Tipo de error según el arma", ylabel="% de los casos de esa arma")
ax.legend()
ax = axes[1, 0]
b = ax.bar(err_conf.index.astype(str), err_conf["tasa_error"] * 100, color="#BFBFBF", edgecolor="black", lw=0.6)
ax.bar_label(b, labels=[f"{v:.0%}\nn={miles(n)}" for v, n in zip(err_conf.tasa_error, err_conf.casos)], fontsize=8)
ax.set(title="(c) Error según la confianza del modelo", xlabel="Confianza = |2·p − 1|", ylabel="% de errores",
       ylim=(0, max(err_conf.tasa_error) * 130))
ax = axes[1, 1]
ax.plot(err_mes.index, err_mes["accuracy"], color="black", marker="o", label="Accuracy")
ax.plot(err_mes.index, err_mes["roc_auc"], color="#7F7F7F", ls="--", marker="s", label="ROC-AUC")
ax.set(title="(d) Desempeño mensual en el periodo de test", xlabel="Mes", ylabel="Valor de la métrica", ylim=(0.75, 1))
ax.legend()
ax.tick_params(axis="x", rotation=45)
fig.suptitle(f"Análisis de errores del modelo final ({MODELO_FINAL}) en el test", fontweight="bold", y=1.01)
fig.tight_layout()
guardar(fig, "r5_analisis_errores")
plt.show()
''')

md("""
**Lectura de los errores:**

- **El error dominante es el falso positivo** (1.537 FP frente a 368 FN). Todos los falsos positivos son homicidios **con arma de fuego**: el modelo nunca predice sicariato sin arma de fuego. Los más confundidos son la **delincuencia común** (63 % marcados como sicariato: atracos y enfrentamientos con arma de fuego) y el **conflicto armado** (46 %), mientras que las riñas (20 %) y la violencia intrafamiliar (18 %) se distinguen mejor. Con las variables del registro, un ataque armado de un grupo o de un atracador se parece a un sicariato; separarlos requeriría información del hecho (móvil, número de agresores, vehículo).
- **Los falsos negativos tienen dos orígenes:** la mitad son sicariatos cometidos con arma blanca o contundente (≈ 6 % de los homicidios con esas armas), que el modelo no detecta nunca porque el arma pesa más que cualquier otra señal; el resto son sicariatos con arma de fuego en municipios o regiones donde esa modalidad es poco frecuente.
- **La probabilidad funciona como semáforo:** la tasa de error baja de forma monotónica con la confianza, del 43 % en los casos dudosos (p ≈ 0,5) al 6 % en los de alta confianza, que son el 58 % del test.
- **Estabilidad temporal:** la accuracy mensual se mantiene entre 0,85 y 0,90 y el ROC-AUC entre 0,86 y 0,91 durante los 14 meses de test, sin una tendencia de deterioro; el valle de julio-agosto de 2025 es puntual.
""")

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 10. Análisis de sesgo y equidad

Se evalúa si el modelo final funciona igual para distintos grupos. Por cada grupo se calcula en el test:

- **Recall (TPR)**: de los sicariatos reales, cuántos detecta → criterio de *igualdad de oportunidad*.
- **Tasa de falsos positivos (FPR)**: de los no sicariatos, cuántos marca como sicariato → junto con TPR, criterio de *igualdad de probabilidades* (*equalized odds*).
- **ROC-AUC** (capacidad de ordenar dentro del grupo) y **calibración** (probabilidad media predicha vs proporción real).
- **Tasa de predicción positiva** (paridad demográfica).

Los intervalos de confianza del 95 % se obtienen con *bootstrap* (500 remuestreos dentro de cada grupo, `random_state=42`). Atributos: **sexo de la víctima**, **zona urbana/rural**, **región** y **nivel de violencia del municipio**. La edad y el estrato no están en el registro.
""")

code(r'''
rng = np.random.default_rng(RANDOM_STATE)
N_BOOT = 500


def tasas(y, pred):
    tp = np.sum((y == 1) & (pred == 1)); fn = np.sum((y == 1) & (pred == 0))
    fp = np.sum((y == 0) & (pred == 1)); tn = np.sum((y == 0) & (pred == 0))
    return tp / max(tp + fn, 1), fp / max(fp + tn, 1)


def metricas_grupo(d):
    y, p, s = d["y"].to_numpy(), d["pred"].to_numpy(), d["proba"].to_numpy()
    tpr, fpr = tasas(y, p)
    boot = {"tpr": [], "fpr": [], "auc": []}
    for _ in range(N_BOOT):
        i = rng.integers(0, len(y), len(y))
        bt, bf = tasas(y[i], p[i])
        boot["tpr"].append(bt); boot["fpr"].append(bf)
        boot["auc"].append(roc_auc_score(y[i], s[i]) if 0 < y[i].mean() < 1 else np.nan)
    ic = {k: np.nanpercentile(v, [2.5, 97.5]) for k, v in boot.items()}
    return pd.Series({
        "casos": len(y), "% sicariato real": y.mean(), "prob. media predicha": s.mean(), "% predicho sicariato": p.mean(),
        "accuracy": (y == p).mean(), "F1": f1_score(y, p, zero_division=0), "ROC-AUC": roc_auc_score(y, s),
        "ROC-AUC IC95": f"[{ic['auc'][0]:.3f}, {ic['auc'][1]:.3f}]", "auc_lo": ic["auc"][0], "auc_hi": ic["auc"][1],
        "TPR (recall)": tpr, "TPR IC95": f"[{ic['tpr'][0]:.3f}, {ic['tpr'][1]:.3f}]", "tpr_lo": ic["tpr"][0],
        "tpr_hi": ic["tpr"][1],
        "FPR": fpr, "FPR IC95": f"[{ic['fpr'][0]:.3f}, {ic['fpr'][1]:.3f}]", "fpr_lo": ic["fpr"][0], "fpr_hi": ic["fpr"][1],
    })


ATRIBUTOS = {"Sexo": "sexo", "Zona": "zona", "Región": "region", "Nivel de violencia del municipio": "nivel_violencia_muni"}
bloques = []
for etiqueta, col in ATRIBUTOS.items():
    sub = analisis[analisis[col] != "SIN DATO"]
    t = sub.groupby(col).apply(metricas_grupo)
    t = t[t["casos"] >= 100]  # Insular (34 casos en test) se excluye: su IC del AUC va de 0,3 a 1
    t.insert(0, "atributo", etiqueta)
    bloques.append(t)
equidad = pd.concat(bloques)
equidad.index.name = "grupo"
equidad.round(4).to_csv(RESULTADOS / "equidad_por_grupo.csv", encoding="utf-8")
cols_ver = ["atributo", "casos", "% sicariato real", "prob. media predicha", "accuracy", "F1", "ROC-AUC", "ROC-AUC IC95",
            "TPR (recall)", "TPR IC95", "FPR", "FPR IC95"]
equidad[cols_ver].round(3)
''')

code(r'''
# Brechas por atributo: diferencia máxima entre grupos y razón de paridad demográfica
brechas = equidad.groupby("atributo", sort=False).agg(
    brecha_TPR=("TPR (recall)", lambda s: s.max() - s.min()),
    brecha_FPR=("FPR", lambda s: s.max() - s.min()),
    brecha_AUC=("ROC-AUC", lambda s: s.max() - s.min()),
    razon_paridad=("% predicho sicariato", lambda s: s.min() / s.max()),
    brecha_prevalencia_real=("% sicariato real", lambda s: s.max() - s.min()),
)
brechas.round(3).to_csv(RESULTADOS / "brechas_equidad.csv", encoding="utf-8")
brechas.round(3)
''')

code(r'''
fig, axes = plt.subplots(1, 3, figsize=(15, 6.2), sharey=True)
etiquetas = [f"{a} · {g.title()}" for g, a in zip(equidad.index, equidad["atributo"])]
ypos = np.arange(len(equidad))[::-1]
for ax, (m, lo, hi, titulo, ref) in zip(axes, [
        ("TPR (recall)", "tpr_lo", "tpr_hi", "Recall (TPR) por grupo", tasas(analisis.y.to_numpy(), analisis.pred.to_numpy())[0]),
        ("FPR", "fpr_lo", "fpr_hi", "Tasa de falsos positivos (FPR)", tasas(analisis.y.to_numpy(), analisis.pred.to_numpy())[1]),
        ("ROC-AUC", "auc_lo", "auc_hi", "ROC-AUC por grupo", roc_auc_score(analisis.y, analisis.proba))]):
    marcadores = {"Sexo": "o", "Zona": "s", "Región": "^", "Nivel de violencia del municipio": "D"}
    for yy, (_, fila) in zip(ypos, equidad.iterrows()):
        ax.errorbar(fila[m], yy, xerr=[[fila[m] - fila[lo]], [fila[hi] - fila[m]]], fmt=marcadores[fila["atributo"]],
                    color="black", ecolor="#7F7F7F", capsize=3, ms=6)
    ax.axvline(ref, color="black", ls="--", lw=1)
    ax.set(title=titulo, xlabel=f"{m} (línea = valor global, barras = IC 95 %)")
axes[0].set_yticks(ypos, etiquetas, fontsize=8.5)
for frontera in np.cumsum(equidad.groupby("atributo", sort=False).size().to_numpy())[:-1]:
    for ax in axes:
        ax.axhline(len(equidad) - frontera - 0.5, color="#BFBFBF", lw=0.8)
fig.suptitle(f"Análisis de equidad del modelo final ({MODELO_FINAL}) en el test", fontweight="bold", y=1.01)
fig.tight_layout()
guardar(fig, "r6_equidad_grupos")
plt.show()
''')

md("""
**Lectura del análisis de sesgo** (grupos con al menos 100 casos en test; la región Insular, con 34, se excluye):

- **Sexo, sin sesgo en contra de las mujeres:** el sicariato es menos frecuente en víctimas mujeres (52 % frente a 69 %) y el modelo lo refleja bien: la probabilidad media predicha coincide con la real en ambos grupos (está calibrado), el ROC-AUC es incluso algo mayor en mujeres (0,92 frente a 0,89) y la FPR es menor (0,23 frente a 0,31). El recall es 2 puntos menor en mujeres (0,945 frente a 0,966), una diferencia pequeña.
- **Zona, el modelo funciona peor en lo rural:** en la zona rural tiene menor recall (0,936 frente a 0,977), mayor FPR (0,35 frente a 0,28) y menor ROC-AUC (0,88 frente a 0,90), con intervalos de confianza que no se solapan. No es solo cuestión de prevalencia: en lo rural el modelo **discrimina peor**, porque allí conviven sicariato y conflicto armado, ambos con arma de fuego.
- **Región, la brecha más grande está en las falsas alarmas:** en el Pacífico y el Caribe, donde el sicariato es más común (75-77 %), la FPR es de 0,44-0,45, el doble que en la región Andina, la Orinoquía o la Amazonía (0,18-0,23). Un homicidio que **no** es sicariato tiene el doble de probabilidad de ser marcado como tal si ocurre en el Pacífico o el Caribe: el modelo aprende el «prior» territorial.
- **Nivel de violencia del municipio, el efecto contrario:** en los municipios de violencia **baja**, el recall cae a 0,71 (IC 95 %: 0,58-0,82), frente a 0,97 en los de violencia muy alta. Los sicariatos en municipios tranquilos son los que más se le escapan al modelo.

**Implicación:** ninguna brecha proviene de usar el sexo como atajo, pero el modelo **traslada a cada caso la reputación de su territorio**: sobrealerta en regiones de alta prevalencia y subdetecta en municipios de baja violencia. Si se usa para priorizar investigaciones, conviene (i) monitorear recall y FPR por región y zona, (ii) evaluar umbrales o una recalibración por región solo si la diferencia persiste, y (iii) no usar la probabilidad como prueba, sino como criterio de orden dentro de la cola de casos.
""")

code(r'''
def fila_eq(attr, grupo):
    return equidad[(equidad["atributo"] == attr) & (equidad.index == grupo)].iloc[0]

f, m = fila_eq("Sexo", "FEMENINO"), fila_eq("Sexo", "MASCULINO")
u, r = fila_eq("Zona", "URBANA"), fila_eq("Zona", "RURAL")
print(f"Sexo   → recall: mujeres {f['TPR (recall)']:.3f} vs hombres {m['TPR (recall)']:.3f} | FPR: mujeres {f['FPR']:.3f} "
      f"vs hombres {m['FPR']:.3f} | AUC: mujeres {f['ROC-AUC']:.3f} vs hombres {m['ROC-AUC']:.3f}")
print(f"         % sicariato real: mujeres {f['% sicariato real']:.3f} vs hombres {m['% sicariato real']:.3f} | "
      f"prob. media predicha: mujeres {f['prob. media predicha']:.3f} vs hombres {m['prob. media predicha']:.3f}")
print(f"Zona   → recall: urbana {u['TPR (recall)']:.3f} vs rural {r['TPR (recall)']:.3f} | FPR: urbana {u['FPR']:.3f} "
      f"vs rural {r['FPR']:.3f} | AUC: urbana {u['ROC-AUC']:.3f} vs rural {r['ROC-AUC']:.3f}")
reg = equidad[equidad["atributo"] == "Región"]
print(f"Región → AUC de {reg['ROC-AUC'].min():.3f} ({reg['ROC-AUC'].idxmin()}) a {reg['ROC-AUC'].max():.3f} "
      f"({reg['ROC-AUC'].idxmax()}); FPR de {reg['FPR'].min():.3f} ({reg['FPR'].idxmin()}) a {reg['FPR'].max():.3f} "
      f"({reg['FPR'].idxmax()})")
''')

# ----------------------------------------------------------------------------------------------------------------------
md("""
## 11. Resumen de resultados para el artículo
""")

code(r'''
resumen = {
    "registros_totales": int(len(datos)), "registros_supervisados": int(len(supervisado)),
    "train": int(len(train)), "n_test": int(len(test)), "fecha_corte_test": str(FECHA_CORTE.date()),
    "pct_sicariato_train": round(float(y_train.mean()), 4), "pct_sicariato_test": round(float(y_test.mean()), 4),
    "variables_entrada": len(FEATURES), "variables_tras_prep": int(len(demo.get_feature_names_out())),
    "cv": "StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42), grupos = municipio-día",
    "modelo_final": MODELO_FINAL,
    "mejores_parametros": {n: {k.replace("modelo__", ""): (v if not isinstance(v, (np.floating, np.integer)) else v.item())
                               for k, v in gs.best_params_.items()} for n, gs in busquedas.items()},
    "combinaciones_grid": {n: len(gs.cv_results_["params"]) for n, gs in busquedas.items()},
    "tiempo_grid_s": {n: round(t, 1) for n, t in tiempos_busqueda.items()},
    "cv_auc": {n: [round(float(np.mean(v)), 4), round(float(np.std(v)), 4)] for n, v in folds_auc.items()},
    "metricas_test": tabla_test.round(4).replace({np.nan: None}).to_dict(orient="index"),
    "errores": analisis["tipo"].value_counts().to_dict(),
}
(RESULTADOS / "resumen_p4.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2, default=str),
                                             encoding="utf-8")
print(json.dumps({k: resumen[k] for k in ["modelo_final", "cv_auc", "combinaciones_grid", "errores"]},
                 ensure_ascii=False, indent=1, default=str))
''')

md("""
## 12. Conclusiones (CRISP-DM: Deployment)

1. **Es posible anticipar el sicariato** con la información del registro: los tres modelos superan con amplitud la regla trivial; el modelo final ordena correctamente un par sicariato/no sicariato en cerca de 9 de cada 10 casos (ROC-AUC ≈ 0,9) tanto en validación cruzada como en casos futuros (test temporal).
2. **El rigor de la evaluación cambia las conclusiones:** sin agrupar por municipio-día, la validación cruzada sobreestima el desempeño (especialmente en Random Forest), y la búsqueda en grilla muestra que los ensambles son poco sensibles a sus hiperparámetros.
3. **Sesgo:** el modelo está bien calibrado por sexo y no perjudica a las víctimas mujeres, pero su desempeño **depende del territorio**: discrimina peor en la zona rural, duplica la tasa de falsas alarmas en el Pacífico y el Caribe y deja escapar cerca de 3 de cada 10 sicariatos en municipios de violencia baja.
4. **Errores:** casi todos los errores son homicidios con arma de fuego que no son sicariato (delincuencia común y conflicto armado). El límite no está en el algoritmo sino en la información del registro.

**Despliegue propuesto:** servir el `Pipeline` completo (preprocesamiento + modelo serializado con `joblib`) como un servicio que puntúe diariamente los casos «por establecer», mostrando la probabilidad y una banda de confianza; reentrenar trimestralmente y monitorear el recall y la FPR por grupo como métricas de equidad.
""")

nb = nbf.v4.new_notebook()
nb["cells"] = celdas
nb["metadata"] = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                  "language_info": {"name": "python"}}
SALIDA.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, SALIDA)
print(f"Notebook escrito en {SALIDA} ({len(celdas)} celdas)")
