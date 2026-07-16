from decimal import Decimal
from apps.catalog.models import Producto

SESSION_KEY = "carrito"


class Carrito:
    """
    Carrito basado en sesión (RF-25/26). Para invitados vive en cookies de
    sesión; para usuarios autenticados Django ya persiste la sesión en el
    backend de sesiones configurado, cumpliendo la persistencia entre visitas.
    """

    def __init__(self, request):
        self.session = request.session
        self.tenant = getattr(request, "tenant", None)
        data = self.session.get(SESSION_KEY)
        if data is None:
            data = {}
            self.session[SESSION_KEY] = data
        self.data = data

    def guardar(self):
        self.session.modified = True

    def agregar(self, producto: Producto, cantidad=1):
        pid = str(producto.id)
        if pid in self.data:
            self.data[pid]["cantidad"] += cantidad
        else:
            self.data[pid] = {"cantidad": cantidad, "precio": str(producto.precio)}
        self.guardar()

    def actualizar(self, producto_id, cantidad):
        pid = str(producto_id)
        if pid in self.data:
            if cantidad <= 0:
                del self.data[pid]
            else:
                self.data[pid]["cantidad"] = cantidad
            self.guardar()

    def eliminar(self, producto_id):
        pid = str(producto_id)
        if pid in self.data:
            del self.data[pid]
            self.guardar()

    def limpiar(self):
        self.session[SESSION_KEY] = {}
        self.guardar()

    def __iter__(self):
        ids = self.data.keys()
        productos = Producto.objects.filter(id__in=ids)
        mapa = {str(p.id): p for p in productos}
        for pid, item in self.data.items():
            producto = mapa.get(pid)
            if not producto:
                continue
            subtotal = Decimal(item["precio"]) * item["cantidad"]
            yield {"producto": producto, "cantidad": item["cantidad"], "subtotal": subtotal}

    def __len__(self):
        return sum(item["cantidad"] for item in self.data.values())

    def total(self):
        return sum(Decimal(item["precio"]) * item["cantidad"] for item in self.data.values())
