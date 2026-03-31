from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.productos import router as productos_router
from app.routers.auth import router as auth_router

app = FastAPI(title="Inventario API", version="1.0.0")

# -----------------------------
# CORS (IMPORTANTE)
# -----------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # después lo podemos restringir
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# Routers
# -----------------------------
app.include_router(auth_router)
app.include_router(productos_router)


@app.get("/")
def root():
    return {"message": "API de inventario funcionando correctamente"}