# Registro de cambios · BIOMA

**Autor:** Julián Camilo Quintero Martínez · Junior Infrastructure Engineer
**Fecha:** 6 de diciembre de 2026

---

## Versión 2.2 · 6 de diciembre de 2026

Nueva sección de la portada: "Red de micelio", una animación guiada por el scroll. No hay migraciones ni variables
de entorno nuevas.

### Agregado
- Escena fija de pantalla completa bajo el hero: al bajar cambian el hongo, su paleta de color, la palabra gigante
  del fondo, la tarjeta de datos (tipo, sabor, cómo y momento de uso), el medidor bienestar a cocina y la red de
  hifas, que brota desde la base de cada hongo y se dibuja distinta en cada escena.
- Siete ilustraciones SVG propias: un hongo de psilocibina como emblema psicodélico (solo arte, sin producto ni
  compra), melena de león, reishi, cordyceps, shiitake, ostra y cola de pavo.
- Precio y botones Agregar o Ver producto cuando la tienda tiene un producto que coincide con la especie.
- Navegación por puntos, barra de progreso, tema oscuro y diseño propio para celular.
- Alternativa estática (sin JavaScript o con reducir movimiento).
- 6 pruebas nuevas (153 en total).

## Versión 2.1 · 6 de diciembre de 2026

Mejora del catálogo y de la ficha de producto, tomando lo mejor del catálogo de Diferent 777 y adaptándolo a la
identidad de BIOMA. No hay migraciones ni variables de entorno nuevas.

### Agregado

**Catálogo (`/productos/` y categorías)**
- Barra fija con categorías, orden, tamaño de las fichas (2 a 6 columnas en escritorio, 1 a 3 en celular, recordado
  en el navegador) y panel de filtros.
- Filtros por precio, disponibilidad (considera el stock de las presentaciones) y ofertas (oferta manual o promoción
  vigente), con fichas de filtros activos que se quitan una a una.
- Orden "Mejor calificados" (solo reseñas aprobadas).
- Paginación de 24 productos con botón "Ver más productos" sin recargar; la numeración queda como respaldo sin JavaScript.
- Contenedor de hasta 1680 px para pantallas ultra anchas.
- Buscador con sugerencias de productos y categorías (`/buscar/sugerencias/`), limitado a la tienda actual.

**Tarjeta de producto**
- Segunda foto al pasar el cursor, corazón de deseos sin recargar (también sin sesión, que lleva al inicio de sesión),
  agregado rápido al carrito, calificación, aviso de pocas unidades.

**Ficha de producto**
- Galería con miniaturas verticales o horizontales, flechas, contador, fondo difuminado, zoom con el cursor, visor a
  pantalla completa con teclado y gestos, y video como miniatura de la galería.
- Caja de compra fija en el celular, cantidad limitada al stock de la presentación elegida, compartir por WhatsApp o
  copiando el enlace, resumen de reseñas con barras por estrellas, "Vistos recientemente" y `aggregateRating` en los
  datos estructurados.

### Cambiado
- `POR_PAGINA` del catálogo pasó de 12 a 24.
- La lista de deseos responde en JSON a las peticiones del navegador (el formulario normal sigue funcionando).
- El promedio de reseñas de la ficha se redondea hacia arriba en el punto medio (4,25 se muestra como 4,3).
- La lista de deseos precarga las presentaciones para no hacer una consulta por tarjeta.

### Pruebas
- 16 pruebas nuevas (147 en total). Revisión en Chrome en escritorio, pantalla de 2560 px, celular y modo oscuro.

---

## Versión 2.0 · 6 de diciembre de 2026

Rediseño y ampliación de BIOMA tomando como referencia las funciones de Diferent 777, adaptadas a la identidad, la
arquitectura multi-tienda y los modelos en español de BIOMA.

### Agregado

**Compra por WhatsApp**
- `apps/orders/whatsapp.py`: mensaje del pedido con número, productos, presentaciones, cupón, total y datos de entrega;
  normalización de números colombianos y tope de longitud de la URL.
- Página de confirmación que abre WhatsApp una sola vez, con cuenta regresiva de 4 segundos y opción de cancelar.
- Indicador de pasos en el checkout (Carrito, Tus datos, Confirmar por WhatsApp) y aceptación de términos obligatoria.
- `apps/orders/services.py`: creación del pedido en una sola transacción, descuento de stock atómico que impide vender
  más de lo disponible, y devolución o nuevo descuento de stock al cancelar o reactivar un pedido desde el admin.

**Tienda y contenido editable (`apps/storefront`, nueva)**
- Configuración de la tienda: hero, franja de anuncio, beneficios, títulos de cada sección, testimonio, bloque
  mayorista, llamado final, aviso de salud, medios de pago y datos de la empresa.
- Banners de portada, banners promocionales y tarjetas de guía.
- Páginas informativas por slug (cómo pagar, envíos, cambios, garantías, privacidad, términos, cookies, contacto).
- Boletín con protección contra robots y exportación de suscriptores a CSV desde el admin.
- Ubicación, mapa del sitio, `robots.txt` y `sitemap.xml` por tienda.
- Páginas de error 404 y 500 con la marca.
- Comando `seed_contenido` (idempotente, se ejecuta en cada despliegue) y opción `--demo` para desarrollo.
- Filtros de plantilla: precios en pesos, imágenes optimizadas de Cloudinary, estrellas de reseñas y conservación de
  filtros en la paginación.

