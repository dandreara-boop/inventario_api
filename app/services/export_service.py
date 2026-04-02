import csv
import io
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.producto import Producto
from app.utils.csv_mapping import CSV_TO_DB_MAPPING, CSV_EXPORT_ORDER


DB_TO_CSV_MAPPING = {v: k for k, v in CSV_TO_DB_MAPPING.items()}


def format_value(value):
    if value is None:
        return ""

    if isinstance(value, bool):
        return "1" if value else "0"

    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")

    if isinstance(value, Decimal):
        return str(value)

    return str(value)


def producto_to_csv_row(producto: Producto) -> list[str]:
    row = []

    for csv_column in CSV_EXPORT_ORDER:
        db_field = CSV_TO_DB_MAPPING[csv_column]
        value = getattr(producto, db_field, "")
        row.append(format_value(value))

    return row


def exportar_productos_csv(
    db: Session,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
) -> bytes:
    query = db.query(Producto).order_by(Producto.id.asc())

    if fecha_desde:
        query = query.filter(Producto.fecha_modificacion >= fecha_desde)

    if fecha_hasta:
        query = query.filter(Producto.fecha_modificacion <= fecha_hasta)

    productos = query.all()

    output = io.StringIO()
    writer = csv.writer(
        output,
        delimiter=";",
        lineterminator="\n",
        quoting=csv.QUOTE_MINIMAL,
    )

    # Le dice a Excel cuál es el separador
    #output.write("sep=;\n")

    for producto in productos:
        writer.writerow(producto_to_csv_row(producto))

    # UTF-8 con BOM para Excel
    return output.getvalue().encode("utf-8-sig")