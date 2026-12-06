/*
 * BIOMA · widget de Micelio
 * Autor: Julián Camilo Quintero Martínez · Junior Infrastructure Engineer · 2026-12-06
 *
 * Conserva el hongo flotante y arrastrable de la versión original. Mejoras: todo el contenido del servidor se
 * pinta con textContent (sin innerHTML), cabecera CSRF, tarjetas de producto, sugerencias, indicador de escritura,
 * escalamiento a una persona (con sondeo de respuestas del equipo), bottom sheet en móvil y manejo de teclado (Esc, foco).
 */
(function () {
    "use strict";
    var raiz = document.getElementById("micelio");
    if (!raiz) return;
    var fab = document.getElementById("micelio-fab"), ventana = document.getElementById("micelio-ventana");
    var lista = document.getElementById("micelio-mensajes"), form = document.getElementById("micelio-form");
    var entrada = document.getElementById("micelio-input"), sugs = document.getElementById("micelio-sugerencias");
    var estado = document.getElementById("micelio-estado"), punto = fab.querySelector(".micelio-fab__punto");
    var API = { chat: raiz.dataset.apiChat, estado: raiz.dataset.apiEstado, escalar: raiz.dataset.apiEscalar };
    var TIENDA = raiz.dataset.tienda || "BIOMA";
    var SUGERENCIAS = ["Ver productos", "Ofertas", "¿Qué hongo me conviene?", "Envíos y pagos", "Hablar con un asesor"];
    var BIENVENIDA = "Hola, soy Micelio, el experto en hongos de " + TIENDA + ". Puedo ayudarte con productos, precios, ofertas, envíos, pagos y el estado de tus pedidos. ¿En qué te ayudo hoy?";

    var abierta = false, enviando = false, cargado = false, ultimoId = 0, escalada = false, sondeo = null;

    function csrf() {
        var m = document.querySelector('meta[name="csrf-token"]');
        if (m && m.content) return m.content;
        var c = document.cookie.split("; ").filter(function (x) { return x.indexOf("csrftoken=") === 0; })[0];
        return c ? decodeURIComponent(c.split("=")[1]) : "";
    }
    function el(tag, clase, texto) {
        var n = document.createElement(tag);
        if (clase) n.className = clase;
        if (texto !== undefined) n.textContent = texto;
        return n;
    }
    function bajar() { lista.scrollTop = lista.scrollHeight; }

    /* Solo enlaces internos o de WhatsApp: nunca se inyecta una URL arbitraria */
    function urlSegura(u, tipo) {
        if (typeof u !== "string") return null;
        if (tipo === "whatsapp") return /^https:\/\/wa\.me\/\d{8,15}(\?.*)?$/.test(u) ? u : null;
        return /^\/(?!\/)/.test(u) ? u : null;
    }

    function burbuja(origen, texto) {
        var m = el("div", "micelio-msg micelio-msg--" + (origen === "usuario" ? "usuario" : origen === "agente" ? "agente" : "bot"), texto);
        lista.appendChild(m);
        bajar();
        return m;
    }

    function tarjetas(items) {
        if (!items || !items.length) return;
        var caja = el("div", "micelio-tarjetas");
        items.slice(0, 4).forEach(function (t) {
            var url = urlSegura(t.url, "enlace");
            if (!url) return;
            var a = el("a", "micelio-tarjeta"); a.href = url;
            if (t.imagen && /^https?:\/\/|^\//.test(t.imagen)) { var img = el("img"); img.src = t.imagen; img.alt = ""; img.loading = "lazy"; img.width = 56; img.height = 56; a.appendChild(img); }
            else { a.appendChild(el("span", "micelio-tarjeta__vacio", "🍄")); }
            var info = el("div");
            info.appendChild(el("strong", "", String(t.nombre || "")));
            var precio = el("span", "micelio-tarjeta__precio", String(t.precio || ""));
            if (t.precio_antes) precio.appendChild(el("s", "", String(t.precio_antes)));
            info.appendChild(precio);
            if (t.agotado) { info.appendChild(el("br")); info.appendChild(el("span", "micelio-tarjeta__estado", "Agotado")); }
            a.appendChild(info);
            caja.appendChild(a);
        });
        if (caja.childNodes.length) { lista.appendChild(caja); bajar(); }
    }

    function accion(a) {
        if (!a || !a.tipo) return;
        var etiqueta = String(a.etiqueta || "Abrir");
        if (a.tipo === "escalar") {
            var b = el("button", "micelio-accion", etiqueta); b.type = "button";
            b.addEventListener("click", function () { b.disabled = true; escalar(); });
            lista.appendChild(b);
        } else {
            var url = urlSegura(a.url, a.tipo === "whatsapp" ? "whatsapp" : "enlace");
            if (!url) return;
            var l = el("a", "micelio-accion" + (a.tipo === "whatsapp" ? " micelio-accion--wa" : ""), etiqueta);
            l.href = url;
            if (a.tipo === "whatsapp") { l.target = "_blank"; l.rel = "noopener"; }
            lista.appendChild(l);
        }
        bajar();
    }

    function sugerir(items) {
        sugs.textContent = "";
        (items || []).slice(0, 6).forEach(function (s) {
            var c = el("button", "micelio-chip", String(s)); c.type = "button";
            c.addEventListener("click", function () { enviar(String(s)); });
            sugs.appendChild(c);
        });
        // Las sugerencias cambian la altura de la lista: se vuelve a bajar cuando ya ocupan su espacio.
        bajar();
        window.requestAnimationFrame(bajar);
    }

    function pintarBot(d) {
        burbuja("bot", d.texto || d.respuesta || "");
        tarjetas(d.tarjetas);
        accion(d.accion);
        sugerir(d.sugerencias);
    }

    function escribiendo(on) {
        var previo = lista.querySelector(".micelio-escribiendo");
        if (previo) previo.remove();
        if (on) { var t = el("div", "micelio-escribiendo"); t.setAttribute("aria-label", "Micelio está escribiendo"); t.appendChild(el("i")); t.appendChild(el("i")); t.appendChild(el("i")); lista.appendChild(t); bajar(); }
    }

    function peticion(url, opciones) {
        opciones = opciones || {};
        opciones.credentials = "same-origin";
        opciones.headers = Object.assign({ "Accept": "application/json", "X-CSRFToken": csrf() }, opciones.headers || {});
        return fetch(url, opciones).then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, status: r.status, j: j }; }); });
    }

    function enviar(texto) {
        texto = (texto || "").trim();
        if (!texto || enviando) return;
        enviando = true; form.querySelector("button").disabled = true;
        sugs.textContent = "";
        burbuja("usuario", texto);
        entrada.value = "";
        escribiendo(true);
        var inicio = Date.now();
        peticion(API.chat, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mensaje: texto }) })
            .then(function (res) {
                var espera = Math.max(0, 450 - (Date.now() - inicio));
                window.setTimeout(function () {
                    escribiendo(false);
                    if (res.ok) {
                        if (res.j.id) ultimoId = Math.max(ultimoId, res.j.id);
                        if (res.j.escalada) marcarEscalada();
                        pintarBot(res.j);
                    } else {
                        burbuja("bot", res.j.error || "Ocurrió un problema. Inténtalo de nuevo en un momento.");
                        sugerir(SUGERENCIAS);
                    }
                    terminar();
                }, espera);
            })
            .catch(function () {
                escribiendo(false);
                burbuja("bot", "No pude conectarme. Revisa tu conexión e inténtalo de nuevo.");
                terminar();
            });
    }
    function terminar() { enviando = false; form.querySelector("button").disabled = false; if (abierta) entrada.focus(); }

    function marcarEscalada() {
        escalada = true; estado.textContent = "Tu caso está con el equipo";
        if (!sondeo) sondeo = window.setInterval(revisar, 7000);
    }
    function escalar() {
        escribiendo(true);
        peticion(API.escalar, { method: "POST" }).then(function (res) {
            escribiendo(false);
            if (res.ok) {
                marcarEscalada();
                burbuja("bot", "Listo, pasé tu caso a una persona del equipo. Te responderá aquí lo antes posible. Si es urgente, también puedes escribirnos por WhatsApp.");
                accion({ tipo: "whatsapp", url: res.j.whatsapp_url, etiqueta: "Escribir por WhatsApp" });
            } else { burbuja("bot", "No pude pasar tu caso en este momento. Inténtalo de nuevo."); }
        }).catch(function () { escribiendo(false); burbuja("bot", "No pude conectarme. Inténtalo de nuevo."); });
    }

    /* Historial y mensajes nuevos del equipo */
    function pintarMensajes(msgs) {
        msgs.forEach(function (m) {
            ultimoId = Math.max(ultimoId, m.id);
            if (m.origen === "usuario") { burbuja("usuario", m.texto); return; }
            if (m.origen === "agente") { burbuja("agente", m.texto); if (!abierta && punto) punto.hidden = false; return; }
            var meta = m.meta || {};
            burbuja("bot", m.texto); tarjetas(meta.tarjetas); accion(meta.accion);
        });
    }
    function cargar() {
        return peticion(API.estado).then(function (res) {
            cargado = true;
            if (res.ok && res.j.mensajes && res.j.mensajes.length) {
                pintarMensajes(res.j.mensajes);
                if (res.j.escalada) marcarEscalada(); else sugerir(SUGERENCIAS);
            } else { burbuja("bot", BIENVENIDA); sugerir(SUGERENCIAS); }
        }).catch(function () { cargado = true; burbuja("bot", BIENVENIDA); sugerir(SUGERENCIAS); });
    }
    function revisar() {
        if (!escalada || document.hidden) return;
        peticion(API.estado + "?despues=" + ultimoId).then(function (res) { if (res.ok && res.j.mensajes && res.j.mensajes.length) pintarMensajes(res.j.mensajes); }).catch(function () { /* se reintenta */ });
    }

    /* ---------- Apertura, cierre y posición ---------- */
    function posicionar() {
        if (window.innerWidth <= 575) { ventana.style.cssText = ""; return; }
        var r = fab.getBoundingClientRect(), ancho = ventana.offsetWidth || 360, alto = ventana.offsetHeight || 540;
        var x = Math.min(Math.max(10, r.right - ancho), window.innerWidth - ancho - 10);
        var y = r.top - alto - 12;
        if (y < 10) y = Math.min(r.bottom + 12, window.innerHeight - alto - 10);
        ventana.style.left = x + "px"; ventana.style.top = Math.max(10, y) + "px"; ventana.style.right = "auto"; ventana.style.bottom = "auto";
    }
    function abrir() {
        abierta = true;
        ventana.hidden = false; ventana.classList.add("abierta");
        fab.setAttribute("aria-expanded", "true");
        if (punto) punto.hidden = true;
        posicionar();
        if (!cargado) cargar().then(function () { entrada.focus(); }); else { bajar(); entrada.focus(); }
    }
    function cerrar(devolverFoco) {
        abierta = false;
        ventana.classList.remove("abierta"); ventana.hidden = true;
        fab.setAttribute("aria-expanded", "false");
        if (devolverFoco) fab.focus();
    }

    /* Arrastre del hongo (ratón y táctil) con umbral de 5 px para distinguir clic de arrastre */
    var arr = null;
    fab.addEventListener("pointerdown", function (e) {
        if (e.button !== undefined && e.button !== 0) return;
        var r = fab.getBoundingClientRect();
        arr = { dx: e.clientX - r.left, dy: e.clientY - r.top, x0: e.clientX, y0: e.clientY, movio: false };
        fab.classList.remove("animar");
        try { fab.setPointerCapture(e.pointerId); } catch (err) { /* sin captura */ }
    });
    fab.addEventListener("pointermove", function (e) {
        if (!arr) return;
        if (Math.abs(e.clientX - arr.x0) > 5 || Math.abs(e.clientY - arr.y0) > 5) arr.movio = true;
        if (arr.movio) {
            var x = Math.min(Math.max(0, e.clientX - arr.dx), window.innerWidth - fab.offsetWidth);
            var y = Math.min(Math.max(0, e.clientY - arr.dy), window.innerHeight - fab.offsetHeight);
            fab.style.left = x + "px"; fab.style.top = y + "px"; fab.style.right = "auto"; fab.style.bottom = "auto";
            if (abierta) posicionar();
        }
    });
    function soltar() {
        if (!arr) return;
        var movio = arr.movio; arr = null;
        fab.classList.add("animar");
        fab._sinClic = movio;
        window.setTimeout(function () { fab._sinClic = false; }, 0);
    }
    fab.addEventListener("pointerup", soltar);
    fab.addEventListener("pointercancel", soltar);
    fab.addEventListener("click", function () {
        if (fab._sinClic) return;
        if (abierta) cerrar(false); else abrir();
    });

    document.addEventListener("click", function (e) {
        if (!abierta || window.innerWidth <= 575) return;
        // composedPath se calcula al despachar el evento: sigue siendo válido aunque el botón pulsado ya se haya retirado del DOM
        var ruta = e.composedPath ? e.composedPath() : [];
        if (ruta.indexOf(ventana) === -1 && ruta.indexOf(fab) === -1) cerrar(false);
    });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && abierta) cerrar(true); });
    window.addEventListener("resize", function () { if (abierta) posicionar(); });
    ventana.querySelector("[data-micelio-cerrar]").addEventListener("click", function () { cerrar(true); });
    ventana.querySelector("[data-micelio-reiniciar]").addEventListener("click", function () {
        lista.textContent = ""; sugs.textContent = "";
        burbuja("bot", BIENVENIDA); sugerir(SUGERENCIAS);
    });
    form.addEventListener("submit", function (e) { e.preventDefault(); enviar(entrada.value); });
    ventana.hidden = true;
})();
