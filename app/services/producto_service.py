from datetime import date

from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.producto import Producto
from app.models.proveedor import Proveedor
from app.utils.codigos_productos import obtener_mayor_codigo, sugerir_siguiente_codigo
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
    proveedor_codigo: str | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    limit: int = 10,
    offset: int = 0,
):
    consulta = _filtrar_productos(
        db=db,
        query=query,
        proveedor_codigo=proveedor_codigo,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )

    if proveedor_codigo and proveedor_codigo.strip():
        productos = [
            producto
            for producto in consulta.order_by(Producto.id.asc()).all()
            if _es_codigo_6_cifras_de_proveedor(
                producto.codigo_barra,
                proveedor_codigo,
            )
        ]
        return productos[offset:offset + limit]

    return (
        consulta.order_by(Producto.id.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def contar_productos(
    db: Session,
    query: str | None = None,
    proveedor_codigo: str | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
):
    consulta = _filtrar_productos(
        db=db,
        query=query,
        proveedor_codigo=proveedor_codigo,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
    )

    if proveedor_codigo and proveedor_codigo.strip():
        return sum(
            1
            for producto in consulta.all()
            if _es_codigo_6_cifras_de_proveedor(
                producto.codigo_barra,
                proveedor_codigo,
            )
        )

    return consulta.count()


def _filtrar_productos(
    db: Session,
    query: str | None = None,
    proveedor_codigo: str | None = None,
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
                Producto.codigo.ilike(f"%{q}%"),
            )
        )

    codigo_proveedor = str(proveedor_codigo or "").strip()
    if codigo_proveedor:
        proveedor = (
            db.query(Proveedor)
            .filter(Proveedor.codigo == codigo_proveedor, Proveedor.activo.is_(True))
            .first()
        )
        filtros_proveedor = [
            Producto.codigo_proveedor == codigo_proveedor,
            Producto.codigo_barra.ilike(f"{codigo_proveedor}%"),
        ]
        if proveedor:
            filtros_proveedor.append(Producto.proveedor_1.ilike(proveedor.nombre))

        consulta = consulta.filter(
            or_(*filtros_proveedor),
            Producto.codigo_barra.isnot(None),
            Producto.codigo_barra.ilike(f"{codigo_proveedor}%"),
            func.length(Producto.codigo_barra) == 6,
        )

    if fecha_desde:
        consulta = consulta.filter(Producto.fecha_modificacion >= fecha_desde)

    if fecha_hasta:
        consulta = consulta.filter(Producto.fecha_modificacion <= fecha_hasta)

    return consulta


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


def _es_codigo_6_cifras_de_proveedor(codigo: str, proveedor_codigo: str) -> bool:
    codigo = str(codigo or "").strip()
    proveedor_codigo = str(proveedor_codigo or "").strip()

    return (
        codigo.isdigit()
        and len(codigo) == 6
        and codigo.startswith(proveedor_codigo)
    )


def buscar_productos_publicos(
    db: Session,
    query: str | None = None,
    proveedor_codigo: str | None = None,
    limit: int = 50,
):
    q = str(query or "").strip()
    codigo_proveedor = str(proveedor_codigo or "").strip()
    if not q and not codigo_proveedor:
        return []

    consulta = db.query(Producto)

    if q:
        consulta = consulta.filter(
            or_(
                Producto.codigo_barra.ilike(f"%{q}%"),
                Producto.codigo.ilike(f"%{q}%"),
                Producto.nombre.ilike(f"%{q}%"),
            )
        )

    if codigo_proveedor:
        proveedor = (
            db.query(Proveedor)
            .filter(Proveedor.codigo == codigo_proveedor, Proveedor.activo.is_(True))
            .first()
        )
        filtros_proveedor = [
            Producto.codigo_proveedor == codigo_proveedor,
            Producto.codigo_barra.ilike(f"{codigo_proveedor}%"),
        ]
        if proveedor:
            filtros_proveedor.append(Producto.proveedor_1.ilike(proveedor.nombre))

        consulta = consulta.filter(
            or_(*filtros_proveedor),
            Producto.codigo_barra.isnot(None),
            Producto.codigo_barra.ilike(f"{codigo_proveedor}%"),
            func.length(Producto.codigo_barra) == 6,
        )

        candidatos = (
            consulta
            .order_by(Producto.nombre.asc(), Producto.id.asc())
            .limit(max(limit * 5, limit))
            .all()
        )
        return [
            producto
            for producto in candidatos
            if _es_codigo_6_cifras_de_proveedor(
                producto.codigo_barra,
                codigo_proveedor,
            )
        ][:limit]

    return (
        consulta
        .order_by(Producto.nombre.asc(), Producto.id.asc())
        .limit(limit)
        .all()
    )


def obtener_ultimo_codigo_por_proveedor(db: Session, codigo_proveedor: str):
    codigo_proveedor = codigo_proveedor.strip()
    if len(codigo_proveedor) != 2 or not codigo_proveedor.isdigit():
        return {"error": "invalid_provider_code"}

    codigos = [
        row[0]
        for row in db.query(Producto.codigo_barra)
        .filter(Producto.codigo_barra.like(f"{codigo_proveedor}%"))
        .all()
        if row[0]
    ]

    ultimo_codigo = obtener_mayor_codigo(codigos, codigo_proveedor)

    return {
        "codigo_proveedor": codigo_proveedor,
        "ultimo_codigo": ultimo_codigo,
        "codigo_sugerido": sugerir_siguiente_codigo(codigo_proveedor, ultimo_codigo),
    }


def eliminar_producto(db: Session, producto_id: int):
    producto = db.query(Producto).filter(Producto.id == producto_id).first()

    if not producto:
        return {"error": "not_found"}

    db.delete(producto)
    db.commit()
    return {"ok": True}
