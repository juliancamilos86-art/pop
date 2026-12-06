# BIOMA · Tienda en línea de hongos y productos naturales

**Autor:** Julián Camilo Quintero Martínez · Junior Infrastructure Engineer
**Fecha:** 6 de diciembre de 2026
**Versión:** 2.2 (catálogo mejorado y portada con Red de micelio)

---

## 1. Resumen

BIOMA es una tienda en línea construida con Django 5, multi-tienda por dominio, lista para desplegar en Render con
base de datos Neon (PostgreSQL) e imágenes en Cloudinary.

Esta versión toma como referencia el proyecto Diferent 777 y adapta todas sus funciones aplicables a la identidad de
BIOMA, que se conserva intacta: verde selva `#20371A`, verde musgo `#4A6B41`, salvia `#889E80`, tipografía Montserrat,
los logos originales y el fondo de partículas.

Puntos clave:

- **Pedidos y pagos solo por WhatsApp.** El cliente arma su carrito, registra el pedido y se abre WhatsApp con el
  resumen completo para confirmarlo y pagar con un asesor. El sitio no cobra nada ni pide datos de pago.
- **Asistente Micelio reescrito**: entiende frases con errores de ortografía, conoce el catálogo, precios y ofertas en
  tiempo real, consulta el estado de pedidos, responde preguntas frecuentes editables desde el admin y pasa la
  conversación a un asesor humano cuando hace falta.
- **Capa visual "magia psicodélica"** sobre la identidad existente: aurora de color, títulos iridiscentes, revelado
  suave al hacer scroll, pie de página con micelio nocturno y un **modo viaje** opcional más intenso.
- **Todo el contenido de la portada y de las páginas informativas se edita desde el admin**, sin tocar código.

---

## 2. Tecnologías

| Componente | Uso |
|---|---|
| Django 5.0 | Aplicación web, admin, autenticación |
| PostgreSQL (Neon) | Base de datos en producción; SQLite automático en local |
| Bootstrap 5.3 + Bootstrap Icons | Maquetación y componentes |
| Montserrat (Google Fonts) | Tipografía de marca |
| Cloudinary | Almacenamiento de imágenes de productos y banners |
| WhiteNoise | Archivos estáticos comprimidos en producción |
| Gunicorn + Render | Servidor y alojamiento |
| pytest-django | Pruebas automatizadas (153 pruebas) |
| OpenRouter (opcional, apagado) | Respaldo con modelo de lenguaje para el asistente |

---

## 3. Cómo compra un cliente

1. Navega el catálogo, filtra por categoría, precio u orden, y elige la presentación del producto (por ejemplo 50 g o
   100 g). El precio cambia al instante y respeta las promociones vigentes.
2. Agrega al carrito sin recargar la página. El contador del menú se actualiza solo.
3. En el carrito ajusta cantidades. Los precios siempre se recalculan desde la base de datos; el navegador nunca decide
   un precio.
4. En el checkout (requiere cuenta) llena sus datos de entrega, aplica un cupón si tiene y acepta términos y política de
   datos.
5. Al registrar el pedido se descuenta el stock y llega a la página de confirmación, que abre WhatsApp una sola vez,
   tras una cuenta regresiva de 4 segundos que se puede cancelar. El mensaje incluye número de pedido, productos,
   presentaciones, cupón, total y datos de entrega.
6. El asesor confirma y cobra por el medio que la tienda acepte. Desde el admin se cambia el estado del pedido; si se
   cancela, el stock se devuelve, y si se reactiva, se vuelve a descontar.

El número de WhatsApp se toma del campo `whatsapp` de la tienda (admin > Tenants). Si está vacío se usa
`SITE_WHATSAPP_NUMBER`. Un número de 10 dígitos que empiece por 3 se convierte automáticamente al formato
internacional de Colombia (57).

---

## 4. Asistente Micelio

El hongo flotante abre el chat. Se puede arrastrar a cualquier parte de la pantalla y en móvil el chat se abre como
panel inferior.

Qué sabe hacer:

- Buscar productos por nombre, categoría o descripción, aunque el cliente escriba sin tildes o con errores
  ("reishy", "melena de leon").
- Dar precios actualizados, presentaciones, promociones activas y disponibilidad, con tarjetas que enlazan al producto.
- Recomendar un hongo según lo que la persona busca (concentración, descanso, energía, defensas, digestión), aunque
  lo diga con verbos o frases como "para concentrarme", "duermo mal" o "ando cansado".
- Atender compras por volumen para negocios y eventos con un botón para cotizar por WhatsApp (usa el texto del bloque
  mayorista del admin).
