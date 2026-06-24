import logging

logger = logging.getLogger(__name__)


def es_codigo_producto_valido(codigo: str, codigo_proveedor: str) -> bool:
    codigo = str(codigo or "").strip()
    codigo_proveedor = str(codigo_proveedor or "").strip()

    return (
        codigo.isdigit()
        and len(codigo) == 6
        and codigo.startswith(codigo_proveedor)
    )


def obtener_mayor_codigo(codigos: list[str], codigo_proveedor: str) -> str | None:
    codigos_validos = [
        str(codigo).strip()
        for codigo in codigos
        if es_codigo_producto_valido(str(codigo).strip(), codigo_proveedor)
    ]

    if not codigos_validos:
        logger.info(
            "Sugerencia de codigo proveedor=%s codigos_validos=[] ultimo_codigo=None",
            codigo_proveedor,
        )
        return None

    ultimo_codigo = max(codigos_validos, key=lambda codigo: int(codigo[-4:]))
    logger.info(
        "Sugerencia de codigo proveedor=%s codigos_validos=%s ultimo_codigo=%s",
        codigo_proveedor,
        codigos_validos,
        ultimo_codigo,
    )
    return ultimo_codigo


def sugerir_siguiente_codigo(codigo_proveedor: str, ultimo_codigo: str | None) -> str | None:
    codigo_proveedor = str(codigo_proveedor or "").strip()

    if len(codigo_proveedor) != 2 or not codigo_proveedor.isdigit():
        return None

    if not ultimo_codigo:
        codigo_sugerido = f"{codigo_proveedor}0001"
        logger.info(
            "Sugerencia de codigo proveedor=%s ultimo_codigo=None codigo_sugerido=%s",
            codigo_proveedor,
            codigo_sugerido,
        )
        return codigo_sugerido

    ultimo_codigo = str(ultimo_codigo).strip()

    if not es_codigo_producto_valido(ultimo_codigo, codigo_proveedor):
        codigo_sugerido = f"{codigo_proveedor}0001"
        logger.info(
            "Sugerencia de codigo proveedor=%s ultimo_codigo_invalido=%s codigo_sugerido=%s",
            codigo_proveedor,
            ultimo_codigo,
            codigo_sugerido,
        )
        return codigo_sugerido

    correlativo_siguiente = int(ultimo_codigo[-4:]) + 1

    if correlativo_siguiente > 9999:
        logger.info(
            "Sugerencia de codigo proveedor=%s ultimo_codigo=%s codigo_sugerido=None",
            codigo_proveedor,
            ultimo_codigo,
        )
        return None

    codigo_sugerido = f"{codigo_proveedor}{correlativo_siguiente:04d}"
    logger.info(
        "Sugerencia de codigo proveedor=%s ultimo_codigo=%s codigo_sugerido=%s",
        codigo_proveedor,
        ultimo_codigo,
        codigo_sugerido,
    )
    return codigo_sugerido
