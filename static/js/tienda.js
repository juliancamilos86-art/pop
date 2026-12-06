/*
 * BIOMA · comportamiento general de la tienda
 * Autor: Julián Camilo Quintero Martínez · Junior Infrastructure Engineer · 2026-12-06
 * Sin dependencias (usa Bootstrap solo para el modal de zoom). Todo se engancha por atributos data-*.
 */
(function () {
    "use strict";
    var $ = function (s, r) { return (r || document).querySelector(s); };
    var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
    function csrf() {
        var m = $('meta[name="csrf-token"]');
        if (m && m.content) return m.content;
        var c = document.cookie.split("; ").filter(function (x) { return x.indexOf("csrftoken=") === 0; })[0];
        return c ? decodeURIComponent(c.split("=")[1]) : "";
    }
    function cop(n) { return "$" + Math.round(Number(n) || 0).toString().replace(/\B(?=(\d{3})+(?!\d))/g, "."); }

    /* ---------- Aviso breve (toast) accesible ---------- */
    function aviso(texto, tipo) {
        var caja = $("#bioma-avisos");
        if (!caja) {
            caja = document.createElement("div");
            caja.id = "bioma-avisos";
            caja.setAttribute("role", "status");
            caja.setAttribute("aria-live", "polite");
            caja.style.cssText = "position:fixed;right:1rem;top:5.5rem;z-index:20001;display:grid;gap:.5rem;max-width:min(22rem,calc(100vw - 2rem))";
            document.body.appendChild(caja);
        }
        var d = document.createElement("div");
        d.className = "alert alert-" + (tipo || "success") + " shadow mb-0 py-2";
        d.textContent = texto;
        caja.appendChild(d);
        window.setTimeout(function () { d.remove(); }, 4200);
    }
    window.biomaAviso = aviso;
    window.biomaUtil = { csrf: csrf, cop: cop, aviso: aviso };

    /* ---------- Zoom de imágenes ---------- */
    document.addEventListener("click", function (e) {
        var img = e.target.closest && e.target.closest("img[data-zoom]");
        if (!img) return;
        var modal = $("#imageZoomModal"), destino = $("#zoomedImage");
        if (!modal || !destino || !window.bootstrap) return;
        e.preventDefault();
        destino.src = img.getAttribute("data-zoom") || img.src;
        destino.alt = img.alt || "Imagen ampliada";
        window.bootstrap.Modal.getOrCreateInstance(modal).show();
    });

    /* ---------- Botón "volver arriba" ---------- */
    var arriba = $("[data-back-top]");
    if (arriba) {
        var revisar = function () { arriba.classList.toggle("visible", window.scrollY > 600); };
        window.addEventListener("scroll", revisar, { passive: true });
        arriba.addEventListener("click", function () {
            var quieto = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
            window.scrollTo({ top: 0, behavior: quieto ? "auto" : "smooth" });
        });
        revisar();
    }

    /* ---------- Selects que ordenan al cambiar ---------- */
    $$("select[data-autoenviar]").forEach(function (s) { s.addEventListener("change", function () { s.form.submit(); }); });

    /* ---------- Filtro por categoría en "recién llegados" ---------- */
    var grilla = $("#grilla-nuevos");
    if (grilla) {
        $$(".filtros-chip [data-filtro]").forEach(function (chip) {
            chip.addEventListener("click", function () {
                $$(".filtros-chip [data-filtro]").forEach(function (c) { c.classList.toggle("activo", c === chip); });
                var f = chip.getAttribute("data-filtro");
                $$("[data-categoria]", grilla).forEach(function (col) {
                    col.hidden = !(f === "todos" || col.getAttribute("data-categoria") === f);
                });
            });
        });
    }

    /* ---------- Cuenta regresiva de promoción ---------- */
    $$(".cuenta-regresiva[data-fin]").forEach(function (caja) {
        var fin = Date.parse(caja.getAttribute("data-fin"));
        if (isNaN(fin)) return;
        var d = $("[data-d]", caja), h = $("[data-h]", caja), m = $("[data-m]", caja), s = $("[data-s]", caja);
        function dos(n) { return (n < 10 ? "0" : "") + n; }
        function tic() {
            var r = Math.max(0, Math.floor((fin - Date.now()) / 1000));
            d.textContent = dos(Math.floor(r / 86400)); h.textContent = dos(Math.floor(r % 86400 / 3600));
            m.textContent = dos(Math.floor(r % 3600 / 60)); s.textContent = dos(r % 60);
            if (r <= 0) { caja.hidden = true; window.clearInterval(t); }
        }
        var t = window.setInterval(tic, 1000);
        tic();
    });

    /* ---------- Ficha de producto ---------- */
    /* La galería (miniaturas, flechas, zoom, visor y video) vive en catalogo.js. */
    var form = $("#form-compra");

    if (form) {
        var datos = {};
        try { datos = JSON.parse(form.getAttribute("data-variantes") || "{}"); } catch (e) { datos = {}; }
        var cantidad = $("#cantidad"), precio = $("#precio-actual"), antes = $("#precio-antes"), aviso_stock = $("#stock-aviso"), pct = $("#precio-pct"), barra_precio = $("#barra-precio");

        /* Mantiene la cantidad dentro del stock y apaga los botones que ya no pueden usarse */
        function sincronizarCantidad() {
            if (!cantidad) return;
            var max = Number(cantidad.max) || 99;
            var n = Math.min(max, Math.max(1, Math.floor(Number(cantidad.value)) || 1));
            cantidad.value = n;
            $$("[data-cant]", form).forEach(function (b) {
                var delta = Number(b.getAttribute("data-cant"));
                b.disabled = delta < 0 ? n <= 1 : n >= max;
            });
        }

        function aplicarVariante() {
            var sel = $('input[name="variante_id"]:checked', form);
            if (!sel || !datos[sel.value]) return;
            var v = datos[sel.value];
            if (precio) precio.textContent = cop(v.precio);
            if (barra_precio) barra_precio.textContent = cop(v.precio);
            if (antes) { antes.textContent = cop(v.precio_antes); antes.hidden = !(v.precio_antes > v.precio); }
            if (pct) pct.hidden = !(v.precio_antes > v.precio);
            if (cantidad) { cantidad.max = v.stock; sincronizarCantidad(); }
            if (aviso_stock) aviso_stock.textContent = v.stock <= 5 ? "Quedan " + v.stock + " unidad" + (v.stock === 1 ? "" : "es") + " de esta presentación." : "";
        }
        $$('input[name="variante_id"]', form).forEach(function (r) { r.addEventListener("change", aplicarVariante); });
        aplicarVariante();

        $$("[data-cant]", form).forEach(function (b) {
            b.addEventListener("click", function () {
                cantidad.value = (Number(cantidad.value) || 1) + Number(b.getAttribute("data-cant"));
                sincronizarCantidad();
            });
        });
        if (cantidad) { cantidad.addEventListener("change", sincronizarCantidad); sincronizarCantidad(); }

        /* Agregar sin recargar; si algo falla, se envía el formulario normal */
        form.addEventListener("submit", function (e) {
            if (!window.fetch) return;
            e.preventDefault();
            var boton = $("#btn-agregar", form), texto = boton.innerHTML;
            boton.disabled = true;
            fetch(form.action, {
                method: "POST", body: new FormData(form), credentials: "same-origin",
                headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json", "X-CSRFToken": csrf() }
            }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
              .then(function (res) {
                  aviso(res.j.mensaje || (res.ok ? "Agregado al carrito." : "No se pudo agregar."), res.ok ? "success" : "warning");
                  if (res.ok) {
                      $$("[data-cart-count]").forEach(function (b) { b.textContent = res.j.cantidad; });
                      boton.innerHTML = '<i class="bi bi-check2"></i> Agregado';
                      window.setTimeout(function () { boton.innerHTML = texto; }, 1800);
                  }
              })
              .catch(function () { form.submit(); })
              .then(function () { boton.disabled = false; });
        });
    }

    /* ---------- Enlaces de WhatsApp con el producto ---------- */
    $$("a[data-wa-producto]").forEach(function (a) {
        var base = (a.getAttribute("data-wa-base") || "").replace(/\D/g, "");
        if (!base) return;
        var texto = (a.getAttribute("data-wa-texto") || "") + " " + location.href.split("#")[0];
        a.href = "https://wa.me/" + base + "?text=" + encodeURIComponent(texto);
    });

    /* ---------- Confirmación: abrir WhatsApp al terminar la cuenta ---------- */
    var wa = $("#btn-whatsapp[data-abrir-solo]");
    if (wa) {
        var restante = 4, num = $("#cuenta"), cancelar = $("#cancelar-auto"), aviso_auto = $("#aviso-auto");
        var reloj = window.setInterval(function () {
            restante -= 1;
            if (num) num.textContent = restante;
            if (restante <= 0) { window.clearInterval(reloj); wa.click(); if (aviso_auto) aviso_auto.textContent = "Si WhatsApp no se abrió, usa el botón de arriba."; }
        }, 1000);
        if (cancelar) cancelar.addEventListener("click", function () { window.clearInterval(reloj); if (aviso_auto) aviso_auto.remove(); });
        wa.addEventListener("click", function () { window.clearInterval(reloj); });
    }

    /* ---------- Aviso de cookies ---------- */
    var banner = $("#cookieBanner");
    if (banner) {
        var KEY = "bioma-cookies";
        var leer = function () { try { return JSON.parse(localStorage.getItem(KEY)); } catch (e) { return null; } };
        var escribir = function (c) {
            c.fecha = new Date().toISOString();
            try { localStorage.setItem(KEY, JSON.stringify(c)); } catch (e) { /* modo privado: se pregunta de nuevo */ }
            window.biomaCookies.eleccion = c;
            document.dispatchEvent(new CustomEvent("bioma:cookies", { detail: c }));
        };
        var prefs = $("#cookiePrefs"), analisis = $("#cookieAnalytics"), publicidad = $("#cookieMarketing"), conf = $("#cookieConfigure"), guardar = $("#cookieSave");
        window.biomaCookies = {
            eleccion: leer(),
            permite: function (tipo) { return !!(this.eleccion && this.eleccion[tipo]); },
            abrir: function () { var c = this.eleccion || {}; analisis.checked = !!c.analisis; publicidad.checked = !!c.publicidad; banner.hidden = false; }
        };
        $$("[data-cookie-accept]", banner).forEach(function (b) { b.addEventListener("click", function () { escribir({ necesarias: true, analisis: true, publicidad: true }); banner.hidden = true; }); });
        $$("[data-cookie-necessary]", banner).forEach(function (b) { b.addEventListener("click", function () { escribir({ necesarias: true, analisis: false, publicidad: false }); banner.hidden = true; }); });
        conf.addEventListener("click", function () { var abrir = prefs.hidden; prefs.hidden = !abrir; guardar.hidden = !abrir; conf.setAttribute("aria-expanded", String(abrir)); });
        guardar.addEventListener("click", function () { escribir({ necesarias: true, analisis: analisis.checked, publicidad: publicidad.checked }); banner.hidden = true; });
        $$("[data-cookie-abrir]").forEach(function (el) { el.addEventListener("click", function () { window.biomaCookies.abrir(); }); });
        if (!window.biomaCookies.eleccion) window.setTimeout(function () { banner.hidden = false; }, 900);
    }
})();
