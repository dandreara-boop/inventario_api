from fastapi import APIRouter, Depends, HTTPException, Query, Security
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.proveedor import ProveedorCreate, ProveedorOut, ProveedorUpdate
from app.services.proveedor_service import (
    actualizar_proveedor,
    crear_proveedor,
    eliminar_proveedor,
    listar_proveedores,
    obtener_proveedor_por_codigo,
    obtener_proveedor_por_id,
)
from app.utils.security import require_auth

router = APIRouter(prefix="/proveedores", tags=["Proveedores"])


@router.get("/", response_model=list[ProveedorOut])
def obtener_proveedores(
    query: str | None = Query(None),
    activos: bool | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    return listar_proveedores(
        db=db,
        query=query,
        activos=activos,
        limit=limit,
        offset=offset,
    )


@router.get("/codigo/{codigo}", response_model=ProveedorOut)
def obtener_por_codigo(codigo: str, db: Session = Depends(get_db)):
    proveedor = obtener_proveedor_por_codigo(db, codigo)

    if not proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado.")

    return proveedor


@router.get("/{proveedor_id}", response_model=ProveedorOut)
def obtener_por_id(proveedor_id: int, db: Session = Depends(get_db)):
    proveedor = obtener_proveedor_por_id(db, proveedor_id)

    if not proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado.")

    return proveedor


@router.post("/", response_model=ProveedorOut)
def crear(
    data: ProveedorCreate,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    proveedor = crear_proveedor(db, data)

    if isinstance(proveedor, dict) and proveedor.get("error") == "duplicate_codigo":
        raise HTTPException(status_code=400, detail="Ya existe un proveedor con ese código.")

    return proveedor


@router.put("/{proveedor_id}", response_model=ProveedorOut)
def actualizar(
    proveedor_id: int,
    data: ProveedorUpdate,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    proveedor = actualizar_proveedor(db, proveedor_id, data)

    if isinstance(proveedor, dict):
        if proveedor.get("error") == "not_found":
            raise HTTPException(status_code=404, detail="Proveedor no encontrado.")
        if proveedor.get("error") == "duplicate_codigo":
            raise HTTPException(status_code=400, detail="Ya existe un proveedor con ese código.")

    return proveedor


@router.delete("/{proveedor_id}")
def eliminar(
    proveedor_id: int,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    resultado = eliminar_proveedor(db, proveedor_id)

    if isinstance(resultado, dict) and resultado.get("error") == "not_found":
        raise HTTPException(status_code=404, detail="Proveedor no encontrado.")

    return {"message": "Proveedor eliminado correctamente"}
