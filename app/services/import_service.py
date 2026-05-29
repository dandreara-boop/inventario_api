import csv
import io
from datetime import datetime, date
from decimal import Decimal, InvalidOperation

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.producto import Producto
from app.services.producto_service import completar_proveedor_1_desde_codigo_producto
from app.utils.csv_mapping import CSV_TO_DB_MAPPING, CSV_EXPORT_ORDER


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


def detectar_delimitador(texto: str) -> str:
    primera_linea = texto.splitlines()[0] if texto.splitlines() else ""
    if ";" in primera_linea:
        return ";"
    return ","


def es_fila_encabezado(fila: list[str]) -> bool:
    if not fila:
        return False

    columnas_esperadas = set(CSV_EXPORT_ORDER)
    fila_normalizada = {str(x).strip() for x in fila}

    coincidencias = len(columnas_esperadas.intersection(fila_normalizada))
    return coincidencias >= max(3, len(columnas_esperadas) // 2)


def construir_dict_desde_fila(fila: list[str]) -> dict:
    row_dict = {}

    for i, csv_column in enumerate(CSV_EXPORT_ORDER):
        row_dict[csv_column] = fila[i].strip() if i < len(fila) else ""

    return row_dict


def importar_csv(db: Session, file_bytes: bytes, replace_all: bool = False) -> dict:
    decoded = file_bytes.decode("utf-8-sig").strip()

    if not decoded:
        return {
            "insertados": 0,
            "actualizados": 0,
            "errores": ["El archivo CSV está vacío."],
        }

    lineas = decoded.splitlines()

    # Soporta la línea opcional: sep=;
    if lineas and lineas[0].strip().lower().startswith("sep="):
        lineas = lineas[1:]

    if not lineas:
        return {
            "insertados": 0,
            "actualizados": 0,
            "errores": ["El archivo CSV no contiene filas de datos."],
        }

    texto_limpio = "\n".join(lineas)
    delimitador = detectar_delimitador(texto_limpio)

    preview_reader = csv.reader(io.StringIO(texto_limpio), delimiter=delimitador)
    filas = list(preview_reader)

    if not filas:
        return {
            "insertados": 0,
            "actualizados": 0,
            "errores": ["No se pudieron leer filas del CSV."],
        }

    tiene_encabezado = es_fila_encabezado(filas[0])

    inserted = 0
    updated = 0
    errors = []
    seen_codigos = set()

    if replace_all:
        db.query(Producto).delete()
        db.commit()

    if tiene_encabezado:
        data_rows = filas[1:]
    else:
        data_rows = filas

    for row_number, fila in enumerate(data_rows, start=2 if tiene_encabezado else 1):
        try:
            if not fila or all(not str(c).strip() for c in fila):
                continue

            if tiene_encabezado:
                encabezados = filas[0]
                row = {
                    str(encabezados[i]).strip(): fila[i].strip() if i < len(fila) else ""
                    for i in range(len(encabezados))
                }
            else:
                row = construir_dict_desde_fila(fila)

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
                completar_proveedor_1_desde_codigo_producto(db, existente)
                updated += 1
            else:
                nuevo = Producto(**data)
                completar_proveedor_1_desde_codigo_producto(db, nuevo)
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
