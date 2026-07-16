from .cart import Carrito


def cart(request):
    return {"carrito_actual": Carrito(request)}
