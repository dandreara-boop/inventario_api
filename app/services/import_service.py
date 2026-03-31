import csv
import io
from datetime import datetime, date
from decimal import Decimal, InvalidOperation

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.producto import Producto
from app.utils.csv_mapping import CSV_TO_DB_MAPPING


DECIMAL_FIELDS = {
    "iva",
    "costo",
    "ganancia_1",
    "p_publico_1",
    "ganancia_2",
    "p_publico_2",
    "ganancia_3",
    "p_publico_3",
    "ganancia_4",
    "p_publico_4",
    "costo_dolar",
    "ganancia_5",
    "p_publico_5",
    "ganancia_porc_sugerido",
    "precio_porc_sugerido",
    "precio_sugerido",
}

INTEGER_FIELDS = {
    "stock",
}

BOOLEAN_FIELDS = {
    "habil_costo_dolar",
}


def parse_date(value: str) -> date:
    if not value or not str(value).strip():
        return date.today()

    value = str(value).strip()

    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    return date.today()


def parse_decimal(value: str) -> Decimal:
    if value is None or str(value).strip() == "":
        return Decimal("0")

    value = str(value).strip().replace(",", ".")
    try:
        return Decimal(value)
    except (InvalidOperation, ValueError):
        return Decimal("0")


def parse_int(value: str) -> int:
    if value is None or str(value).strip() == "":
        return 0

    try:
        return int(float(str(value).strip().replace(",", ".")))
    except ValueError:
        return 0


def parse_bool(value: str) -> bool:
    if value is None:
        return False

    value = str(value).strip().lower()
    return value in {"1", "true", "t", "si", "sí", "yes", "y"}


def normalize_row(row: dict) -> dict:
    normalized = {}

    for csv_key, db_key in CSV_TO_DB_MAPPING.items():
        raw_value = row.get(csv_key, "")

        if db_key in DECIMAL_FIELDS:
            normalized[db_key] = parse_decimal(raw_value)
        elif db_key in INTEGER_FIELDS:
            normalized[db_key] = parse_int(raw_value)
        elif db_key in BOOLEAN_FIELDS:
            normalized[db_key] = parse_bool(raw_value)
        elif db_key == "fecha_modificacion":
            normalized[db_key] = parse_date(raw_value)
        else:
            normalized[db_key] = raw_value.strip() if isinstance(raw_value, str) else raw_value

    return normalized


def importar_csv(db: Session, file_bytes: bytes, replace_all: bool = False) -> dict:
    decoded = file_bytes.decode("utf-8-sig")
    csv_file = io.StringIO(decoded)
    reader = csv.DictReader(csv_file)

    inserted = 0
    updated = 0
    errors = []
    seen_codigos = set()

    if replace_all:
        db.query(Producto).delete()
        db.commit()

    for row_number, row in enumerate(reader, start=2):
        try:
            data = normalize_row(row)

            codigo_barra = data.get("codigo_barra")
            nombre = data.get("nombre")

            if not codigo_barra or not str(codigo_barra).strip():
                errors.append(f"Fila {row_number}: falta codigo_barra")
                continue

            if not nombre or not str(nombre).strip():
                errors.append(f"Fila {row_number}: falta nombre")
                continue

            if codigo_barra in seen_codigos:
                errors.append(f"Fila {row_number}: codigo_barra duplicado dentro del CSV ({codigo_barra})")
                continue

            seen_codigos.add(codigo_barra)

            existente = (
                db.query(Producto)
                .filter(Producto.codigo_barra == codigo_barra)
                .first()
            )

            if existente:
                for key, value in data.items():
                    setattr(existente, key, value)
                updated += 1
            else:
                nuevo = Producto(**data)
                db.add(nuevo)
                inserted += 1

            db.commit()

        except IntegrityError as e:
            db.rollback()
            errors.append(f"Fila {row_number}: error de integridad ({str(e.orig)})")
        except Exception as e:
            db.rollback()
            errors.append(f"Fila {row_number}: {str(e)}")

    return {
        "insertados": inserted,
        "actualizados": updated,
        "errores": errors,
    }