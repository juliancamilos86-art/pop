from .cart import Carrito

def cart(request):
    return {'cart': Carrito(request)}