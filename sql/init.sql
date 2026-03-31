CREATE TABLE IF NOT EXISTS productos (
    id SERIAL PRIMARY KEY,
    codigo_barra VARCHAR(50) NOT NULL UNIQUE,
    codigo_proveedor VARCHAR(100),
    codigo VARCHAR(100),
    codigo_interno VARCHAR(100),
    nombre VARCHAR(255) NOT NULL,
    descripcion TEXT,
    stock INTEGER DEFAULT 0,
    iva NUMERIC(5,2) DEFAULT 0,
    costo NUMERIC(12,2) DEFAULT 0,
    ganancia_1 NUMERIC(8,2) DEFAULT 0,
    p_publico_1 NUMERIC(12,2) DEFAULT 0,
    ganancia_2 NUMERIC(8,2) DEFAULT 0,
    p_publico_2 NUMERIC(12,2) DEFAULT 0,
    ganancia_3 NUMERIC(8,2) DEFAULT 0,
    p_publico_3 NUMERIC(12,2) DEFAULT 0,
    ganancia_4 NUMERIC(8,2) DEFAULT 0,
    p_publico_4 NUMERIC(12,2) DEFAULT 0,
    categoria VARCHAR(150),
    fabricante VARCHAR(150),
    proveedor_1 VARCHAR(150),
    proveedor_2 VARCHAR(150),
    habil_costo_dolar BOOLEAN DEFAULT FALSE,
    costo_dolar NUMERIC(12,2) DEFAULT 0,
    ganancia_5 NUMERIC(8,2) DEFAULT 0,
    p_publico_5 NUMERIC(12,2) DEFAULT 0,
    ganancia_porc_sugerido NUMERIC(8,2) DEFAULT 0,
    precio_porc_sugerido NUMERIC(12,2) DEFAULT 0,
    precio_sugerido NUMERIC(12,2) DEFAULT 0,
    unidad VARCHAR(50),
    email_stock VARCHAR(255),
    fecha_modificacion DATE NOT NULL,
    numero_serie VARCHAR(150),
    ubicacion VARCHAR(150)
);

CREATE INDEX IF NOT EXISTS idx_productos_nombre
ON productos(nombre);

CREATE INDEX IF NOT EXISTS idx_productos_codigo_interno
ON productos(codigo_interno);

CREATE INDEX IF NOT EXISTS idx_productos_codigo_proveedor
ON productos(codigo_proveedor);

CREATE INDEX IF NOT EXISTS idx_productos_proveedor_1
ON productos(proveedor_1);

CREATE INDEX IF NOT EXISTS idx_productos_categoria
ON productos(categoria);

CREATE INDEX IF NOT EXISTS idx_productos_fecha_modificacion
ON productos(fecha_modificacion);