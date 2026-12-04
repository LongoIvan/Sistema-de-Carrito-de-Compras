import math
from decimal import Decimal


MAX_ENTERO = 2_147_483_647
MAX_PRECIO = Decimal("99999999.99")
MAX_NOMBRE_PRODUCTO = 150
MAX_DESCRIPCION = 5000


def entero_valido(valor, minimo=0):
    return (
        type(valor) is int
        and minimo <= valor <= MAX_ENTERO
    )


def precio_valido(valor):

    if type(valor) not in (int, float):
        return False

    if type(valor) is float and not math.isfinite(valor):
        return False

    precio = Decimal(str(valor))

    if not Decimal("0.01") <= precio <= MAX_PRECIO:
        return False

    return precio == precio.quantize(Decimal("0.01"))


def texto_valido(valor, maximo):
    return (
        isinstance(valor, str)
        and 0 < len(valor.strip()) <= maximo
        and "\x00" not in valor
    )