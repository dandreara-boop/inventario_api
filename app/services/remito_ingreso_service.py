import logging
from types import SimpleNamespace
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import String, cast, func, or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.models.producto import Producto
from app.models.remito_ingreso import RemitoIngreso, RemitoIngresoItem
from app.services.export_service import productos_a_csv
from app.utils.codigos_productos import (
    es_codigo_producto_valido,
    obtener_mayor_codigo,
    sugerir_siguiente_codigo,
)

logger = logging.getLogger(__name__)


def obtener_siguiente_numero_remito(db: Session) -> int:
    max_numero = db.query(func.max(RemitoIngreso.numero)).scalar()
    return 1 if max_numero is None else int(max_numero) + 1


def listar_remitos(
    db: Session,
    query: str | None = None,
    limit: int = 100,
    offset: int = 0,
):
    consulta = db.query(RemitoIngreso)

    if query and query.strip():
        q = query.strip()
        consulta = consulta.filter(
            or_(
                cast(RemitoIngreso.numero, String).ilike(f"%{q}%"),
                RemitoIngreso.proveedor_nombre.ilike(f"%{q}%"),
                RemitoIngreso.proveedor_codigo.ilike(f"%{q}%"),
            )
        )

    try:
        total = consulta.count()
        remitos = (
            consulta.order_by(RemitoIngreso.fecha.desc(), RemitoIngreso.numero.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
    except SQLAlchemyError:
        logger.exception(
            "Error al listar remitos de ingreso. Revise que las tablas "
            "remitos_ingreso y remitos_ingreso_items coincidan con los modelos."
        )
        raise

    return {
        "total": total,
        "items": [
            {
                "id": remito.id,
                "numero": remito.numero,
                "fecha": remito.fecha,
                "proveedor_codigo": remito.proveedor_codigo,
                "proveedor_nombre": remito.proveedor_nombre,
                "observaciones": remito.observaciones,
                "creado_en": remito.creado_en,
                "actualizado_en": remito.actualizado_en,
                "cantidad_items": len(remito.items),
            }
            for remito in remitos
        ],
    }


def obtener_remito_por_id(db: Session, remito_id: int):
    return (
        db.query(RemitoIngreso)
        .options(joinedload(RemitoIngreso.items).joinedload(RemitoIngresoItem.producto))
        .filter(RemitoIngreso.id == remito_id)
        .first()
    )


def crear_remito(db: Session, data):
    remito = RemitoIngreso(
        numero=obtener_siguiente_numero_remito(db),
        fecha=data.fecha,
        proveedor_codigo=data.proveedor_codigo.strip(),
        proveedor_nombre=data.proveedor_nombre.strip(),
        observaciones=data.observaciones,
    )
    db.add(remito)
    db.commit()
    db.refresh(remito)
    return obtener_remito_por_id(db, remito.id)


def actualizar_remito(db: Session, remito_id: int, data):
    remito = obtener_remito_por_id(db, remito_id)
    if not remito:
        return {"error": "not_found"}

    valores = data.model_dump(exclude_unset=True)
    for key, value in valores.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(remito, key, value)

    remito.actualizado_en = datetime.utcnow()
    db.commit()
    db.refresh(remito)
    return obtener_remito_por_id(db, remito.id)


def agregar_item_al_remito(db: Session, remito_id: int, data):
    remito = obtener_remito_por_id(db, remito_id)
    if not remito:
        return {"error": "not_found"}

    codigo_producto = data.codigo_producto.strip()
    proveedor_codigo = remito.proveedor_codigo.strip()
    proveedor_nombre = remito.proveedor_nombre.strip()
    codigo_barra = (data.codigo_barra or codigo_producto).strip()

    if not codigo_producto.startswith(proveedor_codigo):
        return {"error": "invalid_prefix"}

    producto = db.query(Producto).filter(Producto.codigo_barra == codigo_producto).first()
    if producto:
        item_existente = (
            db.query(RemitoIngresoItem)
            .filter(
                RemitoIngresoItem.remito_id == remito_id,
                or_(
                    RemitoIngresoItem.producto_id == producto.id,
                    RemitoIngresoItem.codigo_producto == codigo_producto,
                    RemitoIngresoItem.codigo_barra == codigo_producto,
                ),
            )
            .first()
        )
        if item_existente:
            return {"error": "duplicate_remito_item"}

        item = RemitoIngresoItem(
            remito_id=remito_id,
            producto_id=producto.id,
            codigo_producto=producto.codigo_barra,
            codigo_barra=producto.codigo_barra,
            nombre=producto.nombre,
            costo=_decimal_or_zero(producto.costo),
            p_publico_1=_decimal_or_zero(producto.p_publico_1),
            p_publico_2=_decimal_or_zero(producto.p_publico_2),
            proveedor_codigo=proveedor_codigo,
            proveedor_nombre=proveedor_nombre,
        )
    else:
        nombre = (data.nombre or "").strip()
        if not nombre:
            return {"error": "missing_new_product_data"}

        item_existente = (
            db.query(RemitoIngresoItem)
            .filter(
                RemitoIngresoItem.remito_id == remito_id,
                or_(
                    RemitoIngresoItem.codigo_producto == codigo_producto,
                    RemitoIngresoItem.codigo_barra == codigo_barra,
                ),
            )
            .first()
        )
        if item_existente:
            return {"error": "duplicate_remito_item"}

        producto = Producto(
            codigo_barra=codigo_producto,
            codigo=codigo_producto,
            nombre=nombre,
            costo=data.costo,
            p_publico_1=data.p_publico_1,
            p_publico_2=data.p_publico_2,
            proveedor_1=proveedor_nombre,
            fecha_modificacion=date.today(),
        )
        db.add(producto)
        db.flush()

        item = RemitoIngresoItem(
            remito_id=remito_id,
            producto_id=producto.id,
            codigo_producto=codigo_producto,
            codigo_barra=codigo_barra,
            nombre=nombre,
            costo=data.costo,
            p_publico_1=data.p_publico_1,
            p_publico_2=data.p_publico_2,
            proveedor_codigo=proveedor_codigo,
            proveedor_nombre=proveedor_nombre,
        )

    db.add(item)

    remito.actualizado_en = datetime.utcnow()
    try:
        db.commit()
        db.refresh(item)
        return item
    except IntegrityError:
        db.rollback()
        return {"error": "database_conflict"}


def eliminar_item_remito(db: Session, remito_id: int, item_id: int):
    item = (
        db.query(RemitoIngresoItem)
        .filter(RemitoIngresoItem.remito_id == remito_id, RemitoIngresoItem.id == item_id)
        .first()
    )
    if not item:
        return {"error": "not_found"}

    db.delete(item)
    remito = db.query(RemitoIngreso).filter(RemitoIngreso.id == remito_id).first()
    if remito:
        remito.actualizado_en = datetime.utcnow()
    db.commit()
    return {"ok": True}


def actualizar_item_remito(db: Session, remito_id: int, item_id: int, data):
    item = (
        db.query(RemitoIngresoItem)
        .filter(RemitoIngresoItem.remito_id == remito_id, RemitoIngresoItem.id == item_id)
        .first()
    )
    if not item:
        return {"error": "not_found"}

    valores = data.model_dump(exclude_unset=True)
    for key, value in valores.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(item, key, value)

    remito = db.query(RemitoIngreso).filter(RemitoIngreso.id == remito_id).first()
    if remito:
        remito.actualizado_en = datetime.utcnow()

    try:
        db.commit()
        db.refresh(item)
        return item
    except IntegrityError:
        db.rollback()
        return {"error": "database_conflict"}


def obtener_ultimo_codigo_producto_por_proveedor(db: Session, codigo_proveedor: str):
    codigo_proveedor = str(codigo_proveedor or "").strip()

    if len(codigo_proveedor) != 2 or not codigo_proveedor.isdigit():
        return {"error": "invalid_provider_code"}

    filas = (
        db.query(Producto.codigo_barra)
        .filter(Producto.codigo_barra.like(f"{codigo_proveedor}%"))
        .all()
    )

    codigos_validos = []

    for row in filas:
        codigo_barra = row[0]

        if codigo_barra is None:
            continue

        codigo_barra = str(codigo_barra).strip()

        # REGLA FINAL:
        # Solo se aceptan códigos de exactamente 6 cifras.
        # Los códigos largos quedan descartados.
        if not es_codigo_producto_valido(codigo_barra, codigo_proveedor):
            continue

        codigos_validos.append(codigo_barra)

    ultimo_codigo = obtener_mayor_codigo(codigos_validos, codigo_proveedor)
    codigo_sugerido = sugerir_siguiente_codigo(codigo_proveedor, ultimo_codigo)

    return {
        "codigo_proveedor": codigo_proveedor,
        "ultimo_codigo": ultimo_codigo,
        "codigo_sugerido": codigo_sugerido,
    }

def exportar_remito_csv(db: Session, remito_id: int) -> bytes | dict:
    remito = obtener_remito_por_id(db, remito_id)
    if not remito:
        return {"error": "not_found"}

    productos = [
        item.producto or _item_como_producto(item, remito)
        for item in remito.items
    ]
    return productos_a_csv(productos)




def _item_como_producto(item: RemitoIngresoItem, remito: RemitoIngreso):
    return SimpleNamespace(
        codigo_barra=item.codigo_barra or item.codigo_producto,
        codigo=item.codigo_producto,
        nombre=item.nombre,
        costo=item.costo,
        p_publico_1=item.p_publico_1,
        p_publico_2=item.p_publico_2,
        proveedor_1=item.proveedor_nombre or remito.proveedor_nombre,
        fecha_modificacion=remito.fecha,
    )


def _decimal_or_zero(value):
    return Decimal("0") if value is None else value
