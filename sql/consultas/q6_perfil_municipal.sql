-- Q6. ¿Qué perfil de violencia tiene cada municipio (volumen, ruralidad, conflicto armado) y qué tan concentradas están las víctimas?
-- Técnicas: agregación condicional (FILTER), funciones de ventana para el acumulado (Pareto) y NTILE.
WITH municipal AS (
    SELECT
        m.cod_muni,
        m.municipio,
        m.departamento,
        m.region,
        SUM(h.cantidad)                                                          AS victimas,
        SUM(h.cantidad) FILTER (WHERE z.zona = 'RURAL')                          AS victimas_rurales,
        SUM(h.cantidad) FILTER (WHERE mo.categoria_modalidad = 'CONFLICTO ARMADO') AS victimas_conflicto,
        SUM(h.cantidad) FILTER (WHERE mo.categoria_modalidad = 'SICARIATO')      AS victimas_sicariato,
        SUM(h.cantidad) FILTER (WHERE a.categoria_arma = 'FUEGO')                AS victimas_arma_fuego
    FROM dw.fact_homicidio AS h
    JOIN dw.dim_municipio  AS m  ON m.municipio_key  = h.municipio_key
    JOIN dw.dim_zona       AS z  ON z.zona_key       = h.zona_key
    JOIN dw.dim_modalidad  AS mo ON mo.modalidad_key = h.modalidad_key
    JOIN dw.dim_arma       AS a  ON a.arma_key       = h.arma_key
    GROUP BY m.cod_muni, m.municipio, m.departamento, m.region
)
SELECT
    ROW_NUMBER() OVER (ORDER BY victimas DESC, cod_muni)                         AS posicion,
    cod_muni,
    municipio,
    departamento,
    region,
    victimas,
    ROUND(100.0 * COALESCE(victimas_rurales, 0)    / victimas, 1)                AS pct_rural,
    ROUND(100.0 * COALESCE(victimas_conflicto, 0)  / victimas, 1)                AS pct_conflicto_armado,
    ROUND(100.0 * COALESCE(victimas_sicariato, 0)  / victimas, 1)                AS pct_sicariato,
    ROUND(100.0 * COALESCE(victimas_arma_fuego, 0) / victimas, 1)                AS pct_arma_fuego,
    ROUND(100.0 * SUM(victimas) OVER (ORDER BY victimas DESC, cod_muni ROWS UNBOUNDED PRECEDING)
          / SUM(victimas) OVER (), 2)                                            AS pct_acumulado_victimas,
    NTILE(10) OVER (ORDER BY victimas DESC, cod_muni)                            AS decil
FROM municipal
ORDER BY posicion;
