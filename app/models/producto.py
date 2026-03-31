from sqlalchemy import Boolean, Column, Date, Integer, Numeric, String, Text

from app.database import Base


class Producto(Base):
    __tablename__ = "productos"

    id = Column(Integer, primary_key=True, index=True)
    codigo_barra = Column(String(50), unique=True, nullable=False)
    codigo_proveedor = Column(String(100))
    codigo = Column(String(100))
    codigo_interno = Column(String(100))
    nombre = Column(String(255), nullable=False)
    descripcion = Column(Text)
    stock = Column(Integer, default=0)
    iva = Column(Numeric(5, 2), default=0)
    costo = Column(Numeric(12, 2), default=0)
    ganancia_1 = Column(Numeric(8, 2), default=0)
    p_publico_1 = Column(Numeric(12, 2), default=0)
    ganancia_2 = Column(Numeric(8, 2), default=0)
    p_publico_2 = Column(Numeric(12, 2), default=0)
    ganancia_3 = Column(Numeric(8, 2), default=0)
    p_publico_3 = Column(Numeric(12, 2), default=0)
    ganancia_4 = Column(Numeric(8, 2), default=0)
    p_publico_4 = Column(Numeric(12, 2), default=0)
    categoria = Column(String(150))
    fabricante = Column(String(150))
    proveedor_1 = Column(String(150))
    proveedor_2 = Column(String(150))
    habil_costo_dolar = Column(Boolean, default=False)
    costo_dolar = Column(Numeric(12, 2), default=0)
    ganancia_5 = Column(Numeric(8, 2), default=0)
    p_publico_5 = Column(Numeric(12, 2), default=0)
    ganancia_porc_sugerido = Column(Numeric(8, 2), default=0)
    precio_porc_sugerido = Column(Numeric(12, 2), default=0)
    precio_sugerido = Column(Numeric(12, 2), default=0)
    unidad = Column(String(50))
    email_stock = Column(String(255))
    fecha_modificacion = Column(Date, nullable=False)
    numero_serie = Column(String(150))
    ubicacion = Column(String(150))