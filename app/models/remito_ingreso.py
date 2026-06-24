from datetime import datetime

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class RemitoIngreso(Base):
    __tablename__ = "remitos_ingreso"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(Integer, unique=True, nullable=False, index=True)
    fecha = Column(Date, nullable=False)
    proveedor_codigo = Column(String(2), nullable=False, index=True)
    proveedor_nombre = Column(String(255), nullable=False)
    observaciones = Column(Text)
    creado_en = Column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    items = relationship(
        "RemitoIngresoItem",
        back_populates="remito",
        cascade="all, delete-orphan",
    )


class RemitoIngresoItem(Base):
    __tablename__ = "remitos_ingreso_items"

    id = Column(Integer, primary_key=True, index=True)
    remito_id = Column(Integer, ForeignKey("remitos_ingreso.id"), nullable=False, index=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=True, index=True)
    codigo_producto = Column(String(100), nullable=False, index=True)
    codigo_barra = Column(String(50), nullable=True, index=True)
    nombre = Column(String(255), nullable=False)
    costo = Column(Numeric(12, 2), default=0)
    p_publico_1 = Column(Numeric(12, 2), default=0)
    p_publico_2 = Column(Numeric(12, 2), default=0)
    proveedor_codigo = Column(String(2), nullable=False, index=True)
    proveedor_nombre = Column(String(255), nullable=False)

    remito = relationship("RemitoIngreso", back_populates="items")
    producto = relationship("Producto")
