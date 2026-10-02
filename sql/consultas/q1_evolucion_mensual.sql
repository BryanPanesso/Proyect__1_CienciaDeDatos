-- Q1. ¿Cómo evolucionan los homicidios mes a mes y cuánto cambian frente al mismo mes del año anterior?
-- Técnicas: JOIN hecho-dimensión, funciones de ventana LAG y AVG móvil.
WITH mensual AS (
    SELECT
        MAKE_DATE(f.anio, f.mes, 1) AS periodo,
        f.anio,
        f.mes,
        SUM(h.cantidad)             AS victimas
    FROM dw.fact_homicidio AS h
    JOIN dw.dim_fecha      AS f ON f.fecha_key = h.fecha_key
    GROUP BY f.anio, f.mes
)
SELECT
    periodo,
    anio,
    mes,
    victimas,
    LAG(victimas) OVER (PARTITION BY mes ORDER BY anio)                       AS victimas_anio_anterior,
    ROUND(100.0 * (victimas - LAG(victimas) OVER (PARTITION BY mes ORDER BY anio))
          / NULLIF(LAG(victimas) OVER (PARTITION BY mes ORDER BY anio), 0), 1) AS variacion_interanual_pct,
    ROUND(AVG(victimas) OVER (ORDER BY periodo ROWS BETWEEN 11 PRECEDING AND CURRENT ROW), 1)
                                                                              AS media_movil_12m
FROM mensual
ORDER BY periodo;
