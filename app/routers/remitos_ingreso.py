from fastapi import APIRouter, Depends, HTTPException, Query, Security
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.remito_ingreso import (
    RemitoIngresoCreate,
    RemitoIngresoItemCreate,
    RemitoIngresoItemOut,
    RemitoIngresoItemUpdate,
    RemitoIngresoListOut,
    RemitoIngresoOut,
    RemitoIngresoUpdate,
)
from app.services.remito_ingreso_service import (
    agregar_item_al_remito,
    actualizar_item_remito,
    actualizar_remito,
    crear_remito,
    eliminar_item_remito,
    exportar_remito_csv,
    listar_remitos,
    obtener_remito_por_id,
)
from app.utils.security import require_auth

router = APIRouter(prefix="/remitos-ingreso", tags=["Remitos de ingreso"])


@router.get("/", response_model=RemitoIngresoListOut)
def obtener_remitos(
    query: str | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    return listar_remitos(db=db, query=query, limit=limit, offset=offset)


@router.get("/{remito_id}", response_model=RemitoIngresoOut)
def obtener_remito(remito_id: int, db: Session = Depends(get_db)):
    remito = obtener_remito_por_id(db, remito_id)
    if not remito:
        raise HTTPException(status_code=404, detail="Remito no encontrado.")
    return remito


@router.post("/", response_model=RemitoIngresoOut)
def crear(
    data: RemitoIngresoCreate,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    return crear_remito(db, data)


@router.put("/{remito_id}", response_model=RemitoIngresoOut)
def actualizar(
    remito_id: int,
    data: RemitoIngresoUpdate,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    remito = actualizar_remito(db, remito_id, data)
    if isinstance(remito, dict) and remito.get("error") == "not_found":
        raise HTTPException(status_code=404, detail="Remito no encontrado.")
    return remito


@router.post("/{remito_id}/items", response_model=RemitoIngresoItemOut)
def agregar_item(
    remito_id: int,
    data: RemitoIngresoItemCreate,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    item = agregar_item_al_remito(db, remito_id, data)
    if isinstance(item, dict):
        if item.get("error") == "not_found":
            raise HTTPException(status_code=404, detail="Remito no encontrado.")
        if item.get("error") == "invalid_prefix":
            raise HTTPException(
                status_code=400,
                detail="El código del producto debe comenzar con el código del proveedor.",
            )
        if item.get("error") == "duplicate_remito_item":
            raise HTTPException(
                status_code=400,
                detail="El producto ya está cargado en este remito.",
            )
        if item.get("error") == "missing_new_product_data":
            raise HTTPException(
                status_code=400,
                detail="El nombre es obligatorio para crear un producto nuevo.",
            )
        if item.get("error") == "database_conflict":
            raise HTTPException(
                status_code=409,
                detail="No se pudo agregar el producto por un conflicto de datos.",
            )
    return item


@router.delete("/{remito_id}/items/{item_id}")
def eliminar_item(
    remito_id: int,
    item_id: int,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    resultado = eliminar_item_remito(db, remito_id, item_id)
    if isinstance(resultado, dict) and resultado.get("error") == "not_found":
        raise HTTPException(status_code=404, detail="Item no encontrado.")

    return {"message": "Item eliminado del remito. El producto asociado no fue eliminado."}


@router.put("/{remito_id}/items/{item_id}", response_model=RemitoIngresoItemOut)
def actualizar_item(
    remito_id: int,
    item_id: int,
    data: RemitoIngresoItemUpdate,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    item = actualizar_item_remito(db, remito_id, item_id, data)
    if isinstance(item, dict):
        if item.get("error") == "not_found":
            raise HTTPException(status_code=404, detail="Item no encontrado.")
        if item.get("error") == "database_conflict":
            raise HTTPException(
                status_code=409,
                detail="No se pudo actualizar el item por un conflicto de datos.",
            )
    return item


@router.get("/{remito_id}/exportar")
def exportar(remito_id: int, db: Session = Depends(get_db)):
    csv_bytes = exportar_remito_csv(db, remito_id)
    if isinstance(csv_bytes, dict) and csv_bytes.get("error") == "not_found":
        raise HTTPException(status_code=404, detail="Remito no encontrado.")

    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename=remito_ingreso_{remito_id}.csv"
        },
    )


@router.get("/{remito_id}/exportar-csv")
def exportar_csv(remito_id: int, db: Session = Depends(get_db)):
    return exportar(remito_id=remito_id, db=db)
