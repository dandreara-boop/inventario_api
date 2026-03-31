import secrets

# usuario único (por ahora)
USERNAME = "admin"
PASSWORD = "1234"

# token en memoria
active_token = None


def login(username: str, password: str):
    global active_token

    if username == USERNAME and password == PASSWORD:
        active_token = secrets.token_hex(16)
        return active_token

    return None


def verify_token(token: str):
    return token == active_token