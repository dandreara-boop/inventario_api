from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import inspect, text

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import Base, engine
from app.models.producto import Producto  # noqa: F401
from app.models.proveedor import Proveedor  # noqa: F401
from app.models.remito_ingreso import RemitoIngreso, RemitoIngresoItem  # noqa: F401


@dataclass(frozen=True)
class ColumnFix:
    name: str
    ddl_type: str
    backfill_sql: str | None = None
    nullable: bool = True


EXPECTED_COLUMNS: dict[str, list[ColumnFix]] = {
    "remitos_ingreso": [
        ColumnFix("id", "INTEGER"),
        ColumnFix("numero", "INTEGER"),
        ColumnFix("fecha", "DATE"),
        ColumnFix(
            "proveedor_codigo",
            "VARCHAR(2)",
            "UPDATE remitos_ingreso SET proveedor_codigo = '00' WHERE proveedor_codigo IS NULL",
            nullable=False,
        ),
        ColumnFix(
            "proveedor_nombre",
            "VARCHAR(255)",
            "UPDATE remitos_ingreso SET proveedor_nombre = 'Proveedor sin nombre' WHERE proveedor_nombre IS NULL",
            nullable=False,
        ),
        ColumnFix("observaciones", "TEXT"),
        ColumnFix(
            "creado_en",
            "TIMESTAMP",
            "UPDATE remitos_ingreso SET creado_en = NOW() WHERE creado_en IS NULL",
            nullable=False,
        ),
        ColumnFix(
            "actualizado_en",
            "TIMESTAMP",
            "UPDATE remitos_ingreso SET actualizado_en = NOW() WHERE actualizado_en IS NULL",
            nullable=False,
        ),
    ],
    "remitos_ingreso_items": [
        ColumnFix("id", "INTEGER"),
        ColumnFix("remito_id", "INTEGER"),
        ColumnFix("producto_id", "INTEGER"),
        ColumnFix(
            "codigo_producto",
            "VARCHAR(100)",
            "UPDATE remitos_ingreso_items SET codigo_producto = '' WHERE codigo_producto IS NULL",
            nullable=False,
        ),
        ColumnFix("codigo_barra", "VARCHAR(50)"),
        ColumnFix(
            "nombre",
            "VARCHAR(255)",
            "UPDATE remitos_ingreso_items SET nombre = 'Producto sin nombre' WHERE nombre IS NULL",
            nullable=False,
        ),
        ColumnFix(
            "costo",
            "NUMERIC(12, 2)",
            "UPDATE remitos_ingreso_items SET costo = 0 WHERE costo IS NULL",
        ),
        ColumnFix(
            "p_publico_1",
            "NUMERIC(12, 2)",
            "UPDATE remitos_ingreso_items SET p_publico_1 = 0 WHERE p_publico_1 IS NULL",
        ),
        ColumnFix(
            "p_publico_2",
            "NUMERIC(12, 2)",
            "UPDATE remitos_ingreso_items SET p_publico_2 = 0 WHERE p_publico_2 IS NULL",
        ),
        ColumnFix(
            "proveedor_codigo",
            "VARCHAR(2)",
            "UPDATE remitos_ingreso_items SET proveedor_codigo = '00' WHERE proveedor_codigo IS NULL",
            nullable=False,
        ),
        ColumnFix(
            "proveedor_nombre",
            "VARCHAR(255)",
            "UPDATE remitos_ingreso_items SET proveedor_nombre = 'Proveedor sin nombre' WHERE proveedor_nombre IS NULL",
            nullable=False,
        ),
    ],
}


INDEXES: list[str] = [
    "CREATE INDEX IF NOT EXISTS ix_remitos_ingreso_numero ON remitos_ingreso (numero)",
    "CREATE INDEX IF NOT EXISTS ix_remitos_ingreso_proveedor_codigo ON remitos_ingreso (proveedor_codigo)",
    "CREATE INDEX IF NOT EXISTS ix_remitos_ingreso_items_remito_id ON remitos_ingreso_items (remito_id)",
    "CREATE INDEX IF NOT EXISTS ix_remitos_ingreso_items_producto_id ON remitos_ingreso_items (producto_id)",
    "CREATE INDEX IF NOT EXISTS ix_remitos_ingreso_items_codigo_producto ON remitos_ingreso_items (codigo_producto)",
    "CREATE INDEX IF NOT EXISTS ix_remitos_ingreso_items_codigo_barra ON remitos_ingreso_items (codigo_barra)",
    "CREATE INDEX IF NOT EXISTS ix_remitos_ingreso_items_proveedor_codigo ON remitos_ingreso_items (proveedor_codigo)",
]


def _column_names(table_name: str) -> set[str]:
    inspector = inspect(engine)
    return {column["name"] for column in inspector.get_columns(table_name)}


def _table_names() -> set[str]:
    return set(inspect(engine).get_table_names())


def main() -> None:
    print("Verificando tablas de remitos de ingreso...")
    Base.metadata.create_all(bind=engine)

    table_names = _table_names()
    added_columns: list[str] = []

    with engine.begin() as connection:
        for table_name, expected_columns in EXPECTED_COLUMNS.items():
            if table_name not in table_names:
                print(f"- {table_name}: no existia; fue creada por Base.metadata.create_all().")
                continue

            existing_columns = _column_names(table_name)
            for column in expected_columns:
                if column.name in existing_columns:
                    continue

                connection.execute(
                    text(
                        f"ALTER TABLE {table_name} "
                        f"ADD COLUMN IF NOT EXISTS {column.name} {column.ddl_type}"
                    )
                )
                added_columns.append(f"{table_name}.{column.name} ({column.ddl_type})")

                if column.backfill_sql:
                    connection.execute(text(column.backfill_sql))
                if not column.nullable:
                    connection.execute(
                        text(f"ALTER TABLE {table_name} ALTER COLUMN {column.name} SET NOT NULL")
                    )

        for index_sql in INDEXES:
            connection.execute(text(index_sql))

    if added_columns:
        print("Columnas agregadas:")
        for column in added_columns:
            print(f"- {column}")
    else:
        print("No faltaban columnas en remitos_ingreso ni remitos_ingreso_items.")

    print("Revision de schema dev finalizada.")


if __name__ == "__main__":
    main()