- Consultar el estado de los pedidos del cliente que inició sesión.
- Responder envíos, pagos, cambios, garantías y horarios con la información real de la tienda.
- Responder preguntas frecuentes que el equipo crea en admin > Soporte > Preguntas frecuentes.
- Escalar a un asesor: la conversación queda marcada en el admin, el asesor responde desde allí y la respuesta aparece
  en el chat del cliente.

Límites de seguridad incorporados:

- No da dosis, tratamientos ni consejos médicos y lo dice explícitamente.
- No ayuda con hongos psicoactivos y advierte sobre el riesgo de consumir hongos silvestres (también cuando la persona
  cuenta que los encontró en el campo, el jardín o el bosque), con la línea de emergencias 123.
- Nunca pide datos de tarjetas ni contraseñas.
- Todo el texto se pinta de forma segura en el navegador (sin HTML del servidor), los enlaces se validan y hay un límite
  de mensajes por minuto (`BOT_MAX_MENSAJES_POR_MINUTO`).

Respaldo con modelo de lenguaje: viene **apagado** (`BOT_LLM_ENABLED=False`). Si se enciende con una clave de
OpenRouter, solo se usa cuando las reglas no encuentran respuesta, y **el texto que escribe el cliente se envía a ese
tercero**. Este modo está probado con simulaciones, no contra la API real.

---

## 5. Diseño y experiencia

- **Identidad conservada**: colores, logos originales (con versiones claras generadas para el modo oscuro) y el fondo
  de partículas, que ahora también reacciona al tema.
- **Modo claro y oscuro** con un interruptor ilustrado en pixel art. La preferencia se guarda y no hay parpadeo al
  recargar. El tema por defecto es claro.
- **Magia psicodélica**: aurora de color detrás del contenido, títulos con brillo iridiscente, bordes de color en las
  tarjetas al pasar el cursor, guirnalda de micelio luminoso en el pie de página.
- **Modo viaje**: un botón en el pie de página activa una versión más intensa (colores en rotación lenta, aurora más
  viva). No hay destellos ni parpadeos rápidos.
- **Accesibilidad**: si el sistema operativo tiene activado "reducir movimiento", se desactivan las animaciones y el
  modo viaje se oculta. Navegación por teclado (Esc cierra el chat), textos alternativos y etiquetas ARIA en
  los controles.
- **Botones flotantes**: WhatsApp a la izquierda y Micelio a la derecha, sin taparse entre sí.
- **Aviso de cookies** con opciones (aceptar todas, solo necesarias, configurar) y enlace permanente en el pie.
- **SEO**: títulos y descripciones por página, Open Graph, datos estructurados de producto, `sitemap.xml` y `robots.txt`
  generados por tienda.
- **Páginas de error 404 y 500** con la marca.

### Catálogo y ficha de producto (versión 2.1)

- **Barra fija del catálogo** (queda pegada bajo el encabezado): pestañas de categorías con desplazamiento lateral,
  orden (incluye "Mejor calificados"), tamaño de las fichas y panel de filtros.
- **Tamaño de las fichas ("Vista" más y menos)**: de 2 a 6 columnas en pantallas grandes (por defecto 4) y de 1 a 3
  en celular (por defecto 2). La elección se recuerda en el navegador. Cada página trae 24 productos, que se reparten
  en filas completas con 2, 3, 4 o 6 columnas.
- **Filtros** por rango de precio, solo disponibles (cuenta productos cuyo stock está en las presentaciones) y solo
  ofertas (oferta manual o promoción vigente por producto o categoría). Los filtros activos aparecen como fichas que se
  quitan una a una y se conservan al cambiar de orden, categoría o página.
- **"Ver más productos"** carga la siguiente página sin recargar; sin JavaScript queda la paginación numerada.
- **Tarjeta de producto**: segunda foto al pasar el cursor, corazón de deseos (sin sesión lleva al inicio de sesión),
  agregado rápido al carrito (si el producto tiene presentaciones lleva a la ficha para elegirla), calificación,
  aviso de pocas unidades y etiqueta de descuento.
- **Buscador con sugerencias** (desde 2 letras): productos y categorías de la tienda actual, con navegación por
  teclado. Sin JavaScript funciona la búsqueda normal.
- **Ficha de producto**: galería con miniaturas verticales (escritorio) u horizontales (celular), flechas, contador,
  fondo difuminado para fotos que no son cuadradas, zoom al pasar el cursor, visor a pantalla completa (teclado, deslizar
  con el dedo y zoom), video como una miniatura más de la galería (se carga solo al hacer clic), la foto de cada
  presentación reemplaza la principal, cantidad limitada al stock, caja de compra fija en el celular, compartir por
  WhatsApp o copiando el enlace, resumen de reseñas con barras por estrellas y "Vistos recientemente" (se guarda solo
  en el navegador de la persona).
