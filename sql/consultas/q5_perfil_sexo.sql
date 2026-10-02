-- Q5. ¿En qué se diferencia el perfil de los homicidios de mujeres y de hombres (modalidad y arma)?
-- Técnicas: GROUPING SETS (dos agregaciones en una sola pasada) y porcentaje con SUM() OVER (PARTITION BY).
WITH perfil AS (
    SELECT
        s.sexo,
        CASE WHEN GROUPING(mo.categoria_modalidad) = 0 THEN 'MODALIDAD' ELSE 'ARMA' END AS dimension,
        COALESCE(mo.categoria_modalidad, a.categoria_arma)                             AS categoria,
        SUM(h.cantidad)                                                                AS victimas
    FROM dw.fact_homicidio AS h
    JOIN dw.dim_sexo       AS s  ON s.sexo_key       = h.sexo_key
    JOIN dw.dim_modalidad  AS mo ON mo.modalidad_key = h.modalidad_key
    JOIN dw.dim_arma       AS a  ON a.arma_key       = h.arma_key
    WHERE s.sexo IN ('MASCULINO', 'FEMENINO')
    GROUP BY GROUPING SETS ((s.sexo, mo.categoria_modalidad), (s.sexo, a.categoria_arma))
)
SELECT
    dimension,
    categoria,
    sexo,
    victimas,
    ROUND(100.0 * victimas / SUM(victimas) OVER (PARTITION BY dimension, sexo), 1) AS pct_dentro_del_sexo
FROM perfil
ORDER BY dimension DESC, categoria, sexo;
