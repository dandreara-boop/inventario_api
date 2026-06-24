from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import text

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import engine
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
        ColumnFix("costo", "NUMERIC(12, 2)", "UPDATE remitos_ingreso_items SET costo = 0 WHERE costo IS NULL"),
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


def _columns(connection, table_name: str) -> list[dict]:
    rows = connection.execute(
        text(
            """
            SELECT
                column_name,
                data_type,
                character_maximum_length,
                numeric_precision,
                numeric_scale,
                is_nullable
            FROM information_schema.columns
            WHERE table_schema = current_schema()
              AND table_name = :table_name
            ORDER BY ordinal_position
            """
        ),
        {"table_name": table_name},
    ).mappings()

    columns = []
    for row in rows:
        data_type = str(row["data_type"]).upper()
        if row["character_maximum_length"]:
            data_type = f"VARCHAR({row['character_maximum_length']})"
        elif data_type == "NUMERIC" and row["numeric_precision"]:
            data_type = f"NUMERIC({row['numeric_precision']}, {row['numeric_scale']})"

        columns.append(
            {
                "name": row["column_name"],
                "type": data_type,
                "nullable": row["is_nullable"] == "YES",
            }
        )
    return columns


def _table_names(connection) -> set[str]:
    rows = connection.execute(
        text(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = current_schema()
              AND table_type = 'BASE TABLE'
            """
        )
    )
    return {row[0] for row in rows}


def _print_columns(connection, title: str, table_name: str) -> None:
    print(title, flush=True)
    for column in _columns(connection, table_name):
        nullable = "NULL" if column["nullable"] else "NOT NULL"
        print(f"- {column['name']}: {column['type']} {nullable}", flush=True)


def _column_names(connection, table_name: str) -> set[str]:
    return {column["name"] for column in _columns(connection, table_name)}


def _column_by_name(connection, table_name: str, column_name: str) -> dict | None:
    for column in _columns(connection, table_name):
        if column["name"] == column_name:
            return column
    return None


def _legacy_not_null_columns(connection, table_name: str) -> list[str]:
    expected = {column.name for column in EXPECTED_COLUMNS[table_name]}
    legacy_columns = []
    for column in _columns(connection, table_name):
        if column["name"] not in expected and not column["nullable"]:
            legacy_columns.append(column["name"])
    return legacy_columns


def main() -> None:
    print("Verificando schema dev de remitos de ingreso...", flush=True)

    changes: list[str] = []

    with engine.begin() as connection:
        connection.execute(text("SET LOCAL lock_timeout = '5s'"))
        connection.execute(text("SET LOCAL statement_timeout = '60s'"))

        table_names = _table_names(connection)
        for table_name in EXPECTED_COLUMNS:
            if table_name in table_names:
                _print_columns(connection, f"Columnas actuales de {table_name}:", table_name)
            else:
                print(f"Tabla {table_name} no existe. Inicie la API para que create_all() la cree.", flush=True)

        for table_name, expected_columns in EXPECTED_COLUMNS.items():
            if table_name not in table_names:
                changes.append(f"{table_name}: no existe; no se aplicaron cambios")
                continue

            existing_columns = _column_names(connection, table_name)
            for column in expected_columns:
                if column.name in existing_columns:
                    continue

                connection.execute(
                    text(
                        f"ALTER TABLE {table_name} "
                        f"ADD COLUMN IF NOT EXISTS {column.name} {column.ddl_type}"
                    )
                )
                changes.append(f"{table_name}.{column.name}: agregada como {column.ddl_type}")

                if column.backfill_sql:
                    connection.execute(text(column.backfill_sql))
                    changes.append(f"{table_name}.{column.name}: valores NULL completados")

                if not column.nullable:
                    connection.execute(
                        text(f"ALTER TABLE {table_name} ALTER COLUMN {column.name} SET NOT NULL")
                    )
                    changes.append(f"{table_name}.{column.name}: marcado NOT NULL")

            if table_name == "remitos_ingreso":
                proveedor_id_column = _column_by_name(connection, table_name, "proveedor_id")
                if proveedor_id_column and not proveedor_id_column["nullable"]:
                    connection.execute(text("ALTER TABLE remitos_ingreso ALTER COLUMN proveedor_id DROP NOT NULL"))
                    changes.append("remitos_ingreso.proveedor_id: DROP NOT NULL aplicado; columna legacy conservada")

                numero_column = _column_by_name(connection, table_name, "numero")
                if numero_column and numero_column["type"].startswith("VARCHAR"):
                    non_numeric_count = connection.execute(
                        text(
                            """
                            SELECT COUNT(*)
                            FROM remitos_ingreso
                            WHERE numero IS NOT NULL
                              AND numero::text !~ '^[0-9]+$'
                            """
                        )
                    ).scalar_one()
                    if non_numeric_count:
                        changes.append(
                            "remitos_ingreso.numero: no se convirtio a INTEGER porque hay valores no numericos"
                        )
                    else:
                        connection.execute(
                            text(
                                """
                                ALTER TABLE remitos_ingreso
                                ALTER COLUMN numero TYPE INTEGER
                                USING numero::integer
                                """
                            )
                        )
                        changes.append("remitos_ingreso.numero: convertido de VARCHAR a INTEGER")

            for legacy_column in _legacy_not_null_columns(connection, table_name):
                if table_name == "remitos_ingreso" and legacy_column == "proveedor_id":
                    continue
                connection.execute(
                    text(f"ALTER TABLE {table_name} ALTER COLUMN {legacy_column} DROP NOT NULL")
                )
                changes.append(
                    f"{table_name}.{legacy_column}: DROP NOT NULL aplicado; columna legacy no esta en el modelo actual"
                )

        for index_sql in INDEXES:
            connection.execute(text(index_sql))

    print("Cambios realizados:")
    if changes:
        for change in changes:
            print(f"- {change}")
    else:
        print("- No hicieron falta cambios.")

    with engine.connect() as connection:
        for table_name in EXPECTED_COLUMNS:
            _print_columns(connection, f"Columnas finales de {table_name}:", table_name)

    print("Revision de schema dev finalizada.")


if __name__ == "__main__":
    main()
