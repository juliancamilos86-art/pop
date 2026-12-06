/*
 * BIOMA · pie de página nocturno
 * Autor: Julián Camilo Quintero Martínez · Junior Infrastructure Engineer · 2026-12-06
 *
 * Adaptación al universo BIOMA de la escena nocturna de Diferent 777: en modo oscuro el pie se convierte en un
 * claro de bosque dibujado en un canvas, con estrellas que titilan, la luna con su fase real de hoy, luciérnagas,
 * neblina y hongos que respiran en cian. Solo dibuja en modo oscuro, se pausa cuando el pie no está a la vista o
 * la pestaña está oculta, y con prefers-reduced-motion pinta un único cuadro estático.
 */
(function () {
    "use strict";
    var cv = document.getElementById("pie-noche");
    if (!cv || !cv.getContext) return;
    var ctx = cv.getContext("2d"), html = document.documentElement, TAU = Math.PI * 2;
    var quieto = false;
    try { quieto = window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { /* sin matchMedia */ }

    var W = 0, H = 0, dpr = 1, raf = null, visible = false, estrellas = [], luciernagas = [], hongos = [];

    function aleatorio(semilla) { var s = Math.sin(semilla * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    /* Fase lunar real de hoy */
    function faseLunar() {
        var dias = (Date.now() - Date.UTC(2000, 0, 6, 18, 14)) / 86400000;
        var f = (dias / 29.530588853) % 1;
        return f < 0 ? f + 1 : f;
    }
    var fase = faseLunar();

    function medir() {
        var r = cv.parentElement.getBoundingClientRect();
        W = Math.max(1, Math.round(r.width)); H = Math.max(1, Math.round(r.height));
        dpr = Math.min(window.devicePixelRatio || 1, 2);
        cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        var n = Math.round(W * H / 5200), i;
        estrellas = []; luciernagas = []; hongos = [];
        for (i = 0; i < n; i++) estrellas.push({ x: aleatorio(i * 1.3) * W, y: aleatorio(i * 2.7 + 5) * H * 0.7, r: 0.4 + aleatorio(i * 4.1) * 1.1, v: 0.6 + aleatorio(i * 5.9) * 2, f: aleatorio(i * 8.3) * TAU });
        for (i = 0; i < Math.min(14, Math.round(W / 90)); i++) luciernagas.push({ x: aleatorio(i * 3.3 + 9) * W, y: H * (0.35 + aleatorio(i * 6.1) * 0.55), a: aleatorio(i * 7.7) * TAU, v: 0.25 + aleatorio(i * 2.2) * 0.5 });
        var cant = Math.max(4, Math.round(W / 150));
        for (i = 0; i < cant; i++) hongos.push({ x: (i + 0.3 + aleatorio(i * 9.1) * 0.4) * (W / cant), s: 14 + aleatorio(i * 1.9) * 26, f: aleatorio(i * 3.7) * TAU });
    }

    function luna(x, y, r) {
        var luz = (1 - Math.cos(TAU * fase)) / 2, k = Math.cos(TAU * fase);
        ctx.save(); ctx.translate(x, y);
        ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.fillStyle = "rgba(34,48,70,.55)"; ctx.fill();
        if (luz > 0.02) {
            ctx.beginPath();
            if (fase < 0.5) { ctx.arc(0, 0, r, -Math.PI / 2, Math.PI / 2, false); ctx.ellipse(0, 0, Math.abs(k) * r, r, 0, Math.PI / 2, -Math.PI / 2, k > 0); }
            else { ctx.arc(0, 0, r, Math.PI / 2, -Math.PI / 2, false); ctx.ellipse(0, 0, Math.abs(k) * r, r, 0, -Math.PI / 2, Math.PI / 2, k > 0); }
            ctx.closePath(); ctx.fillStyle = "#f6f3df"; ctx.shadowColor = "rgba(225,240,230,.7)"; ctx.shadowBlur = r; ctx.fill();
        }
        ctx.restore();
    }

    function hongo(h, t) {
        var pul = 0.7 + 0.3 * Math.sin(t * 1.4 + h.f), s = h.s, x = h.x, base = H;
        var g = ctx.createRadialGradient(x, base - s, 0, x, base - s, s * 2.2);
        g.addColorStop(0, "rgba(53,232,212," + (0.28 * pul).toFixed(3) + ")"); g.addColorStop(1, "rgba(53,232,212,0)");
        ctx.fillStyle = g; ctx.fillRect(x - s * 2.2, base - s * 3.2, s * 4.4, s * 4.4);
        ctx.fillStyle = "#1b3a35"; ctx.fillRect(x - s * 0.13, base - s * 0.9, s * 0.26, s * 0.9);
        ctx.beginPath(); ctx.ellipse(x, base - s * 0.9, s * 0.7, s * 0.42, 0, Math.PI, TAU); ctx.fillStyle = "rgba(47,213,195," + (0.55 + 0.35 * pul).toFixed(3) + ")"; ctx.fill();
        ctx.fillStyle = "rgba(166,251,238," + (0.5 * pul).toFixed(3) + ")";
        ctx.beginPath(); ctx.arc(x - s * 0.25, base - s * 1.1, s * 0.07, 0, TAU); ctx.arc(x + s * 0.2, base - s * 1.18, s * 0.05, 0, TAU); ctx.fill();
    }

    function dibujar(t) {
        ctx.clearRect(0, 0, W, H);
        var cielo = ctx.createLinearGradient(0, 0, 0, H);
        cielo.addColorStop(0, "rgba(8,17,10,0)"); cielo.addColorStop(0.5, "rgba(10,24,22,.55)"); cielo.addColorStop(1, "rgba(7,16,12,.9)");
        ctx.fillStyle = cielo; ctx.fillRect(0, 0, W, H);

        var i, e;
        for (i = 0; i < estrellas.length; i++) {
            e = estrellas[i];
            ctx.globalAlpha = 0.25 + 0.75 * (0.5 + 0.5 * Math.sin(t * e.v + e.f));
            ctx.fillStyle = "#dfe9ff"; ctx.beginPath(); ctx.arc(e.x, e.y, e.r, 0, TAU); ctx.fill();
        }
        ctx.globalAlpha = 1;
        luna(W - Math.min(110, W * 0.14), Math.min(70, H * 0.3), Math.min(26, W * 0.04) + 8);

        // Neblina baja
        for (i = 0; i < 3; i++) {
            var nx = ((t * (6 + i * 4) + i * W / 3) % (W * 1.4)) - W * 0.2;
            var neb = ctx.createRadialGradient(nx, H - 20, 0, nx, H - 20, W * 0.28);
            neb.addColorStop(0, "rgba(160,200,180,.07)"); neb.addColorStop(1, "rgba(160,200,180,0)");
            ctx.fillStyle = neb; ctx.fillRect(0, H * 0.5, W, H * 0.5);
        }
        for (i = 0; i < hongos.length; i++) hongo(hongos[i], t);
        for (i = 0; i < luciernagas.length; i++) {
            var l = luciernagas[i];
            var lx = l.x + 24 * Math.sin(t * l.v + l.a), ly = l.y + 14 * Math.sin(t * l.v * 1.4 + l.a * 2);
            var br = 0.5 + 0.5 * Math.sin(t * 2 + l.a * 3);
            var g = ctx.createRadialGradient(lx, ly, 0, lx, ly, 9);
            g.addColorStop(0, "rgba(230,255,122," + (0.85 * br).toFixed(3) + ")"); g.addColorStop(1, "rgba(230,255,122,0)");
            ctx.fillStyle = g; ctx.fillRect(lx - 9, ly - 9, 18, 18);
        }
    }

    function esNoche() { return html.getAttribute("data-bs-theme") === "dark"; }
    function ciclo(ms) { raf = null; if (!esNoche() || !visible || document.hidden) return; dibujar(ms / 1000); raf = window.requestAnimationFrame(ciclo); }
    function actualizar() {
        if (raf) { window.cancelAnimationFrame(raf); raf = null; }
        if (!esNoche()) return;
        if (!W) medir();
        if (quieto) { dibujar(3); return; }
        if (visible && !document.hidden) raf = window.requestAnimationFrame(ciclo);
    }

    if ("IntersectionObserver" in window) {
        new IntersectionObserver(function (en) { visible = en[0].isIntersecting; actualizar(); }, { threshold: 0 }).observe(cv.parentElement);
    } else { visible = true; }
    window.addEventListener("bioma:tema", actualizar);
    document.addEventListener("visibilitychange", actualizar);
    var espera = null;
    window.addEventListener("resize", function () { window.clearTimeout(espera); espera = window.setTimeout(function () { medir(); actualizar(); }, 150); });
    actualizar();
})();
