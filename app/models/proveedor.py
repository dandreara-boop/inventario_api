from sqlalchemy import Boolean, Column, Integer, String, Text

from app.database import Base


class Proveedor(Base):
    __tablename__ = "proveedores"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(2), unique=True, nullable=False, index=True)
    nombre = Column(String(255), nullable=False)
    cuit = Column(String(50))
    telefono = Column(String(100))
    email = Column(String(255))
    direccion = Column(String(255))
    observaciones = Column(Text)
    activo = Column(Boolean, default=True)
