# Clase 8 · Avance del Proyecto (40 min)

## Objetivo
**Cerrar la Fase C del P2/3.** Entrega la próxima semana (28-29 oct).

## Checklist FINAL de la Fase C

- [ ] Al menos 3 modelos supervisados entrenados y evaluados con métricas (incluir al menos un ensamble: RF o GB).
- [ ] Al menos 1 modelo no supervisado (Clase 7) con Silhouette Score.
- [ ] Tabla comparativa de métricas de los 3 modelos supervisados.
- [ ] Justificación del modelo elegido como final (precisión + interpretabilidad + velocidad).
- [ ] Datos escalados para KNN/SVM/MLP (si usaste alguno).
- [ ] `random_state=42` en todos los modelos y splits.
- [ ] Notebook `entrega/fase_c_modelos.ipynb` ejecutable de principio a fin.

## ⚠️ Errores frecuentes que bajan nota
- Evaluar en TRAIN en vez de TEST.
- No escalar antes de KNN/SVM/MLP.
- Comparar modelos con splits diferentes (usar el mismo `train_test_split` para todos).
- No incluir matriz de confusión (para clasificación).

## Deadline
**P2/3 entrega: 28-29 oct** (próxima semana, NO hay extensión).
