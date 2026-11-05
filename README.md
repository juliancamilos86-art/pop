# BIOMA — Plataforma e-commerce (Fase 1)

Django 5 + Bootstrap 5 + PostgreSQL (Neon) + Wompi, lista para Render.
Multi-tenant por fila (una tienda = un `Tenant`, resuelto por dominio).

## 🔒 Seguridad — cero secretos en el código

- **No hay ninguna clave, contraseña ni token escrito en el repo.** Todo se lee
  con `python-decouple` desde variables de entorno (`config("...")`).
- `.env.example` es solo una plantilla de referencia — **nunca** contiene
  valores reales, y `.env` real está en `.gitignore`.
- En Render, cada variable sensible (`DJANGO_SECRET_KEY`, `DATABASE_URL`,
  claves de Wompi) se configura en **Dashboard → tu servicio → Environment**
  con `sync: false` en `render.yaml`, es decir: Render te obliga a pegarlas
  manualmente en su panel, nunca quedan en el archivo que subes a git.
- `settings/production.py` fuerza HTTPS, cookies seguras (`Secure`,
  `HttpOnly` vía Django por defecto), HSTS y `CSRF_TRUSTED_ORIGINS` explícito.
- Contraseñas de tarjeta: BIOMA **nunca** las toca. El flujo de Nequi push (el cliente aprueba en su app)
  en un iframe de Wompi (certificado PCI-DSS) — tu servidor solo recibe un
  webhook con el resultado (`APPROVED`/`DECLINED`), firmado con
  `NEQUI_*`.
- Contraseñas de usuarios: hasheadas por Django (PBKDF2 + salt) automáticamente.

## Qué incluye esta Fase 1 (probado y funcionando)

- Multi-tenant por dominio (`apps/tenants`) — cada tienda tiene su logo,
  colores y moneda.
- Cuentas: registro, login, perfil, roles cliente/admin/soporte (RF-01 a RF-04),
  **verificación en 2 pasos por correo opcional** (RF-06) y **eliminación de
  cuenta** con anonimización de datos (RF-07).
- Catálogo: listado con búsqueda/filtro/paginación, ficha de producto con
  galería, video embebido, variantes, stock en tiempo real (RF-08 a RF-13).
- **Recomendaciones personalizadas** por historial de compra/categoría, con
  fallback a productos populares para visitantes (RF-14/15).
- **Lista de deseos** (RF-16).
- Reseñas con moderación desde el admin (RF-18 a RF-20).
- **Cupones de descuento** (porcentaje/fijo, vigencia, usos máximos, monto
  mínimo) y **promociones automáticas** por categoría/producto (RF-21 a RF-24).
- Carrito en sesión, persistente (RF-25/26).
- Checkout guiado con aplicación de cupón en vivo (RF-27/28).
- pagos con Nequi (notificacion push en la app)
  confirmación server-to-server, reintentos de pago (RF-29 a RF-34).
- Seguimiento de pedidos (RF-35) y **notificación automática por correo** en
  cada cambio de estado (RF-37).
- **Multi-idioma** (ES/EN) vía Django i18n con selector en el menú (RF-38).
- **Multi-moneda**: precios almacenados en COP, filtro de conversión a otras
  divisas con tasas configurables (RF-39).
- **Chatbot de reglas** por palabras clave + **escalado a agente humano**,
  historial visible en el admin (RF-40 a RF-42).
- **Banner de consentimiento de cookies** (RF-43/44).
- **Páginas legales**: política de tratamiento de datos (Ley 1581/2012) y
  términos y condiciones (RF-45).
- Panel administrativo Django completo, incluida moderación de reseñas y
  aprobación de contenido (RF-46, 47, 48, 50).
- **Reporte de ventas** para staff: total confirmado, productos más vendidos,
  pedidos por estado (RF-49).
- Branding aplicado: Montserrat, verde selva `#20371A`, fondo blanco, tus
  dos logos.

## Qué queda fuera de esta entrega — y por qué ningún desarrollador te la
## puede dar "100% terminada" sin que tú actúes

Esto no es código que falte por escribir, son pasos que dependen de
decisiones y cuentas que solo tú puedes hacer:

- **Cuenta comercial de Wompi aprobada** (KYC del comercio) y sus llaves de
  producción — sin eso, el checkout solo puede funcionar en modo sandbox.
- **Dominio propio y certificado del servicio en Render** conectado a Neon.
- **Facturación electrónica DIAN**: requiere un proveedor tecnológico
  autorizado y tu resolución de facturación — es un trámite legal/contable,
  no una librería que se instale.
- **Pasarela internacional (Stripe)**: la arquitectura ya está lista para
  añadirla en `apps/payments/`, pero abrir la cuenta y activarla es tuyo.
- **Auditoría de seguridad / pentest real** para el 99.5% de disponibilidad y
  cumplimiento PCI-DSS a nivel de infraestructura — eso lo certifica un
  tercero, no se "programa".

Todo lo demás del documento de requerimientos (traducciones .po reales,
plantillas de correo con diseño HTML, tasas de cambio en vivo en vez de fijas,
tests automatizados) es trabajo incremental normal de cualquier producto en
producción — dímelo y seguimos puliendo pieza por pieza.

## Pasarela de pago: por qué Wompi

Para Colombia, **Wompi** (de Bancolombia) es la opción más sólida: cubre
tarjetas, PSE y Nequi con una sola integración, tiene el mejor soporte de PSE
del mercado local y ya está certificada PCI-DSS. Para clientes
internacionales, la arquitectura de `apps/payments` está pensada para sumar
**Stripe** como segunda pasarela sin tocar el resto del sistema — es la
opción con mejor cobertura global y documentación cuando llegues a esa fase.

## Despliegue en Render + Neon

1. **Neon**: crea un proyecto Postgres, copia el *connection string* en modo
   "Pooled connection".
2. **Wompi**: crea cuenta Nequi Conecta y solicita credenciales (sandbox o produccion)
   de **sandbox** primero (public key, private key, integrity secret, events
   secret). Configura el webhook `https://tu-app.onrender.com/pagos/webhook/nequi/<NEQUI_WEBHOOK_TOKEN>/`
   en el panel de Wompi.
3. **Render**: "New Web Service" → conecta este repo → Render detecta
   `render.yaml`. En la pestaña **Environment**, pega manualmente:
   - `DJANGO_SECRET_KEY` (genera una nueva, ver `.env.example`)
   - `DATABASE_URL` (la de Neon)
   - `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` con tu dominio de Render
   - Las 4 llaves de Wompi
4. Render ejecuta `build.sh` (instala deps, `collectstatic`, `migrate`) y
   levanta con Gunicorn.
5. Entra a `/admin/`, crea tu primer `Tenant` con el dominio exacto de Render
   (ej. `bioma.onrender.com`), y ya puedes cargar categorías/productos.

## Desarrollo local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # y edítalo con tus propios valores de prueba
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Sin `DATABASE_URL` en `.env`, el proyecto cae automáticamente a SQLite local
para que puedas probar sin depender de Neon.
