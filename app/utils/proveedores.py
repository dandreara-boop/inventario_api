def obtener_codigo_proveedor_desde_codigo_producto(codigo_producto: str) -> str | None:
    if not codigo_producto:
        return None

    codigo = str(codigo_producto).strip()

    if len(codigo) < 2:
        return None

    codigo_proveedor = codigo[:2]
    if not codigo_proveedor.isdigit():
        return None

    return codigo_proveedor
