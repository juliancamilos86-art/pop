/*
 * BIOMA · catálogo y ficha de producto
 * Autor: Julián Camilo Quintero Martínez · Junior Infrastructure Engineer · 2026-12-06
 *
 * Todo se engancha por atributos data-*; sin JavaScript la tienda sigue funcionando (formularios normales,
 * paginación numerada, video como enlace). Requiere tienda.js (window.biomaUtil). Nada de lo que viene del
 * servidor o del navegador se inserta como HTML: se arma con textContent y atributos validados.
 */
(function () {
    "use strict";
    var $ = function (s, r) { return (r || document).querySelector(s); };
    var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
    var util = window.biomaUtil || {};
    var cop = util.cop || function (n) { return "$" + Math.round(Number(n) || 0).toString().replace(/\B(?=(\d{3})+(?!\d))/g, "."); };
    var aviso = util.aviso || function () {};
    var csrf = util.csrf || function () { return ""; };
    var quieto = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var punteroFino = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;

    function guardar(clave, valor) { try { localStorage.setItem(clave, valor); } catch (e) { /* modo privado */ } }
    function leer(clave) { try { return localStorage.getItem(clave); } catch (e) { return null; } }
    function urlSegura(u) { return typeof u === "string" && (/^https:\/\//.test(u) || /^\/(?!\/)/.test(u)); }
    function el(tag, clase, texto) {
        var n = document.createElement(tag);
        if (clase) n.className = clase;
        if (texto != null) n.textContent = texto;
        return n;
    }
    function icono(clase) { var i = el("i", "bi " + clase); i.setAttribute("aria-hidden", "true"); return i; }

    /* ---------- Altura del encabezado fijo (la barra del catálogo y la galería se pegan debajo) ---------- */
    var cabecera = $(".site-header");
    function medirCabecera() { if (cabecera) document.documentElement.style.setProperty("--alto-header", cabecera.offsetHeight + "px"); }
    medirCabecera();
    window.addEventListener("resize", medirCabecera, { passive: true });
    window.addEventListener("load", medirCabecera);

    /* ---------- Tamaño de las fichas (Vista − / +) ---------- */
    var grid = $("#grid-productos"), densidad = $("[data-densidad]");
    if (grid && densidad) {
        var menos = $("[data-densidad-menos]", densidad), mas = $("[data-densidad-mas]", densidad), valor = $("[data-densidad-valor]", densidad);
        var limites = function () {
            return window.matchMedia("(max-width: 767.98px)").matches
                ? { min: 1, max: 3, def: 2, clave: "bioma_cols_m" }
                : { min: 2, max: 6, def: 4, clave: "bioma_cols_d" };
        };
        var aplicar = function (n, persistir) {
            var l = limites();
            n = Math.min(l.max, Math.max(l.min, n));
            grid.style.setProperty("--cols", n);
            grid.setAttribute("data-cols", n);
            valor.textContent = n;
            menos.disabled = n <= l.min;
            mas.disabled = n >= l.max;
            if (persistir) guardar(l.clave, String(n));
            return n;
        };
        var actual = function () { var l = limites(), v = parseInt(leer(l.clave), 10); return isNaN(v) ? l.def : v; };
        var n = aplicar(actual(), false);
        densidad.hidden = false;
        menos.addEventListener("click", function () { n = aplicar(n - 1, true); });
        mas.addEventListener("click", function () { n = aplicar(n + 1, true); });
        window.addEventListener("resize", function () { n = aplicar(actual(), false); }, { passive: true });
    }

    /* ---------- En el celular, el panel de filtros se cierra solo al desplazarse (la barra queda fija y taparía los productos) ---------- */
    var panelFiltros = $("#panel-filtros");
    if (panelFiltros && window.bootstrap) {
        var yAbierto = 0;
        panelFiltros.addEventListener("shown.bs.collapse", function () { yAbierto = window.scrollY; });
        window.addEventListener("scroll", function () {
            if (!panelFiltros.classList.contains("show") || !window.matchMedia("(max-width: 767.98px)").matches) return;
            if (Math.abs(window.scrollY - yAbierto) > 140) window.bootstrap.Collapse.getOrCreateInstance(panelFiltros).hide();
        }, { passive: true });
    }

    /* ---------- "Ver más productos" sin recargar (la paginación numerada queda para quien no use JS) ---------- */
    var botonMas = $("[data-ver-mas]");
    if (botonMas && grid && window.fetch && window.DOMParser) {
        var clasica = $("#paginacion-clasica");
        botonMas.hidden = false;
        if (clasica) clasica.hidden = true;
        botonMas.addEventListener("click", function (e) {
            e.preventDefault();
            var destino = botonMas.href;
            botonMas.disabled = true;
            botonMas.textContent = "Cargando...";
            fetch(destino, { credentials: "same-origin", headers: { "X-Requested-With": "XMLHttpRequest" } })
                .then(function (r) { if (!r.ok) throw new Error("http"); return r.text(); })
                .then(function (html) {
                    var doc = new DOMParser().parseFromString(html, "text/html");
                    $$("#grid-productos > .producto-card", doc).forEach(function (card) { grid.appendChild(document.importNode(card, true)); });
                    var estado = $("[data-ver-mas-mostrados]"), nuevo = $("[data-ver-mas-mostrados]", doc), sig = $("[data-ver-mas]", doc);
                    if (estado && nuevo) estado.textContent = nuevo.textContent;
                    if (sig) { botonMas.href = sig.getAttribute("href"); botonMas.textContent = "Ver más productos"; botonMas.disabled = false; }
                    else botonMas.remove();
                })
                .catch(function () { window.location.href = destino; });
        });
    }

    /* ---------- Corazón (deseos) sin recargar: tarjetas y ficha ---------- */
    document.addEventListener("submit", function (e) {
        var f = e.target.closest && e.target.closest("form[data-deseo], form[data-deseo-ficha]");
        if (!f || !window.fetch) return;
        e.preventDefault();
        var boton = $("button", f);
        if (!boton || boton.disabled) return;
        boton.disabled = true;
        fetch(f.action, {
            method: "POST", credentials: "same-origin",
            headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json", "X-CSRFToken": csrf() }
        }).then(function (r) { if (!r.ok) throw new Error("http"); return r.json(); })
          .then(function (j) {
              if (!j.ok) throw new Error("respuesta");
              var activo = !!j.activo, i = $("i", boton);
              if (i) i.className = "bi bi-heart" + (activo ? "-fill" : "");
              boton.classList.toggle("activo", activo);
              boton.setAttribute("aria-pressed", String(activo));
              var nombre = f.getAttribute("data-nombre");
              if (nombre) boton.setAttribute("aria-label", (activo ? "Quitar " : "Guardar ") + nombre + (activo ? " de deseos" : " en deseos"));
              var texto = $("[data-deseo-texto]", f);
              if (texto) texto.textContent = activo ? "Quitar de mi lista de deseos" : "Guardar en mi lista de deseos";
              aviso(j.mensaje || (activo ? "Guardado en tu lista de deseos." : "Quitado de tu lista de deseos."), "success");
              boton.disabled = false;
          })
          .catch(function () { f.submit(); });
    });

    /* ---------- Agregar al carrito desde la tarjeta ---------- */
    document.addEventListener("submit", function (e) {
        var f = e.target.closest && e.target.closest("form[data-agregar-rapido]");
        if (!f || !window.fetch) return;
        e.preventDefault();
        var boton = $("button", f);
        if (!boton || boton.disabled) return;
        var icono_previo = boton.innerHTML;
        boton.disabled = true;
        fetch(f.action, {
            method: "POST", body: new FormData(f), credentials: "same-origin",
            headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json", "X-CSRFToken": csrf() }
        }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
          .then(function (res) {
              aviso(res.j.mensaje || (res.ok ? "Agregado al carrito." : "No se pudo agregar."), res.ok ? "success" : "warning");
              if (res.ok) {
                  $$("[data-cart-count]").forEach(function (b) { b.textContent = res.j.cantidad; });
                  boton.replaceChildren(icono("bi-check2"));
                  window.setTimeout(function () { boton.innerHTML = icono_previo; boton.disabled = false; }, 1500);
              } else boton.disabled = false;
          })
          .catch(function () { f.submit(); });
    });

    /* ---------- Buscador con sugerencias ---------- */
    var cajaBusqueda = $(".nav-search"), campo = cajaBusqueda && $('input[name="q"]', cajaBusqueda);
    if (campo && window.fetch) {
        var lista = el("ul", "sugerencias");
        lista.id = "sugerencias-lista";
        lista.setAttribute("role", "listbox");
        lista.hidden = true;
        cajaBusqueda.appendChild(lista);
        campo.setAttribute("role", "combobox");
        campo.setAttribute("aria-autocomplete", "list");
        campo.setAttribute("aria-expanded", "false");
        campo.setAttribute("aria-controls", lista.id);
        campo.setAttribute("autocomplete", "off");
        var espera = 0, peticion = null, activa = -1, opciones = [];

        var cerrar = function () { lista.hidden = true; campo.setAttribute("aria-expanded", "false"); campo.removeAttribute("aria-activedescendant"); activa = -1; };
        var marcar = function (i) {
            opciones.forEach(function (a, k) { a.classList.toggle("activa", k === i); a.setAttribute("aria-selected", String(k === i)); });
            activa = i;
            if (i >= 0) { campo.setAttribute("aria-activedescendant", opciones[i].id); opciones[i].scrollIntoView({ block: "nearest" }); }
            else campo.removeAttribute("aria-activedescendant");
        };
        var item = function (href, hijos, id) {
            var li = el("li"), a = el("a");
            li.setAttribute("role", "presentation");
            a.href = href; a.id = id; a.setAttribute("role", "option");
            hijos.forEach(function (h) { a.appendChild(h); });
            li.appendChild(a);
            return { li: li, a: a };
        };
        var pintar = function (datos, q) {
            lista.replaceChildren();
            opciones = [];
            var productos = (datos.productos || []).filter(function (p) { return urlSegura(p.url); });
            var categorias = (datos.categorias || []).filter(function (c) { return urlSegura(c.url); });
            if (categorias.length) {
                lista.appendChild(el("li", "sugerencias__tipo", "Categorías")).setAttribute("role", "presentation");
                categorias.forEach(function (c, k) {
                    var r = item(c.url, [icono("bi-tags"), el("span", "sugerencias__texto", c.nombre)], "sug-c" + k);
                    lista.appendChild(r.li); opciones.push(r.a);
                });
            }
            if (productos.length) {
                lista.appendChild(el("li", "sugerencias__tipo", "Productos")).setAttribute("role", "presentation");
                productos.forEach(function (p, k) {
                    var hijos = [];
                    if (urlSegura(p.imagen)) { var im = el("img"); im.src = p.imagen; im.alt = ""; im.width = 42; im.height = 42; im.loading = "lazy"; hijos.push(im); }
                    var t = el("span", "sugerencias__texto"), b = el("b", null, p.nombre), s = el("small", null, p.precio + (p.disponible ? "" : " · Agotado"));
                    if (p.antes) s.appendChild(el("s", null, p.antes));
                    t.appendChild(b); t.appendChild(s); hijos.push(t);
                    var r = item(p.url, hijos, "sug-p" + k);
                    lista.appendChild(r.li); opciones.push(r.a);
                });
            }
            if (!productos.length && !categorias.length) {
                var vacio = el("li", "sugerencias__tipo", "Sin coincidencias directas");
                vacio.setAttribute("role", "presentation");
                lista.appendChild(vacio);
            }
            var todo = item(cajaBusqueda.action + "?q=" + encodeURIComponent(q), [el("span", null, "Ver todos los resultados de \"" + q + "\"")], "sug-todo");
            todo.li.className = "sugerencias__todo";
            lista.appendChild(todo.li); opciones.push(todo.a);
            lista.hidden = false;
            campo.setAttribute("aria-expanded", "true");
            activa = -1;
        };
        campo.addEventListener("input", function () {
            window.clearTimeout(espera);
            var q = campo.value.trim();
            if (q.length < 2) { cerrar(); return; }
            espera = window.setTimeout(function () {
                if (peticion && peticion.abort) peticion.abort();
                peticion = window.AbortController ? new AbortController() : null;
                fetch((cajaBusqueda.getAttribute("data-sugerencias") || "/buscar/sugerencias/") + "?q=" + encodeURIComponent(q), {
                    credentials: "same-origin", headers: { "Accept": "application/json" }, signal: peticion ? peticion.signal : undefined
                }).then(function (r) { if (!r.ok) throw new Error("http"); return r.json(); })
                  .then(function (d) { if (campo.value.trim() === q) pintar(d, q); })
                  .catch(function () { /* sin sugerencias: la búsqueda normal sigue funcionando */ });
            }, 220);
        });
        campo.addEventListener("keydown", function (e) {
            if (lista.hidden || !opciones.length) return;
            if (e.key === "ArrowDown") { e.preventDefault(); marcar((activa + 1) % opciones.length); }
            else if (e.key === "ArrowUp") { e.preventDefault(); marcar(activa <= 0 ? opciones.length - 1 : activa - 1); }
            else if (e.key === "Enter" && activa >= 0) { e.preventDefault(); window.location.href = opciones[activa].href; }
            else if (e.key === "Escape") cerrar();
        });
        document.addEventListener("click", function (e) { if (!cajaBusqueda.contains(e.target)) cerrar(); });
    }

    /* ---------- Ficha de producto: galería, zoom, visor y video ---------- */
    var gal = $("[data-galeria]");
    var galeriaApi = null;
    if (gal) {
        var escenario = $("[data-escenario]", gal), principal = $("#img-principal"), fondo = $("#img-fondo");
        var cajaVideo = $("[data-video-escenario]", gal), miniaturas = $$(".miniatura:not(.miniatura--video)", gal), miniVideo = $(".miniatura--video", gal);
        var contador = $("[data-galeria-actual]", gal), indice = 0;

        var marcarMiniatura = function (activa) {
            miniaturas.concat(miniVideo ? [miniVideo] : []).forEach(function (m) {
                var on = m === activa;
                m.classList.toggle("activa", on);
                if (on) m.setAttribute("aria-current", "true"); else m.removeAttribute("aria-current");
                if (on && m.scrollIntoView && !quieto) m.scrollIntoView({ block: "nearest", inline: "nearest" });
            });
        };
        var salirVideo = function () {
            if (!cajaVideo || cajaVideo.hidden) return;
            cajaVideo.replaceChildren();
            cajaVideo.hidden = true;
            escenario.classList.remove("con-video");
        };
        var entrarVideo = function () {
            var url = miniVideo.getAttribute("data-video");
            if (!/^https:\/\//.test(url)) return;
            var f = document.createElement("iframe");
            f.src = url + (url.indexOf("?") > -1 ? "&" : "?") + "autoplay=1";
            f.title = "Video del producto";
            f.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
            f.setAttribute("referrerpolicy", "strict-origin-when-cross-origin");
            cajaVideo.replaceChildren(f);
            cajaVideo.hidden = false;
            escenario.classList.add("con-video");
            escenario.classList.remove("zoom");
            marcarMiniatura(miniVideo);
        };
        var ponerImagen = function (src, grande, respaldo) {
            if (!principal || !src) return;
            principal.src = src;
            principal.setAttribute("data-grande", grande || src);
            principal.removeAttribute("data-cargada");
            if (fondo) fondo.src = respaldo || src;
        };
        var mostrar = function (i) {
            if (!miniaturas.length) return;
            indice = (i + miniaturas.length) % miniaturas.length;
            var m = miniaturas[indice], mini = $("img", m);
            salirVideo();
            ponerImagen(m.getAttribute("data-src"), m.getAttribute("data-zoom"), mini ? mini.src : null);
            marcarMiniatura(m);
            if (contador) contador.textContent = String(indice + 1);
        };
        miniaturas.forEach(function (m, i) { m.addEventListener("click", function () { mostrar(i); }); });
        if (miniVideo) {
            miniVideo.addEventListener("click", entrarVideo);
            /* Si la portada del video no carga (sin internet o bloqueada), queda el fondo oscuro con el botón de reproducir */
            var portada = $("img", miniVideo);
            if (portada) {
                var quitar = function () { portada.remove(); };
                portada.addEventListener("error", quitar);
                if (portada.complete && portada.naturalWidth === 0) quitar();
            }
        }
        var prev = $("[data-galeria-prev]", gal), sig = $("[data-galeria-sig]", gal);
        if (prev) prev.addEventListener("click", function (e) { e.stopPropagation(); mostrar(indice - 1); });
        if (sig) sig.addEventListener("click", function (e) { e.stopPropagation(); mostrar(indice + 1); });

        /* Zoom al pasar el cursor (solo con mouse): carga la foto grande la primera vez */
        var cargarGrande = function () {
            var g = principal.getAttribute("data-grande");
            if (!g || principal.getAttribute("data-cargada") === g) return;
            var pre = new Image();
            pre.onload = function () { if (principal.getAttribute("data-grande") === g) { principal.src = g; principal.setAttribute("data-cargada", g); } };
            pre.src = g;
        };
        if (punteroFino && principal) {
            escenario.addEventListener("mousemove", function (e) {
                if (escenario.classList.contains("con-video") || e.target.closest("button")) { escenario.classList.remove("zoom"); return; }
                var r = escenario.getBoundingClientRect();
                principal.style.transformOrigin = ((e.clientX - r.left) / r.width * 100) + "% " + ((e.clientY - r.top) / r.height * 100) + "%";
                if (!escenario.classList.contains("zoom")) { escenario.classList.add("zoom"); cargarGrande(); }
            });
            escenario.addEventListener("mouseleave", function () { escenario.classList.remove("zoom"); });
        }

        /* Deslizar con el dedo para cambiar de imagen (el clic que sigue al gesto se ignora) */
        var deslizar = function (zona, izq, der) {
            var x0 = null, y0 = 0, hubo = false;
            zona.addEventListener("pointerdown", function (e) { if (e.pointerType !== "touch") return; x0 = e.clientX; y0 = e.clientY; hubo = false; });
            zona.addEventListener("pointerup", function (e) {
                if (x0 === null) return;
                var dx = e.clientX - x0, dy = e.clientY - y0;
                x0 = null;
                if (Math.abs(dx) > 45 && Math.abs(dy) < 70) { hubo = true; (dx < 0 ? izq : der)(); window.setTimeout(function () { hubo = false; }, 350); }
            });
            zona.addEventListener("pointercancel", function () { x0 = null; });
            zona.addEventListener("click", function (e) { if (hubo) { e.stopImmediatePropagation(); e.preventDefault(); hubo = false; } }, true);
        };
        if (miniaturas.length > 1) deslizar(escenario, function () { mostrar(indice + 1); }, function () { mostrar(indice - 1); });

        /* Visor a pantalla completa */
        var visor = null, visorImg, visorContador, visorMinis, previoFoco = null, visorIdx = 0;
        var lista_visor = function () {
            return miniaturas.map(function (m) { return { src: m.getAttribute("data-src"), grande: m.getAttribute("data-zoom") }; });
        };
        var pintarVisor = function (i) {
            var fotos = lista_visor();
            visorIdx = (i + fotos.length) % fotos.length;
            visorImg.classList.remove("zoom");
            visorImg.src = fotos[visorIdx].grande || fotos[visorIdx].src;
            visorImg.alt = (principal && principal.alt) || "Imagen del producto";
            visorContador.textContent = (visorIdx + 1) + " / " + fotos.length;
            $$("button", visorMinis).forEach(function (b, k) { b.classList.toggle("activa", k === visorIdx); });
            mostrar(visorIdx);
        };
        var cerrarVisor = function () {
            if (!visor || visor.hidden) return;
            visor.hidden = true;
            document.body.classList.remove("visor-abierto");
            document.removeEventListener("keydown", teclasVisor, true);
            if (previoFoco && previoFoco.focus) previoFoco.focus();
        };
        var teclasVisor = function (e) {
            if (e.key === "Escape") { e.preventDefault(); cerrarVisor(); }
            else if (e.key === "ArrowLeft") { e.preventDefault(); pintarVisor(visorIdx - 1); }
            else if (e.key === "ArrowRight") { e.preventDefault(); pintarVisor(visorIdx + 1); }
            else if (e.key === "Tab") {
                var foco = $$("button", visor).filter(function (b) { return !b.disabled && b.offsetParent !== null; });
                if (!foco.length) return;
                var primero = foco[0], ultimo = foco[foco.length - 1];
                if (e.shiftKey && document.activeElement === primero) { e.preventDefault(); ultimo.focus(); }
                else if (!e.shiftKey && document.activeElement === ultimo) { e.preventDefault(); primero.focus(); }
                else if (!visor.contains(document.activeElement)) { e.preventDefault(); primero.focus(); }
            }
        };
        var construirVisor = function () {
            visor = el("div", "visor");
            visor.hidden = true;
            visor.setAttribute("role", "dialog");
            visor.setAttribute("aria-modal", "true");
            visor.setAttribute("aria-label", "Imágenes del producto");
            var barra = el("div", "visor__barra");
            visorContador = el("span");
            var cerrar = el("button", "visor__cerrar");
            cerrar.type = "button"; cerrar.setAttribute("aria-label", "Cerrar visor"); cerrar.appendChild(icono("bi-x-lg"));
            cerrar.addEventListener("click", cerrarVisor);
            barra.appendChild(visorContador); barra.appendChild(cerrar);
            var escena = el("div", "visor__escena");
            visorImg = el("img", "visor__img");
            visorImg.alt = "";
            visorImg.addEventListener("click", function (e) {
                var r = visorImg.getBoundingClientRect();
                visorImg.style.transformOrigin = ((e.clientX - r.left) / r.width * 100) + "% " + ((e.clientY - r.top) / r.height * 100) + "%";
                visorImg.classList.toggle("zoom");
            });
            var fotos = lista_visor();
            escena.appendChild(visorImg);
            if (fotos.length > 1) {
                var a = el("button", "visor__flecha visor__flecha--prev"), b = el("button", "visor__flecha visor__flecha--sig");
                a.type = b.type = "button";
                a.setAttribute("aria-label", "Imagen anterior"); b.setAttribute("aria-label", "Imagen siguiente");
                a.appendChild(icono("bi-chevron-left")); b.appendChild(icono("bi-chevron-right"));
                a.addEventListener("click", function () { pintarVisor(visorIdx - 1); });
                b.addEventListener("click", function () { pintarVisor(visorIdx + 1); });
                escena.appendChild(a); escena.appendChild(b);
                deslizar(escena, function () { pintarVisor(visorIdx + 1); }, function () { pintarVisor(visorIdx - 1); });
            }
            visorMinis = el("div", "visor__miniaturas");
            if (fotos.length > 1) {
                fotos.forEach(function (f, k) {
                    var bt = el("button"), im = el("img");
                    bt.type = "button"; bt.setAttribute("aria-label", "Ver imagen " + (k + 1));
                    im.src = f.src; im.alt = ""; im.loading = "lazy";
                    bt.appendChild(im);
                    bt.addEventListener("click", function () { pintarVisor(k); });
                    visorMinis.appendChild(bt);
                });
            }
            visor.appendChild(barra); visor.appendChild(escena); visor.appendChild(visorMinis);
            visor.addEventListener("click", function (e) { if (e.target === escena || e.target === visor) cerrarVisor(); });
            document.body.appendChild(visor);
        };
        var abrirVisor = function () {
            if (!miniaturas.length && principal) {
                /* Producto con una sola foto (sin miniaturas): se muestra esa */
                var unica = document.createElement("button");
                unica.setAttribute("data-src", principal.src);
                unica.setAttribute("data-zoom", principal.getAttribute("data-grande") || principal.src);
                miniaturas = [unica];
            }
            if (!miniaturas.length) return;
            if (!visor) construirVisor();
            previoFoco = document.activeElement;
            visor.hidden = false;
            document.body.classList.add("visor-abierto");
            document.addEventListener("keydown", teclasVisor, true);
            pintarVisor(indice);
            $(".visor__cerrar", visor).focus();
        };
        var botonAmpliar = $("[data-ampliar]", gal);
        if (botonAmpliar) botonAmpliar.addEventListener("click", function (e) { e.stopPropagation(); abrirVisor(); });
        if (escenario) escenario.addEventListener("click", function (e) {
            if (e.target.closest("button, iframe") || escenario.classList.contains("con-video")) return;
            abrirVisor();
        });

        /* La imagen de cada presentación reemplaza la foto principal */
        galeriaApi = {
            mostrarUrl: function (url) {
                if (!url) return;
                salirVideo();
                var coincide = miniaturas.filter(function (m) { return m.getAttribute("data-zoom") === url; })[0];
                if (coincide) { mostrar(miniaturas.indexOf(coincide)); return; }
                ponerImagen(url, url, url);
                marcarMiniatura(null);
            }
        };
        var formCompra = $("#form-compra");
        if (formCompra) {
            var datosVar = {};
            try { datosVar = JSON.parse(formCompra.getAttribute("data-variantes") || "{}"); } catch (e) { datosVar = {}; }
            var alCambiarVariante = function () {
                var sel = $('input[name="variante_id"]:checked', formCompra);
                if (sel && datosVar[sel.value] && datosVar[sel.value].imagen) galeriaApi.mostrarUrl(datosVar[sel.value].imagen);
            };
            $$('input[name="variante_id"]', formCompra).forEach(function (r) { r.addEventListener("change", alCambiarVariante); });
            alCambiarVariante();
        }
    }

    /* ---------- Caja de compra fija en el celular: aparece cuando el botón principal sale de la pantalla ---------- */
    var barra = $("#barra-compra"), botonAgregar = $("#btn-agregar");
    if (barra && botonAgregar) {
        barra.hidden = false;
        barra.setAttribute("aria-hidden", "true");
        var pendiente = false;
        var actualizarBarra = function () {
            pendiente = false;
            var mostrarBarra = botonAgregar.getBoundingClientRect().bottom < 0;      // el botón principal ya salió por arriba
            barra.classList.toggle("visible", mostrarBarra);
            barra.setAttribute("aria-hidden", String(!mostrarBarra));
            document.body.classList.toggle("con-barra-compra", mostrarBarra);
        };
        var pedirActualizacion = function () { if (!pendiente) { pendiente = true; window.requestAnimationFrame(actualizarBarra); } };
        window.addEventListener("scroll", pedirActualizacion, { passive: true });
        window.addEventListener("resize", pedirActualizacion, { passive: true });
        actualizarBarra();
    }

    /* ---------- Compartir ---------- */
    var copiar = $("[data-copiar-enlace]"), nativo = $("[data-compartir-nativo]");
    var enlaceLimpio = location.href.split("#")[0];
    if (copiar && navigator.clipboard && navigator.clipboard.writeText) {
        copiar.hidden = false;
        copiar.addEventListener("click", function () {
            navigator.clipboard.writeText(enlaceLimpio)
                .then(function () { aviso("Enlace copiado.", "success"); })
                .catch(function () { aviso("No pudimos copiar el enlace.", "warning"); });
        });
    }
    if (nativo && navigator.share) {
        nativo.hidden = false;
        nativo.addEventListener("click", function () {
            navigator.share({ title: nativo.getAttribute("data-titulo") || document.title, url: enlaceLimpio }).catch(function () { /* la persona canceló */ });
        });
    }

    /* ---------- Vistos recientemente (solo en este navegador) ---------- */
    var datosVista = $("#datos-vista"), seccionVistos = $("#vistos"), listaVistos = $("#vistos-lista");
    if (datosVista && seccionVistos && listaVistos) {
        var CLAVE = "bioma_vistos";
        var actualVisto = null, historial = [];
        try { actualVisto = JSON.parse(datosVista.textContent); } catch (e) { actualVisto = null; }
        try { historial = JSON.parse(leer(CLAVE) || "[]"); } catch (e) { historial = []; }
        if (!Array.isArray(historial)) historial = [];
        var valido = function (x) { return x && typeof x.id === "number" && typeof x.nombre === "string" && urlSegura(x.url) && (!x.imagen || urlSegura(x.imagen)); };
        historial = historial.filter(valido);
        var otros = actualVisto && valido(actualVisto) ? historial.filter(function (x) { return x.id !== actualVisto.id; }) : historial;
        if (actualVisto && valido(actualVisto)) guardar(CLAVE, JSON.stringify([actualVisto].concat(otros).slice(0, 12)));
        otros.slice(0, 6).forEach(function (p) {
            var card = el("article", "producto-card producto-mini");
            var media = el("div", "producto-card__media"), enlace = el("a", "producto-card__enlace");
            enlace.href = p.url; enlace.setAttribute("aria-label", "Ver " + p.nombre);
            if (p.imagen) { var im = el("img", "producto-card__img"); im.src = p.imagen; im.alt = p.nombre; im.loading = "lazy"; im.width = 400; im.height = 400; enlace.appendChild(im); }
            else enlace.appendChild(el("span", "producto-card__vacio")).appendChild(icono("bi-flower2"));
            media.appendChild(enlace);
            var cuerpo = el("div", "producto-card__cuerpo"), h = el("h3", "producto-card__titulo"), a = el("a", null, p.nombre);
            a.href = p.url; h.appendChild(a);
            var precio = el("p", "producto-card__precio"), pa = el("span", "precio-actual", cop(p.precio));
            precio.appendChild(pa);
            if (p.antes > p.precio) precio.appendChild(el("s", "precio-antes", cop(p.antes)));
            cuerpo.appendChild(h); cuerpo.appendChild(precio);
            card.appendChild(media); card.appendChild(cuerpo);
            listaVistos.appendChild(card);
        });
        if (listaVistos.children.length) seccionVistos.hidden = false;
    }
})();
