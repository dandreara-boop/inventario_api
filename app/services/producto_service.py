from datetime import date

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.producto import Producto
from app.models.proveedor import Proveedor
from app.utils.proveedores import obtener_codigo_proveedor_desde_codigo_producto


def completar_proveedor_1_desde_codigo_producto(db: Session, producto: Producto):
    codigo_proveedor = obtener_codigo_proveedor_desde_codigo_producto(producto.codigo)

    if not codigo_proveedor:
        return

    proveedor = (
        db.query(Proveedor)
        .filter(Proveedor.codigo == codigo_proveedor, Proveedor.activo.is_(True))
        .first()
    )

    if proveedor:
        producto.proveedor_1 = proveedor.nombre


def listar_productos(
    db: Session,
    query: str | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    limit: int = 10,
    offset: int = 0,
):
    consulta = db.query(Producto)

    if query and query.strip():
        q = query.strip()
        consulta = consulta.filter(
            or_(
                Producto.nombre.ilike(f"%{q}%"),
                Producto.codigo_barra.ilike(f"%{q}%"),
                Producto.codigo_interno.ilike(f"%{q}%"),
                Producto.codigo_proveedor.ilike(f"%{q}%"),
                Producto.proveedor_1.ilike(f"%{q}%"),
                Producto.proveedor_2.ilike(f"%{q}%"),
            )
        )

    if fecha_desde:
        consulta = consulta.filter(Producto.fecha_modificacion >= fecha_desde)

    if fecha_hasta:
        consulta = consulta.filter(Producto.fecha_modificacion <= fecha_hasta)

    return (
        consulta.order_by(Producto.id.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def contar_productos(
    db: Session,
    query: str | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
):
    consulta = db.query(Producto)

    if query and query.strip():
        q = query.strip()
        consulta = consulta.filter(
            or_(
                Producto.nombre.ilike(f"%{q}%"),
                Producto.codigo_barra.ilike(f"%{q}%"),
                Producto.codigo_interno.ilike(f"%{q}%"),
                Producto.codigo_proveedor.ilike(f"%{q}%"),
                Producto.proveedor_1.ilike(f"%{q}%"),
                Producto.proveedor_2.ilike(f"%{q}%"),
            )
        )

    if fecha_desde:
        consulta = consulta.filter(Producto.fecha_modificacion >= fecha_desde)

    if fecha_hasta:
        consulta = consulta.filter(Producto.fecha_modificacion <= fecha_hasta)

    return consulta.count()


def crear_producto(db: Session, data):
    codigo_barra = data.codigo_barra.strip()

    existente = db.query(Producto).filter(Producto.codigo_barra == codigo_barra).first()
    if existente:
        return {"error": "duplicate_barcode"}

    producto = Producto(**data.model_dump())
    completar_proveedor_1_desde_codigo_producto(db, producto)
    producto.fecha_modificacion = date.today()
    db.add(producto)

    try:
        db.commit()
        db.refresh(producto)
        return producto
    except IntegrityError:
        db.rollback()
        return {"error": "duplicate_barcode"}


def actualizar_producto(db: Session, producto_id: int, data):
    producto = db.query(Producto).filter(Producto.id == producto_id).first()

    if not producto:
        return {"error": "not_found"}

    valores = data.model_dump(exclude_unset=True)

    if "codigo_barra" in valores:
        codigo_nuevo = valores["codigo_barra"].strip()
        duplicado = (
            db.query(Producto)
            .filter(Producto.codigo_barra == codigo_nuevo, Producto.id != producto_id)
            .first()
        )
        if duplicado:
            return {"error": "duplicate_barcode"}

        valores["codigo_barra"] = codigo_nuevo

    for key, value in valores.items():
        setattr(producto, key, value)

    completar_proveedor_1_desde_codigo_producto(db, producto)
    producto.fecha_modificacion = date.today()

    try:
        db.commit()
        db.refresh(producto)
        return producto
    except IntegrityError:
        db.rollback()
        return {"error": "duplicate_barcode"}


def buscar_productos(db: Session, query: str):
    return listar_productos(db=db, query=query)

def eliminar_producto(db: Session, producto_id: int):
    producto = db.query(Producto).filter(Producto.id == producto_id).first()

    if not producto:
        return {"error": "not_found"}

    db.delete(producto)
    db.commit()
    return {"ok": True}
