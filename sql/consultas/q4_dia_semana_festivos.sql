-- Q4. ¿Qué días de la semana son más violentos y cuánto pesa que el día sea festivo?
-- Técnicas: JOIN explícito dimensión-hecho (LEFT JOIN desde dim_fecha para contar también días sin hechos),
--           agregación en dos niveles y mediana con PERCENTILE_CONT.
WITH diario AS (
    SELECT
        f.fecha,
        f.dia_semana,
        f.nombre_dia,
        f.es_festivo,
        COALESCE(SUM(h.cantidad), 0)::INTEGER AS victimas
    FROM dw.dim_fecha           AS f
    LEFT JOIN dw.fact_homicidio AS h ON h.fecha_key = f.fecha_key
    WHERE f.en_cobertura
    GROUP BY f.fecha, f.dia_semana, f.nombre_dia, f.es_festivo
)
SELECT
    dia_semana,
    nombre_dia,
    CASE WHEN es_festivo THEN 'FESTIVO' ELSE 'NO FESTIVO' END             AS tipo_dia,
    COUNT(*)                                                              AS dias,
    SUM(victimas)::INTEGER                                                AS victimas,
    ROUND(AVG(victimas), 1)                                               AS promedio_diario,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY victimas)                 AS mediana_diaria,
    MAX(victimas)                                                         AS maximo_diario
FROM diario
GROUP BY dia_semana, nombre_dia, es_festivo
ORDER BY dia_semana, es_festivo;
