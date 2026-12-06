/*
 * BIOMA · capa psicodélica: revelado al scroll, estela de esporas, ondas en botones y "modo viaje"
 * Autor: Julián Camilo Quintero Martínez · Junior Infrastructure Engineer · 2026-12-06
 *
 * Todo es opcional y degrada con elegancia: sin JS la página se ve completa (el revelado solo se activa
 * cuando este script añade la clase js-magia). Respeta prefers-reduced-motion y el ahorro de datos.
 * Ningún efecto parpadea ni destella: los cambios de color son lentos y suaves.
 */
(function () {
    "use strict";
    var html = document.documentElement;
    var quieto = false, ahorro = false, fino = false;
    try { quieto = window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { /* sin matchMedia */ }
    try { ahorro = !!(navigator.connection && navigator.connection.saveData); } catch (e) { /* sin Network Information */ }
    try { fino = window.matchMedia("(hover: hover) and (pointer: fine)").matches; } catch (e) { /* sin matchMedia */ }

    /* ---------- Revelado al hacer scroll ---------- */
    var items = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
    if (items.length && "IntersectionObserver" in window && !quieto) {
        html.classList.add("js-magia");
        var obs = new IntersectionObserver(function (entradas) {
            entradas.forEach(function (en) {
                if (en.isIntersecting) { en.target.classList.add("visible"); obs.unobserve(en.target); }
            });
        }, { threshold: 0.08, rootMargin: "0px 0px -6% 0px" });
        items.forEach(function (el) { obs.observe(el); });
        // Red de seguridad: nada queda oculto si el observador no responde
        window.setTimeout(function () { items.forEach(function (el) { el.classList.add("visible"); }); }, 4500);
    }

    /* ---------- Ondas al hacer clic en botones mágicos ---------- */
    if (!quieto) {
        document.addEventListener("pointerdown", function (e) {
            var b = e.target.closest && e.target.closest(".btn-magico");
            if (!b) return;
            var r = b.getBoundingClientRect(), o = document.createElement("span");
            o.className = "onda";
            o.style.left = (e.clientX - r.left) + "px";
            o.style.top = (e.clientY - r.top) + "px";
            b.appendChild(o);
            window.setTimeout(function () { o.remove(); }, 650);
        });
    }

    /* ---------- Estela de esporas del cursor ---------- */
    if (fino && !quieto && !ahorro) {
        var ultimo = 0, vivas = 0, MAX = 26;
        var VERDES = ["#4A6B41", "#889E80", "#a3e635", "#22d3ee"];
        var ESPECTRO = ["#ff4fd8", "#7a5cff", "#22d3ee", "#a3e635", "#fbbf24"];
        window.addEventListener("pointermove", function (e) {
            var ahora = performance.now();
            if (ahora - ultimo < 70 || vivas >= MAX || e.pointerType === "touch") return;
            ultimo = ahora;
            var s = document.createElement("span"), paleta = html.getAttribute("data-viaje") === "on" ? ESPECTRO : VERDES;
            s.className = "espora-cursor";
            s.style.left = e.clientX + "px";
            s.style.top = e.clientY + "px";
            s.style.setProperty("--c", paleta[Math.floor(Math.random() * paleta.length)]);
            s.style.setProperty("--dx", (Math.random() * 40 - 20).toFixed(0) + "px");
            document.body.appendChild(s);
            vivas += 1;
            window.setTimeout(function () { s.remove(); vivas -= 1; }, 1150);
        }, { passive: true });
    }

    /* ---------- Modo viaje (opcional, recordado) ---------- */
    var KEY = "bioma-viaje";
    function poner(on, guardar) {
        if (on && quieto) { on = false; }
        if (on) html.setAttribute("data-viaje", "on"); else html.removeAttribute("data-viaje");
        Array.prototype.forEach.call(document.querySelectorAll("[data-viaje-toggle]"), function (b) {
            b.setAttribute("aria-pressed", on ? "true" : "false");
            b.textContent = on ? "Modo viaje: activado" : "Modo viaje";
        });
        if (guardar) { try { localStorage.setItem(KEY, on ? "1" : "0"); } catch (e) { /* sin almacenamiento */ } }
        try { window.dispatchEvent(new CustomEvent("bioma:viaje", { detail: { activo: on } })); } catch (e) { /* navegador viejo */ }
    }
    Array.prototype.forEach.call(document.querySelectorAll("[data-viaje-toggle]"), function (b) {
        if (quieto) { b.hidden = true; return; }
        b.addEventListener("click", function () { poner(html.getAttribute("data-viaje") !== "on", true); });
    });
    var guardado = null;
    try { guardado = localStorage.getItem(KEY); } catch (e) { /* sin almacenamiento */ }
    if (guardado === "1") poner(true, false);
})();
