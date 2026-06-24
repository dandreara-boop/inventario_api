from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ProductoOut(BaseModel):
    id: int
    codigo_barra: str
    codigo_proveedor: Optional[str] = None
    codigo: Optional[str] = None
    codigo_interno: Optional[str] = None
    nombre: str
    descripcion: Optional[str] = None
    stock: Optional[int] = 0
    iva: Optional[Decimal] = 0
    costo: Optional[Decimal] = 0
    ganancia_1: Optional[Decimal] = 0
    p_publico_1: Optional[Decimal] = 0
    ganancia_2: Optional[Decimal] = 0
    p_publico_2: Optional[Decimal] = 0
    ganancia_3: Optional[Decimal] = 0
    p_publico_3: Optional[Decimal] = 0
    ganancia_4: Optional[Decimal] = 0
    p_publico_4: Optional[Decimal] = 0
    categoria: Optional[str] = None
    fabricante: Optional[str] = None
    proveedor_1: Optional[str] = None
    proveedor_2: Optional[str] = None
    habil_costo_dolar: Optional[bool] = False
    costo_dolar: Optional[Decimal] = 0
    ganancia_5: Optional[Decimal] = 0
    p_publico_5: Optional[Decimal] = 0
    ganancia_porc_sugerido: Optional[Decimal] = 0
    precio_porc_sugerido: Optional[Decimal] = 0
    precio_sugerido: Optional[Decimal] = 0
    unidad: Optional[str] = None
    email_stock: Optional[str] = None
    fecha_modificacion: date
    numero_serie: Optional[str] = None
    ubicacion: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ProductoPublicOut(BaseModel):
    id: int
    codigo_barra: str
    codigo: Optional[str] = None
    nombre: str
    proveedor_1: Optional[str] = None
    p_publico_1: Optional[Decimal] = 0
    p_publico_2: Optional[Decimal] = 0

    model_config = ConfigDict(from_attributes=True)


class ProductoCreate(BaseModel):
    codigo_barra: str
    codigo: Optional[str] = None
    nombre: str
    costo: Decimal
    p_publico_1: Decimal
    p_publico_2: Decimal
    proveedor_1: Optional[str] = None
    fecha_modificacion: date
class ProductoUpdate(BaseModel):
    codigo_barra: Optional[str] = None
    codigo: Optional[str] = None
    nombre: Optional[str] = None
    costo: Optional[Decimal] = None
    p_publico_1: Optional[Decimal] = None
    p_publico_2: Optional[Decimal] = None
    proveedor_1: Optional[str] = None
    fecha_modificacion: Optional[date] = None
