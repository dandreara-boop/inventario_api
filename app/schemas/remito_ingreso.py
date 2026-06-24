from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class RemitoIngresoItemCreate(BaseModel):
    codigo_producto: str
    codigo_barra: Optional[str] = None
    nombre: Optional[str] = None
    costo: Decimal = Decimal("0")
    p_publico_1: Decimal = Decimal("0")
    p_publico_2: Decimal = Decimal("0")
    proveedor_codigo: str = Field(..., min_length=2, max_length=2)
    proveedor_nombre: str


class RemitoIngresoItemOut(BaseModel):
    id: int
    remito_id: int
    producto_id: Optional[int] = None
    codigo_producto: str
    codigo_barra: Optional[str] = None
    nombre: str
    costo: Decimal = Decimal("0")
    p_publico_1: Decimal = Decimal("0")
    p_publico_2: Decimal = Decimal("0")
    proveedor_codigo: str
    proveedor_nombre: str

    model_config = ConfigDict(from_attributes=True)


class RemitoIngresoItemUpdate(BaseModel):
    producto_id: Optional[int] = None
    codigo_producto: Optional[str] = None
    codigo_barra: Optional[str] = None
    nombre: Optional[str] = None
    costo: Optional[Decimal] = None
    p_publico_1: Optional[Decimal] = None
    p_publico_2: Optional[Decimal] = None
    proveedor_codigo: Optional[str] = Field(None, min_length=2, max_length=2)
    proveedor_nombre: Optional[str] = None


class RemitoIngresoCreate(BaseModel):
    fecha: date
    proveedor_codigo: str = Field(..., min_length=2, max_length=2)
    proveedor_nombre: str
    observaciones: Optional[str] = None


class RemitoIngresoUpdate(BaseModel):
    fecha: Optional[date] = None
    proveedor_codigo: Optional[str] = Field(None, min_length=2, max_length=2)
    proveedor_nombre: Optional[str] = None
    observaciones: Optional[str] = None


class RemitoIngresoOut(BaseModel):
    id: int
    numero: int
    fecha: date
    proveedor_codigo: str
    proveedor_nombre: str
    observaciones: Optional[str] = None
    creado_en: datetime
    actualizado_en: datetime
    items: list[RemitoIngresoItemOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class RemitoIngresoListItemOut(BaseModel):
    id: int
    numero: int
    fecha: date
    proveedor_codigo: str
    proveedor_nombre: str
    observaciones: Optional[str] = None
    creado_en: datetime
    actualizado_en: datetime
    cantidad_items: int = 0


class RemitoIngresoListOut(BaseModel):
    total: int
    items: list[RemitoIngresoListItemOut]


class UltimoCodigoProductoOut(BaseModel):
    codigo_proveedor: str
    ultimo_codigo: Optional[str] = None
    codigo_sugerido: Optional[str] = None
