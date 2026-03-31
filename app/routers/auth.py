from fastapi import APIRouter, HTTPException

from app.services.auth_service import login

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login")
def login_user(data: dict):
    username = data.get("username")
    password = data.get("password")

    token = login(username, password)

    if not token:
        raise HTTPException(status_code=401, detail="Credenciales inválidas")

    return {"access_token": token}