**Catálogo**
- Portada nueva: categorías, contador de la promoción vigente, destacados, ofertas, novedades con filtro por categoría,
  recomendados, guías, bloque mayorista y llamado final.
- Listado con búsqueda, filtro por categoría y orden (novedades, destacados, precio, nombre); paginación que conserva los filtros.
- Ficha de producto con selector de presentaciones, precio que cambia al instante, galería, agregar al carrito sin
  recargar, botón de pregunta por WhatsApp, productos relacionados y datos estructurados para buscadores.
- Etiquetas de descuento y precio anterior en tarjetas y ficha.

**Asistente Micelio (`apps/support`)**
- Motor nuevo (`engine.py`, `knowledge.py`): tolerancia a errores de ortografía y tildes, detección de productos y
  categorías, contexto de la conversación, preguntas frecuentes del admin, estado de pedidos, ofertas y respuestas con
  los datos reales de la tienda.
- API en JSON con protección CSRF y límite de mensajes por minuto.
- Escalado a asesor con respuesta del equipo visible en el chat.
- Respaldo opcional con modelo de lenguaje vía OpenRouter (`llm.py`), apagado por defecto.
- Interfaz nueva: tarjetas de producto, sugerencias rápidas, indicador de escritura, reinicio de conversación, cierre
  con Esc y panel inferior en móvil.

**Diseño**
- Modo oscuro con interruptor en pixel art y sin parpadeo al recargar.
- Capa psicodélica (`magia.css`, `magia.js`): aurora, títulos iridiscentes, revelado al hacer scroll, bordes de color.
- Modo viaje opcional desde el pie de página.
- Pie de página con guirnalda de micelio animada, redes sociales, boletín y enlaces de ayuda.
- Aviso de cookies con preferencias.
- Botones flotantes de WhatsApp y Micelio.
- Versiones claras de los logos para el modo oscuro, favicon, icono para iPhone e imagen para redes sociales.

**Pruebas**
- 131 pruebas automatizadas en total, que cubren tienda, catálogo, carrito, pedidos, WhatsApp, stock, Micelio y pagos.

### Cambiado

- Plantillas base, menú, pie, carrito, checkout, mis pedidos, detalle de pedido, reporte de ventas, inicio de sesión y
  registro reescritos con la nueva identidad visual.
- Menú: se colapsa por debajo de 1200 px y entre 1200 y 1399 px muestra Deseos, Carrito e Iniciar sesión solo con
  ícono para que nada se parta en dos líneas.
- El carrito guarda líneas por producto y presentación, y sigue leyendo carritos antiguos.
- `build.sh` ejecuta `seed_contenido` después de las migraciones.
- `render.yaml` y `.env.example`: variables nuevas del asistente y `NEQUI_MODE=disabled`.
- Rutas: se eliminaron duplicados de `robots.txt`, `sitemap.xml` y páginas legales en `bioma_project/urls.py`.

### Corregido

- El carrito descarta líneas de productos eliminados o inactivos y ya no se considera lleno cuando solo tiene líneas
  inválidas.
- Imagen de las líneas del carrito unificada.
- Precio en datos estructurados sin separadores de miles locales.
- Historial enviado al modelo de lenguaje en orden cronológico y sin duplicar el último mensaje.
- Cancelar y reactivar un pedido ya no infla ni descuenta dos veces el stock.
- Una sugerencia rápida del chat ya no cerraba la ventana de Micelio.
- Promociones sin categoría ya no generaban error.
- Micelio entendía "energía para entrenar" como una pregunta de envíos (confundía "entrenar" con "entregar").
- Micelio respondía con un mensaje genérico a "¿qué hongo me ayuda a concentrarme?"; ahora reconoce objetivos dichos con
  verbos y adjetivos, y cuando hay varios objetivos recomienda un hongo para cada uno.
- "¿Cuánto vale el envío?" se tomaba como pregunta de precio de un producto.
- Relatos como "encontré unos hongos en el campo, ¿se pueden comer?" no activaban la advertencia de hongos silvestres.
- La respuesta sobre compras por volumen ahora usa el texto editable del admin y entiende "restaurantes" y "eventos".
- El chat no bajaba hasta el final cuando una respuesta traía botón y sugerencias; el botón quedaba medio oculto.

### Conservado sin cambios

- Colores, tipografía, logos originales y fondo de partículas.
- Arquitectura multi-tienda, cuentas con verificación en dos pasos, reseñas, lista de deseos, cupones, i18n y
  multi-moneda.
- Código de pagos Nequi y sus pruebas, inactivo.

### No portado de Diferent 777

- Funciones exclusivas de una tienda de ropa: looks, maniquí, guía y selector de tallas. Las tallas se sustituyeron por
  presentaciones (peso o formato) de cada producto.
- Pasarelas de pago en línea: por decisión del negocio, todos los pagos se coordinan por WhatsApp.
