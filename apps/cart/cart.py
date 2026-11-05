from decimal import Decimal
from apps.catalog.models import Producto


class Carrito:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get('cart')
        if not cart:
            cart = self.session['cart'] = {}
        self.cart = cart

    def agregar(self, producto, cantidad=1, override_quantity=False):
        producto_id = str(producto.id)
        if producto_id not in self.cart:
            self.cart[producto_id] = {'cantidad': 0, 'precio': str(producto.precio)}
        
        if override_quantity:
            self.cart[producto_id]['cantidad'] = cantidad
        else:
            self.cart[producto_id]['cantidad'] += cantidad
            
        self.save()

    def eliminar(self, producto_id):
        # Acepta tanto el objeto como el ID
        if hasattr(producto_id, 'id'):
            producto_id = str(producto_id.id)
        else:
            producto_id = str(producto_id)
            
        if producto_id in self.cart:
            del self.cart[producto_id]
            self.save()

    def save(self):
        self.session.modified = True

    def __len__(self):
        return sum(item['cantidad'] for item in self.cart.values())

    def get_total_precio(self):
        return sum(Decimal(item['precio']) * item['cantidad'] for item in self.cart.values())

    # ALIAS PARA COMPATIBILIDAD CON TU CHECKOUT
    def total(self):
        return self.get_total_precio()

    def clear(self):
        del self.session['cart']
        self.session.modified = True

    def __iter__(self):
        producto_ids = self.cart.keys()
        productos = Producto.objects.filter(id__in=producto_ids)
        cart = self.cart.copy()
        for producto in productos:
            cart[str(producto.id)]['producto'] = producto
        for item in cart.values():
            item['precio'] = Decimal(item['precio'])
            item['total_precio'] = item['precio'] * item['cantidad']
            yield item