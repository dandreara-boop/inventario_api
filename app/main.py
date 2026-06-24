from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.productos import router as productos_router
from app.routers.auth import router as auth_router
from app.routers.proveedores import router as proveedores_router
from app.routers.remitos_ingreso import router as remitos_ingreso_router

from app.config import Base, engine

# 👇 IMPORTAR MODELOS
from app.models.producto import Producto
from app.models.proveedor import Proveedor
from app.models.remito_ingreso import RemitoIngreso, RemitoIngresoItem

app = FastAPI(title="Inventario API", version="1.0.0")

# 👇 CREAR TABLAS
Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(productos_router)
app.include_router(proveedores_router)
app.include_router(remitos_ingreso_router)


@app.get("/")
def root():
    return {"message": "API de inventario funcionando correctamente"}
