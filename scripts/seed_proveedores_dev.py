import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

load_dotenv(ROOT / ".env.dev", override=True)

from app.config import Base, engine, SessionLocal  # noqa: E402
from app.models.proveedor import Proveedor  # noqa: E402


PROVEEDORES = [
    {"codigo": "01", "nombre": "Proveedor Norte"},
    {"codigo": "02", "nombre": "Proveedor Centro"},
    {"codigo": "03", "nombre": "Proveedor Sur"},
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        for data in PROVEEDORES:
            proveedor = (
                db.query(Proveedor)
                .filter(Proveedor.codigo == data["codigo"])
                .first()
            )

            if proveedor:
                proveedor.nombre = data["nombre"]
                proveedor.activo = True
            else:
                db.add(Proveedor(**data))

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
    print("Proveedores dev cargados correctamente.")
