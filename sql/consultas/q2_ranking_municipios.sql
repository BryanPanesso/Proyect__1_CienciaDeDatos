-- Q2. En los 10 departamentos con más víctimas, ¿qué 3 municipios lideran y qué parte del departamento concentran?
-- Técnicas: JOIN hecho-dimensión, funciones de ventana RANK, DENSE_RANK y SUM() OVER (PARTITION BY).
WITH por_municipio AS (
    SELECT
        m.departamento,
        m.municipio,
        SUM(h.cantidad) AS victimas
    FROM dw.fact_homicidio AS h
    JOIN dw.dim_municipio  AS m ON m.municipio_key = h.municipio_key
    GROUP BY m.departamento, m.municipio
),
ranking AS (
    SELECT
        departamento,
        municipio,
        victimas,
        (SUM(victimas) OVER (PARTITION BY departamento))::BIGINT             AS victimas_depto,
        RANK()        OVER (PARTITION BY departamento ORDER BY victimas DESC) AS rank_en_depto
    FROM por_municipio
),
deptos AS (
    SELECT
        *,
        DENSE_RANK() OVER (ORDER BY victimas_depto DESC) AS rank_depto
    FROM ranking
)
SELECT
    rank_depto,
    departamento,
    victimas_depto,
    rank_en_depto,
    municipio,
    victimas,
    ROUND(100.0 * victimas / victimas_depto, 1) AS pct_del_depto
FROM deptos
WHERE rank_depto <= 10
  AND rank_en_depto <= 3
ORDER BY rank_depto, rank_en_depto;
