from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.proveedor import Proveedor


def listar_proveedores(
    db: Session,
    query: str | None = None,
    activos: bool | None = None,
    limit: int = 100,
    offset: int = 0,
):
    consulta = db.query(Proveedor)

    if query and query.strip():
        q = query.strip()
        consulta = consulta.filter(
            or_(
                Proveedor.codigo.ilike(f"%{q}%"),
                Proveedor.nombre.ilike(f"%{q}%"),
                Proveedor.cuit.ilike(f"%{q}%"),
            )
        )

    if activos is not None:
        consulta = consulta.filter(Proveedor.activo == activos)

    return consulta.order_by(Proveedor.codigo.asc()).offset(offset).limit(limit).all()


def obtener_proveedor_por_id(db: Session, proveedor_id: int):
    return db.query(Proveedor).filter(Proveedor.id == proveedor_id).first()


def obtener_proveedor_por_codigo(db: Session, codigo: str):
    return db.query(Proveedor).filter(Proveedor.codigo == codigo.strip()).first()


def crear_proveedor(db: Session, data):
    valores = data.model_dump()
    valores["codigo"] = valores["codigo"].strip()
    valores["nombre"] = valores["nombre"].strip()

    proveedor = Proveedor(**valores)
    db.add(proveedor)

    try:
        db.commit()
        db.refresh(proveedor)
        return proveedor
    except IntegrityError:
        db.rollback()
        return {"error": "duplicate_codigo"}


def actualizar_proveedor(db: Session, proveedor_id: int, data):
    proveedor = obtener_proveedor_por_id(db, proveedor_id)

    if not proveedor:
        return {"error": "not_found"}

    valores = data.model_dump(exclude_unset=True)
    if "codigo" in valores and valores["codigo"] is not None:
        valores["codigo"] = valores["codigo"].strip()
    if "nombre" in valores and valores["nombre"] is not None:
        valores["nombre"] = valores["nombre"].strip()

    for key, value in valores.items():
        setattr(proveedor, key, value)

    try:
        db.commit()
        db.refresh(proveedor)
        return proveedor
    except IntegrityError:
        db.rollback()
        return {"error": "duplicate_codigo"}


def eliminar_proveedor(db: Session, proveedor_id: int):
    proveedor = obtener_proveedor_por_id(db, proveedor_id)

    if not proveedor:
        return {"error": "not_found"}

    db.delete(proveedor)
    db.commit()
    return {"ok": True}
