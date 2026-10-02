-- =====================================================================
-- Bodega de datos: Homicidios en Colombia 2020-2025 (Grupo 1)
-- Esquema estrella en PostgreSQL. Lo ejecuta entrega/fase_b_etl.ipynb.
-- La recarga es completa e idempotente: el esquema se borra y se recrea.
-- =====================================================================

DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;
COMMENT ON SCHEMA dw IS 'Bodega dimensional de homicidios en Colombia 2020-2025 (Policia Nacional)';

-- ---------------------------------------------------------------------
-- Dimensiones
-- ---------------------------------------------------------------------
CREATE TABLE dw.dim_fecha (
    fecha_key       INTEGER     PRIMARY KEY,               -- AAAAMMDD
    fecha           DATE        NOT NULL UNIQUE,
    anio            SMALLINT    NOT NULL,
    semestre        SMALLINT    NOT NULL CHECK (semestre IN (1, 2)),
    trimestre       SMALLINT    NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    mes             SMALLINT    NOT NULL CHECK (mes BETWEEN 1 AND 12),
    nombre_mes      VARCHAR(10) NOT NULL,
    dia             SMALLINT    NOT NULL CHECK (dia BETWEEN 1 AND 31),
    dia_semana      SMALLINT    NOT NULL CHECK (dia_semana BETWEEN 1 AND 7),  -- ISO: 1 = lunes, 7 = domingo
    nombre_dia      VARCHAR(10) NOT NULL,
    es_fin_semana   BOOLEAN     NOT NULL,
    es_festivo      BOOLEAN     NOT NULL,
    nombre_festivo  VARCHAR(80),
    en_cobertura    BOOLEAN     NOT NULL
);
COMMENT ON TABLE dw.dim_fecha IS 'Calendario completo 2020-2025 (grano: 1 dia) con festivos de Colombia';
COMMENT ON COLUMN dw.dim_fecha.en_cobertura IS 'TRUE si la fuente trae registros de ese dia (la fuente solo cubre los dias 1 a 12 de cada mes)';

CREATE TABLE dw.dim_municipio (
    municipio_key   INTEGER     PRIMARY KEY,
    cod_muni        INTEGER     NOT NULL UNIQUE,           -- codigo DIVIPOLA (llave natural)
    municipio       VARCHAR(60) NOT NULL,
    cod_depto       SMALLINT    NOT NULL,
    departamento    VARCHAR(40) NOT NULL,
    region          VARCHAR(20) NOT NULL,
    CHECK (cod_muni / 1000 = cod_depto)
);
COMMENT ON TABLE dw.dim_municipio IS 'Geografia (grano: 1 municipio DIVIPOLA), jerarquia region > departamento > municipio desnormalizada';

CREATE TABLE dw.dim_zona (
    zona_key        SMALLINT    PRIMARY KEY,
    zona            VARCHAR(10) NOT NULL UNIQUE
);
COMMENT ON TABLE dw.dim_zona IS 'Zona del hecho: URBANA / RURAL';

CREATE TABLE dw.dim_sexo (
    sexo_key        SMALLINT    PRIMARY KEY,
    sexo            VARCHAR(20) NOT NULL UNIQUE
);
COMMENT ON TABLE dw.dim_sexo IS 'Sexo de la victima';

CREATE TABLE dw.dim_arma (
    arma_key        SMALLINT    PRIMARY KEY,
    arma_medio      VARCHAR(50) NOT NULL UNIQUE,
    categoria_arma  VARCHAR(20) NOT NULL
);
COMMENT ON TABLE dw.dim_arma IS 'Arma o medio empleado, con categoria agregada';

CREATE TABLE dw.dim_modalidad (
    modalidad_key       SMALLINT    PRIMARY KEY,
    modalidad           VARCHAR(60) NOT NULL UNIQUE,
    categoria_modalidad VARCHAR(40) NOT NULL
);
COMMENT ON TABLE dw.dim_modalidad IS 'Modalidad presunta del homicidio, con categoria agregada';

CREATE TABLE dw.dim_delito (
    delito_key      SMALLINT    PRIMARY KEY,
    tipo_delito     VARCHAR(40) NOT NULL UNIQUE,
    es_feminicidio  BOOLEAN     NOT NULL
);
COMMENT ON TABLE dw.dim_delito IS 'Caracterizacion SPOA: homicidio intencional o feminicidio';

-- ---------------------------------------------------------------------
-- Hecho
-- ---------------------------------------------------------------------
CREATE TABLE dw.fact_homicidio (
    homicidio_id    INTEGER     PRIMARY KEY,
    fecha_key       INTEGER     NOT NULL REFERENCES dw.dim_fecha (fecha_key),
    municipio_key   INTEGER     NOT NULL REFERENCES dw.dim_municipio (municipio_key),
    zona_key        SMALLINT    NOT NULL REFERENCES dw.dim_zona (zona_key),
    sexo_key        SMALLINT    NOT NULL REFERENCES dw.dim_sexo (sexo_key),
    arma_key        SMALLINT    NOT NULL REFERENCES dw.dim_arma (arma_key),
    modalidad_key   SMALLINT    NOT NULL REFERENCES dw.dim_modalidad (modalidad_key),
    delito_key      SMALLINT    NOT NULL REFERENCES dw.dim_delito (delito_key),
    registro_hash   CHAR(40)    NOT NULL UNIQUE,
    cantidad        SMALLINT    NOT NULL CHECK (cantidad > 0)
);
COMMENT ON TABLE dw.fact_homicidio IS 'Grano: 1 registro del reporte oficial (fecha x municipio x zona x sexo x arma x modalidad x delito)';
COMMENT ON COLUMN dw.fact_homicidio.registro_hash IS 'Dimension degenerada: SHA-1 de los atributos + numero de ocurrencia; identifica el registro de la fuente';
COMMENT ON COLUMN dw.fact_homicidio.cantidad IS 'Medida aditiva: numero de victimas del registro';

CREATE INDEX ix_fact_fecha     ON dw.fact_homicidio (fecha_key);
CREATE INDEX ix_fact_municipio ON dw.fact_homicidio (municipio_key);
CREATE INDEX ix_fact_arma      ON dw.fact_homicidio (arma_key);
CREATE INDEX ix_fact_modalidad ON dw.fact_homicidio (modalidad_key);
