-- Q3. ¿Cómo se distribuyen las víctimas según región, zona y tipo de modalidad?
-- Técnicas: GROUP BY con tres dimensiones (municipio/región, zona, modalidad) y porcentaje dentro de cada región.
SELECT
    m.region,
    z.zona,
    mo.categoria_modalidad,
    SUM(h.cantidad) AS victimas,
    ROUND(100.0 * SUM(h.cantidad) / SUM(SUM(h.cantidad)) OVER (PARTITION BY m.region), 1) AS pct_en_region
FROM dw.fact_homicidio AS h
JOIN dw.dim_municipio  AS m  ON m.municipio_key  = h.municipio_key
JOIN dw.dim_zona       AS z  ON z.zona_key       = h.zona_key
JOIN dw.dim_modalidad  AS mo ON mo.modalidad_key = h.modalidad_key
GROUP BY m.region, z.zona, mo.categoria_modalidad
ORDER BY m.region, z.zona, victimas DESC;
