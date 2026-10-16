# Clase 7 · Avance del Proyecto (40 min)

## Objetivo

Completar el **modelo no supervisado** requerido en la Fase C del P2/3.

## Contexto

En la clase de hoy aprendiste cinco algoritmos de aprendizaje no supervisado aplicados a Saber 11. Ahora debes aplicar al menos uno de ellos al dataset de tu proyecto grupal como parte de la **Fase C — Modelos**.

El clustering no es un accesorio opcional: el rúbrica del P2/3 requiere que el notebook final incluya un modelo no supervisado con sus métricas y su interpretación de negocio.

---

## Checklist de la Fase C (modelo no supervisado)

- [ ] **Variables elegidas para clustering** — justificadas. No siempre son las mismas del modelo supervisado. ¿Por qué elegiste estas y no otras?
- [ ] **Escalar los datos** con `StandardScaler` antes de aplicar cualquier algoritmo.
- [ ] **K elegido** con Método del Codo + Silhouette documentados (si usas K-Means o GMM).
- [ ] **Al menos 1 modelo entrenado** (K-Means, GMM o DBSCAN). Puedes comparar dos.
- [ ] **Métricas reportadas**: Silhouette Score y Davies-Bouldin Index.
- [ ] **Visualización** de los clusters (en PCA 2D si tienes más de 2 dimensiones).
- [ ] **Interpretación en lenguaje de negocio** — cada cluster tiene un "nombre" o descripción que entiende alguien sin saber de ML.
- [ ] Guardado en `entrega/fase_c_modelos.ipynb`.

---

## Guía rápida: ¿qué algoritmo usar?

| Situación | Algoritmo recomendado |
|---|---|
| Quiero segmentar en K grupos bien separados | K-Means |
| Los grupos se solapan y quiero probabilidades | GMM |
| No sé cuántos grupos hay y quiero detectar anomalías | DBSCAN |
| Son pocos grupos y quiero un dendrograma explicativo | Jerárquico (Ward) |

---

## Preguntas guía para la interpretación

Una vez entrenes el modelo, responde en el notebook:

1. **¿Cuántos clusters encontraste?** ¿Coincide con el número que esperabas?
2. **¿Qué tiene en común cada cluster?** Describe con palabras, no con números.
3. **¿Qué implicaciones prácticas tienen los clusters?** (para el dominio de tu proyecto)
4. **¿Hay algún cluster "anómalo" o inesperado?** ¿Qué podría explicarlo?

---

## Deadline

**P2/3 completo: 28/29 octubre** (próxima semana).

Entrega en Moodle → Proyecto 2/3 → Fase C.
