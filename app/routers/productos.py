from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, Security, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.producto import Producto
from app.schemas.producto import ProductoCreate, ProductoOut, ProductoPublicOut, ProductoUpdate
from app.services.export_service import exportar_productos_csv
from app.services.import_service import importar_csv
from app.services.producto_service import (
    actualizar_producto,
    buscar_productos_publicos,
    buscar_productos,
    contar_productos,
    crear_producto,
    eliminar_producto,
    listar_productos,
    obtener_ultimo_codigo_por_proveedor,
)
from app.utils.security import require_auth

router = APIRouter(prefix="/productos", tags=["Productos"])

@router.get("/")
def obtener_productos(
    query: str | None = Query(None),
    proveedor_codigo: str | None = Query(None, min_length=2, max_length=2),
    fecha_desde: date | None = Query(None),
    fecha_hasta: date | None = Query(None),
    limit: int = Query(10, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    items = listar_productos(
        db=db,
        query=query,
        proveedor_codigo=proveedor_codigo,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        limit=limit,
        offset=offset,
    )

    total = contar_productos(
        db=db,
        query=query,
        proveedor_codigo=proveedor_codigo,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )

    return {
        "items": [ProductoOut.model_validate(item).model_dump() for item in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/buscar", response_model=list[ProductoOut])
def buscar(query: str = Query(...), db: Session = Depends(get_db)):
    return buscar_productos(db, query)


@router.get("/publicos/buscar", response_model=list[ProductoPublicOut])
def buscar_publico(
    query: str | None = Query(None),
    proveedor_codigo: str | None = Query(None, min_length=2, max_length=2),
    limit: int = Query(500, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return buscar_productos_publicos(
        db=db,
        query=query,
        proveedor_codigo=proveedor_codigo,
        limit=limit,
    )


@router.get("/ultimo-codigo/{codigo_proveedor}")
def ultimo_codigo_por_proveedor(codigo_proveedor: str, db: Session = Depends(get_db)):
    resultado = obtener_ultimo_codigo_por_proveedor(db, codigo_proveedor)
    if isinstance(resultado, dict) and resultado.get("error") == "invalid_provider_code":
        raise HTTPException(
            status_code=400,
            detail="El código de proveedor debe tener 2 dígitos.",
        )
    return resultado


@router.post("/", response_model=ProductoOut)
def crear(
    data: ProductoCreate,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    producto = crear_producto(db, data)

    if isinstance(producto, dict) and producto.get("error") == "duplicate_barcode":
        raise HTTPException(
            status_code=400,
            detail="Ya existe un producto con ese código de barras."
        )

    return producto


@router.put("/{producto_id}", response_model=ProductoOut)
def actualizar(
    producto_id: int,
    data: ProductoUpdate,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    producto = actualizar_producto(db, producto_id, data)

   
    if isinstance(producto, dict):
        if producto.get("error") == "not_found":
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado."
            )

        if producto.get("error") == "duplicate_barcode":
            raise HTTPException(
                status_code=400,
                detail="Ya existe otro producto con ese código de barras."
            )

    return producto

@router.delete("/{producto_id}")
def eliminar(
    producto_id: int,
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    resultado = eliminar_producto(db, producto_id)

    if isinstance(resultado, dict) and resultado.get("error") == "not_found":
        raise HTTPException(
            status_code=404,
            detail="Producto no encontrado."
        )

    return {"message": "Producto eliminado correctamente"}


@router.post("/importar-csv")
async def importar_productos_csv(
    file: UploadFile = File(...),
    replace_all: bool = Query(False),
    db: Session = Depends(get_db),
    _: None = Security(require_auth),
):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="El archivo debe ser .csv")

    content = await file.read()
    resultado = importar_csv(db, content, replace_all=replace_all)
    return resultado



@router.get("/exportar-csv")
def exportar_productos(
    query: str | None = None,
    proveedor_codigo: str | None = Query(None, min_length=2, max_length=2),
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    db: Session = Depends(get_db),
):
    csv_bytes = exportar_productos_csv(
        db=db,
        query=query,
        proveedor_codigo=proveedor_codigo,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )

    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": "attachment; filename=productos.csv"
        },
    )