- **Datos estructurados**: la ficha incluye `aggregateRating` cuando hay reseñas aprobadas.
- **Contenedor ancho**: el catálogo usa hasta 1680 px en pantallas ultra anchas.

---

## 6. Estructura del proyecto

| App | Responsabilidad |
|---|---|
| `apps/tenants` | Tiendas por dominio, datos de contacto, redes y WhatsApp |
| `apps/accounts` | Registro, inicio de sesión, perfil, verificación en dos pasos, eliminación de cuenta |
| `apps/catalog` | Categorías, productos, presentaciones, imágenes, reseñas, lista de deseos, páginas legales |
| `apps/promotions` | Cupones y promociones automáticas por producto o categoría |
| `apps/cart` | Carrito en sesión por producto y presentación |
| `apps/orders` | Checkout, mensaje de WhatsApp, pedidos, stock, reporte de ventas |
| `apps/storefront` | Contenido editable de la portada, banners, guías, boletín, páginas informativas, SEO |
| `apps/support` | Motor de Micelio, API del chat, preguntas frecuentes, conversaciones y escalado |
| `apps/payments` | Integración Nequi, **inactiva** (ver sección 10) |

### Red de micelio (portada con scroll)

Bloque de la portada, justo debajo del hero, que se recorre con el scroll: una escena fija cambia de hongo, de paleta
y de red de hifas (dibujada en canvas) a medida que se baja. Datos y reglas en `apps/catalog/red_micelio.py`;
plantilla `templates/includes/red_micelio.html`; ilustraciones SVG en `templates/includes/red_micelio_sprite.html`.

- La primera escena es el emblema psicodélico de BIOMA (un hongo de psilocibina ilustrado). Es solo arte: no
  está ligada a ningún producto ni tiene botón de compra. Las otras seis son hongos funcionales y comestibles.
- Si hay un producto cuyo nombre coincide con la especie (por alias), la escena muestra su precio y los botones
  Agregar o Ver producto; si no, ofrece buscarlo en la tienda o preguntar por WhatsApp. No requiere configuración.
- Sin JavaScript o con "reducir movimiento" se muestra como lista de tarjetas. Respeta el modo oscuro.

Plantillas en `templates/`, estilos en `static/css/` (`bioma.css`, `tienda.css`, `catalogo.css`, `magia.css`,
`tema.css`, `micelio.css`, `red-micelio.css`) y scripts en `static/js/` (`particles.js`, `tienda.js`, `catalogo.js`, `magia.js`,
`tema-pixel.js`, `pie.js`, `micelio.js`, `red-micelio.js`).

---

## 7. Qué se administra desde el admin

| Sección | Qué controla |
|---|---|
| Tenants | Nombre, dominio, WhatsApp, correo, dirección, horario, redes sociales |
| Configuración de la tienda | Textos del hero, franja de anuncio, beneficios, títulos de cada sección, testimonio, bloque mayorista, aviso de salud, medios de pago |
| Banners de portada y banners promocionales | Carrusel e imágenes con enlace |
| Tarjetas de guía | Bloque "Aprende del mundo fungi" |
| Páginas informativas | Cómo pagar, envíos, cambios, garantías, privacidad, términos, cookies, contacto |
| Suscriptores | Correos inscritos al boletín, con exportación a CSV |
| Productos, categorías, presentaciones, reseñas | Catálogo completo con moderación de reseñas |
| Cupones y promociones | Descuentos con vigencia, usos y monto mínimo |
| Pedidos | Estados, detalle y devolución automática de stock al cancelar |
| Preguntas frecuentes y conversaciones | Respuestas de Micelio y atención de chats escalados |

---

## 8. Variables de entorno

| Variable | Obligatoria | Descripción |
|---|---|---|
| `DJANGO_SECRET_KEY` | Sí | Clave secreta de Django |
| `DEBUG` | Sí | `False` en producción |
| `ALLOWED_HOSTS` | Sí | Dominios separados por coma |
| `CSRF_TRUSTED_ORIGINS` | Sí | Orígenes con `https://` |
| `DATABASE_URL` | Sí | Cadena de conexión de Neon (modo pooled) |
| `DB_SSL_REQUIRE` | No | `True` por defecto en producción |
| `SITE_URL` | Sí | URL pública, usada en sitemap, Open Graph y enlaces del mensaje de WhatsApp |
| `SITE_WHATSAPP_NUMBER` | Sí | Número de respaldo si la tienda no tiene uno en el admin |
| `CLOUDINARY_URL` | Sí | Credenciales de Cloudinary |
| `EMAIL_*`, `DEFAULT_FROM_EMAIL` | No | Correo para notificaciones y códigos de verificación |
| `BOT_LLM_ENABLED` | No | `False` por defecto |
| `OPENROUTER_API_KEY` | No | Solo si se activa el modelo de lenguaje |
| `BOT_LLM_MODEL`, `BOT_LLM_TIMEOUT` | No | Modelo y tiempo máximo de respuesta del respaldo |
| `BOT_MAX_MENSAJES_POR_MINUTO` | No | Límite por visitante, 20 por defecto |
| `NEQUI_MODE` | No | `disabled` (los pagos van por WhatsApp) |

