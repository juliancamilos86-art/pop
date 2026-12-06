"""
Carrito de compras en sesión.

Cada línea se identifica con la clave "<producto_id>:<variante_id>" (variante 0 = sin
presentación). Las claves antiguas que eran solo "<producto_id>" siguen funcionando, de modo que
los carritos abiertos durante un despliegue no se pierden.

La sesión solo guarda cantidades; precios, stock y promociones se leen siempre de la base de
datos, así el carrito nunca muestra ni cobra un precio desactualizado.
"""
from decimal import Decimal

from apps.catalog import services
from apps.catalog.models import Producto, ProductoVariante

SESSION_KEY = "cart"
MAX_POR_LINEA = 20


def _clave(producto_id, variante_id=0):
    return f"{int(producto_id)}:{int(variante_id or 0)}"


def _partir(clave):
    producto_id, _, variante_id = str(clave).partition(":")
    try:
        return int(producto_id), int(variante_id or 0)
    except ValueError:
        return None, 0


class Carrito:
    def __init__(self, request):
        self.session = request.session
        self.tenant = getattr(request, "tenant", None)
        datos = self.session.get(SESSION_KEY)
        self.cart = datos if isinstance(datos, dict) else {}
        self._items = None

    # ------------------------------------------------------------------ escritura
    def _guardar(self):
        self.session[SESSION_KEY] = self.cart
        self.session.modified = True
        self._items = None

    def agregar(self, producto, cantidad=1, variante=None, override_quantity=False):
        """Agrega (o fija) la cantidad de una línea. Devuelve (cantidad_final, fue_ajustada_por_stock)."""
        clave = _clave(producto.id, variante.id if variante else 0)
        actual = int(self.cart.get(clave, {}).get("cantidad", 0))
        deseada = int(cantidad) if override_quantity else actual + int(cantidad)
        tope = min(MAX_POR_LINEA, variante.stock if variante else producto.stock_total)
        final = max(1, min(deseada, max(tope, 0)))
        if tope <= 0:
            self.eliminar(clave)
            return 0, True
        self.cart[clave] = {"cantidad": final}
        self._guardar()
        return final, final != deseada

    def actualizar(self, clave, cantidad):
        """Fija la cantidad de una línea existente (0 la elimina)."""
        pid, vid = _partir(clave)
        if pid is None:
            return
        clave = _clave(pid, vid)
        if clave not in self.cart and str(pid) in self.cart:  # clave antigua
            self.cart[clave] = self.cart.pop(str(pid))
        if clave not in self.cart:
            return
        try:
            cantidad = int(cantidad)
        except (TypeError, ValueError):
            return
        if cantidad <= 0:
            self.eliminar(clave)
            return
        producto = Producto.objects.filter(id=pid, tenant=self.tenant, activo=True).first() if self.tenant else None
        if producto is None:
            self.eliminar(clave)
            return
        variante = ProductoVariante.objects.filter(id=vid, producto=producto).first() if vid else None
        self.agregar(producto, cantidad, variante, override_quantity=True)

    def eliminar(self, clave):
        # Acepta una clave, un id de producto o un objeto con .id
        if hasattr(clave, "id"):
            clave = clave.id
        pid, vid = _partir(clave)
        if pid is None:
            return
        for k in (_clave(pid, vid), str(pid)):
            if k in self.cart:
                del self.cart[k]
        self._guardar()

    def limpiar(self):
        self.cart = {}
        self.session.pop(SESSION_KEY, None)
        self.session.modified = True
        self._items = None

    clear = limpiar  # alias histórico

    # ------------------------------------------------------------------ lectura
    def __len__(self):
        return sum(int(v.get("cantidad", 0)) for v in self.cart.values())

    def __bool__(self):
        return bool(self.items())

    def items(self):
        """Líneas con producto, presentación, precio vigente y subtotal. Calculado una vez por petición."""
        if self._items is not None:
            return self._items
        pares = {k: _partir(k) for k in self.cart}
        ids = {pid for pid, _ in pares.values() if pid}
        if not self.tenant:
            self._items = []
            return self._items
        if not ids:
            self._items = []
            self._depurar([])
            return self._items
        productos = {
            p.id: p for p in services.attach_promociones(
                Producto.objects.filter(id__in=ids, tenant=self.tenant, activo=True)
                .select_related("categoria", "tenant").prefetch_related("imagenes", "variantes"),
                self.tenant,
            )
        }
        items = []
        for clave, (pid, vid) in pares.items():
            producto = productos.get(pid)
            if producto is None:
                continue
            variante = next((v for v in producto.presentaciones if v.id == vid), None) if vid else None
            if vid and variante is None:
                continue
            cantidad = int(self.cart[clave].get("cantidad", 1))
            stock = variante.stock if variante else producto.stock_total
            precio = variante.precio_actual if variante else producto.precio_actual
            precio_lista = variante.precio_base if variante else producto.precio
            principal = producto.imagen_principal
            imagen = variante.imagen if (variante and variante.imagen) else (principal.imagen if principal else None)
            items.append({
                "key": _clave(pid, vid),
                "producto": producto,
                "variante": variante,
                "cantidad": cantidad,
                "stock": stock,
                "disponible": stock >= cantidad,
                "imagen": imagen,  # archivo de imagen (ImageFieldFile) o None
                "precio": precio,
                "precio_lista": precio_lista,
                "tiene_descuento": precio < precio_lista,
                "subtotal": precio * cantidad,
                "total_precio": precio * cantidad,  # alias histórico de las plantillas
            })
        self._items = items
        self._depurar(items)
        return items

    def _depurar(self, items):
        """Quita de la sesión las líneas cuyo producto ya no existe, está inactivo o es de otra tienda."""
        validas = {i["key"] for i in items}

        def normal(clave):
            pid, vid = _partir(clave)
            return _clave(pid, vid) if pid else None

        obsoletas = [k for k in self.cart if normal(k) not in validas]
        if obsoletas:
            for k in obsoletas:
                self.cart.pop(k, None)
            self.session[SESSION_KEY] = self.cart
            self.session.modified = True

    def __iter__(self):
        return iter(self.items())

    def total(self):
        return sum((i["subtotal"] for i in self.items()), Decimal(0))

    get_total_precio = total
