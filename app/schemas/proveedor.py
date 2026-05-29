from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ProveedorBase(BaseModel):
    codigo: str = Field(..., min_length=2, max_length=2, pattern=r"^\d{2}$")
    nombre: str
    cuit: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    observaciones: Optional[str] = None
    activo: bool = True


class ProveedorCreate(ProveedorBase):
    pass


class ProveedorUpdate(BaseModel):
    codigo: Optional[str] = Field(None, min_length=2, max_length=2, pattern=r"^\d{2}$")
    nombre: Optional[str] = None
    cuit: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    observaciones: Optional[str] = None
    activo: Optional[bool] = None


class ProveedorOut(ProveedorBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