Nunca se suben secretos al repositorio: todo se lee con `python-decouple` y `.env` está en `.gitignore`.
`.env.example` solo contiene valores de ejemplo.

---

## 9. Despliegue en Render y Neon

1. En Neon, crear el proyecto y copiar la cadena de conexión en modo "Pooled".
2. En Render, crear el servicio web desde el repositorio; `render.yaml` define la configuración. En Environment pegar
   las variables obligatorias de la sección 8.
3. Render ejecuta `build.sh`: instala dependencias, `collectstatic`, `migrate` y `seed_contenido`. Este último crea la
   configuración y las páginas informativas de cada tienda solo si no existen; nunca sobrescribe lo editado en el admin.
4. Entrar a `/admin/` y en Tenants revisar que el dominio sea exactamente el de Render (por ejemplo
   `bioma.onrender.com`). Llenar el campo **WhatsApp**, correo, horario y redes.
5. Revisar las páginas informativas (Cómo pagar, Envíos, Cambios, Garantías) y ajustar los textos a la operación real.
6. Cargar o revisar productos y sus presentaciones.

Para el plan gratuito de Render sin consola, `python manage.py bootstrap_bioma` crea el tenant y el superusuario a partir
de `BIOMA_TENANT_DOMINIO`, `BIOMA_TENANT_NOMBRE` y las variables de superusuario que documenta el propio comando.

---

## 10. Pagos en línea (Nequi): inactivos

Los pagos se coordinan exclusivamente por WhatsApp. El código de Nequi en `apps/payments` se conservó completo y con sus
pruebas, pero no está enlazado en el flujo de compra y `NEQUI_MODE` vale `disabled`. Para reactivarlo en el futuro se
necesitan credenciales de Nequi Conecta, configurar el webhook y volver a enlazar el paso de pago en el checkout.

---

## 11. Desarrollo local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env          # editar con valores de prueba
python manage.py migrate
python manage.py seed_contenido --demo   # crea la tienda "localhost" con catálogo de ejemplo
python manage.py createsuperuser
python manage.py runserver
```

Sin `DATABASE_URL`, el proyecto usa SQLite local. Abrir `http://localhost:8000/`.

---

## 12. Pruebas y verificación

```bash
pytest                                  # 153 pruebas
python manage.py check
python manage.py makemigrations --check --dry-run
```

Las pruebas cubren tenants, catálogo, presentaciones, promociones, cupones, carrito, checkout, mensaje de WhatsApp,
stock (incluida la cancelación y reactivación de pedidos), páginas informativas, boletín, SEO, Micelio (búsqueda con
errores, seguridad, límite de mensajes, escalado, respaldo simulado), pagos Nequi y el catálogo (filtros de precio,
disponibilidad y ofertas, valores inválidos en la URL, orden por calificación, paginación de 24 con "Ver más",
sugerencias aisladas por tienda, corazón sin recargar, tarjeta, resumen de reseñas, video y datos estructurados).

Además se recorrió el sitio en un navegador real (Chrome) en escritorio y móvil: portada, catálogo, ficha con cambio de
presentación, carrito, inicio de sesión, cupón, checkout, confirmación con apertura de WhatsApp, mis pedidos, Micelio,
modo oscuro, modo viaje, aviso de cookies, movimiento reducido y página 404, sin errores de consola ni desbordes
horizontales.

---

## 13. Pendientes que dependen del negocio

- Conectar un dominio propio y actualizar `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SITE_URL` y el dominio del tenant.
- Revisar con asesoría legal los textos de privacidad, términos y cookies cargados como base.
- Facturación electrónica DIAN: requiere proveedor autorizado y resolución de facturación.
- Fotografías reales de producto en Cloudinary.
- Si se quiere el respaldo con modelo de lenguaje: crear la clave de OpenRouter, activarlo y probarlo con conversaciones
  reales antes de dejarlo encendido.
