/* BIOMA · interruptor de tema en pixel-art.
   Autor: Julián Camilo Quintero Martínez · Junior Infrastructure Engineer · 2026-12-06
   Adaptación del interruptor de Diferent 777 al universo BIOMA: una pastilla con un jardín de hongos dibujado
   en píxeles. De día hay sol, nubes, mariposas y un hongo rojo; de noche hay luna, estrellas, luciérnagas y
   hongos que brillan en cian. La bola de cristal desliza y amplía lo que hay debajo; mientras se mueve, la escena se
   "pixela" (tramado ordenado) pasando por un atardecer. Se puede hacer clic, arrastrar la bola o usar las flechas.
   La elección se guarda en localStorage con la llave "bioma-tema" (la lee el script del <head> para evitar parpadeos).
   Toda la imagen se dibuja con código: no usa imágenes externas. Respeta prefers-reduced-motion. */
(function () {
    "use strict";

    var W = 48, H = 24, LLAVE = "bioma-tema";
    var html = document.documentElement;
    var reducir = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

    var BAYER = [
        0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22,
        3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21
    ];

    /* ---------- utilidades ---------- */
    function rgb(h) { var n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
    function mezcla(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; }
    function clamp(v, a, b) { return Math.min(b === undefined ? 1 : b, Math.max(a === undefined ? 0 : a, v)); }
    function hash(n) { var s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }
    function paleta(o) { var r = {}; for (var k in o) { if (Object.prototype.hasOwnProperty.call(o, k)) r[k] = rgb(o[k]); } return r; }
    function css(c, a) { return "rgba(" + Math.round(c[0]) + "," + Math.round(c[1]) + "," + Math.round(c[2]) + "," + (a === undefined ? 1 : a) + ")"; }

    /* ---------- lienzo de baja resolucion (48 x 24) ---------- */
    function nuevo() { return new Uint8ClampedArray(W * H * 4); }
    function px(b, x, y, c, a) {
        x = Math.round(x); y = Math.round(y);
        if (x < 0 || y < 0 || x >= W || y >= H) return;
        var i = (y * W + x) * 4;
        if (a === undefined || a >= 1) { b[i] = c[0]; b[i + 1] = c[1]; b[i + 2] = c[2]; b[i + 3] = 255; }
        else { b[i] += (c[0] - b[i]) * a; b[i + 1] += (c[1] - b[i + 1]) * a; b[i + 2] += (c[2] - b[i + 2]) * a; }
    }
    function rect(b, x, y, w, h, c) { for (var j = 0; j < h; j++) for (var i = 0; i < w; i++) px(b, x + i, y + j, c); }
    function disco(b, cx, cy, r, c) {
        for (var y = Math.floor(cy - r); y <= Math.ceil(cy + r); y++)
            for (var x = Math.floor(cx - r); x <= Math.ceil(cx + r); x++)
                if ((x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r) px(b, x, y, c);
    }
    function sprite(b, x0, y0, filas, pal) {
        for (var j = 0; j < filas.length; j++)
            for (var i = 0; i < filas[j].length; i++) {
                var ch = filas[j].charAt(i);
                if (ch !== "." && pal[ch]) px(b, x0 + i, y0 + j, pal[ch]);
            }
    }
    function colorEn(paradas, y) {
        if (y <= paradas[0][0]) return paradas[0][1];
        for (var i = 1; i < paradas.length; i++) {
            if (y <= paradas[i][0]) { var a = paradas[i - 1], c = paradas[i]; return mezcla(a[1], c[1], (y - a[0]) / (c[0] - a[0])); }
        }
        return paradas[paradas.length - 1][1];
    }
    /* cielo en bandas con tramado, como en los juegos de pixeles */
    function cielo(paradas) {
        var b = nuevo(), L = 9, fin = 18;
        for (var y = 0; y < H; y++)
            for (var x = 0; x < W; x++) {
                var f = clamp(y / fin) * (L - 1), i = Math.floor(f), fr = f - i;
                var k = fr > (BAYER[(y & 7) * 8 + (x & 7)] + 0.5) / 64 ? i + 1 : i;
                px(b, x, y, colorEn(paradas, k / (L - 1) * fin));
            }
        return b;
    }

    /* ---------- dibujos (cada letra es un color de la paleta) ---------- */
    var CAPA_G = [
        "....ooooo....",
        "..ooRhhRRoo..",
        ".oRhhwwRRRRo.",
        "oRhwwwwRRwwRo",
        "oRRwwwRRRwwdo",
        "odRRRRRRRRddo",
        ".oddddddddoo."
    ];
    var CAPA_M = [
        "..ooooo..",
        ".oRhRRRo.",
        "oRwwRRwRo",
        "odRRRRRdo",
        ".oddddoo."
    ];
    var CAPA_P = [".ooo.", "oRwRo", "odddo"];
    var CAPA_C = [
        "...ooooo...",
        ".ooChhhCoo.",
        "oChhhCCCCCo",
        "oCChCCCCCdo",
        "odCCCCCCddo",
        ".oddddddddo"
    ];
    var CAPA_CM = [".ooooo.", "oChCCCo", "odCCCdo", ".ooooo."];
    var REPISA = [".ooooo.", "oTTtTTo", ".ttttt."];
    var ROCA_I = [".gggg.", "gGGGGg", "GGhGGG", "GGGGGG"];
    var ROCA_D = ["..gggg.", ".gGhGGg", "gGGGGGG", "GGGGGGG"];
    var NUBE = [
        "....WWW.....",
        "..WWWWWWW...",
        ".WWWWWWWWWW.",
        "SSSSSSSSSSSS"
    ];

    var PAL_DIA = {
        roja: paleta({ o: "#8e1620", R: "#e23a2e", h: "#ff7a63", d: "#b0222a", w: "#fff4ea" }),
        tallo: paleta({ c: "#f5e6cf", S: "#e6d2b3", d: "#c4a984" }),
        repisa: paleta({ o: "#8a6a45", T: "#e8cca3", t: "#b8956a" }),
        roca: paleta({ g: "#a9b2bc", G: "#85909c", h: "#c7ced6" }),
        nube: paleta({ W: "#ffffff", S: "#d9e8f4" })
    };
    var PAL_NOCHE = {
        roja: paleta({ o: "#2a1422", R: "#5b2a3f", h: "#7c4159", d: "#3c1c2d", w: "#9d6d83" }),
        tallo: paleta({ c: "#52597a", S: "#444b69", d: "#363c57" }),
        cian: paleta({ o: "#0e6b66", C: "#2fd5c3", h: "#a6fbee", d: "#17a193" }),
        tallo_c: paleta({ c: "#c3f7f0", S: "#7fded3", d: "#4fb5ab" }),
        roca: paleta({ g: "#2c3a4c", G: "#222d3c", h: "#3a4a5e" })
    };

    var DIA = { hoja: rgb("#58b84a"), hoja2: rgb("#6fcd5a"), hoja3: rgb("#3f9a3d"), tierra: rgb("#7b4d2c"), tierra2: rgb("#5f3a20"), colina: rgb("#92d2b4") };
    var NOCHE = { hoja: rgb("#1a4a2f"), hoja2: rgb("#2a6b40"), hoja3: rgb("#0f2d1f"), tierra: rgb("#1d1612"), tierra2: rgb("#140f0c"), colina: rgb("#112a3b") };

    function colinas(b, c) {
        for (var x = 0; x < W; x++) {
            var h = 14 + Math.round(1.6 * Math.sin(x * 0.33) + 1.3 * Math.sin(x * 0.12 + 1.2));
            for (var y = h; y < 18; y++) px(b, x, y, c.colina);
        }
    }
    function suelo(b, c) {
        for (var x = 0; x < W; x++) {
            var top = hash(x * 3.1) > 0.6 ? 17 : 18;
            for (var y = top; y < 22; y++) px(b, x, y, y === top ? c.hoja2 : (hash(x * 7.7 + y * 3.3) > 0.8 ? c.hoja3 : c.hoja));
            for (var y2 = 22; y2 < H; y2++) px(b, x, y2, hash(x * 5.3 + y2 * 2.1) > 0.7 ? c.tierra2 : c.tierra);
        }
    }
    function hierba(b, c, x, y) { px(b, x, y, c.hoja2); px(b, x, y - 1, c.hoja2); px(b, x + 1, y, c.hoja); }

    /* mundo sin cielo: se guarda con transparencia donde queda cielo */
    function mundoDia() {
        var b = nuevo();
        colinas(b, DIA); suelo(b, DIA);
        sprite(b, 2, 18, ROCA_I, PAL_DIA.roca); sprite(b, 41, 18, ROCA_D, PAL_DIA.roca);
        sprite(b, 30, 14, REPISA, PAL_DIA.repisa); sprite(b, 38, 16, REPISA, PAL_DIA.repisa);
        sprite(b, 2, 15, CAPA_P, PAL_DIA.roja); rect(b, 4, 18, 1, 2, PAL_DIA.tallo.c);
        sprite(b, 6, 6, CAPA_G, PAL_DIA.roja);
        sprite(b, 11, 13, ["cSd", "cSd", "cSd", "cSd", "cSd", "cSd", "cSd"], PAL_DIA.tallo);
        sprite(b, 10, 20, ["cSSdd"], PAL_DIA.tallo);
        [[8, 18], [15, 19], [26, 19], [34, 18], [37, 20], [46, 17]].forEach(function (p) { hierba(b, DIA, p[0], p[1]); });
        px(b, 29, 19, rgb("#ff7eb6")); px(b, 33, 20, rgb("#ffd84a")); px(b, 20, 20, rgb("#ffffff")); px(b, 44, 21, rgb("#ff7eb6")); px(b, 17, 21, rgb("#ffd84a"));
        return b;
    }
    function mundoNoche() {
        var b = nuevo();
        colinas(b, NOCHE); suelo(b, NOCHE);
        sprite(b, 0, 13, ["..bbb....", ".bbBbbb..", "bbBBbbbb.", "bBBbbBbbb", "bbbbbbbbb"], paleta({ b: "#12301f", B: "#1b4a2e" }));
        sprite(b, 2, 18, ROCA_I, PAL_NOCHE.roca);
        sprite(b, 41, 18, ROCA_D, PAL_NOCHE.roca);
        sprite(b, 6, 8, CAPA_M, PAL_NOCHE.roja);
        sprite(b, 10, 13, ["c", "S", "S", "d", "d", "d"], paleta({ c: "#52597a", S: "#444b69", d: "#363c57" }));
        sprite(b, 13, 15, CAPA_P, PAL_NOCHE.roja); rect(b, 15, 18, 1, 2, PAL_NOCHE.tallo.S);
        /* hongos que brillan */
        sprite(b, 41, 13, CAPA_CM, PAL_NOCHE.cian); sprite(b, 43, 17, ["cd", "cd", "cd"], PAL_NOCHE.tallo_c);
        sprite(b, 27, 15, CAPA_CM, PAL_NOCHE.cian); sprite(b, 29, 19, ["cd", "cd"], PAL_NOCHE.tallo_c);
        sprite(b, 30, 9, CAPA_C, PAL_NOCHE.cian);
        sprite(b, 34, 15, ["cSd", "cSd", "cSd", "cSd", "cSd"], PAL_NOCHE.tallo_c);
        sprite(b, 33, 20, ["cSSSd"], PAL_NOCHE.tallo_c);
        [[8, 18], [18, 19], [25, 19], [39, 20], [46, 17]].forEach(function (p) { hierba(b, NOCHE, p[0], p[1]); });
        return b;
    }

    /* escena = cielo + mundo; "mascara" marca donde se ve el cielo (alli van estrellas y nubes) */
    function armar(sk, mundo, tinte) {
        var base = nuevo(), masc = new Uint8Array(W * H);
        for (var i = 0; i < W * H; i++) {
            var o = i * 4, es = mundo[o + 3] > 0;
            var c = es ? [mundo[o], mundo[o + 1], mundo[o + 2]] : [sk[o], sk[o + 1], sk[o + 2]];
            if (es && tinte) c = tinte(c);
            base[o] = c[0]; base[o + 1] = c[1]; base[o + 2] = c[2]; base[o + 3] = 255;
            masc[i] = es ? 0 : 1;
        }
        return { base: base, masc: masc, f: nuevo() };
    }

    var ESTRELLAS = [];
    (function () {
        for (var i = 0; i < 46; i++) ESTRELLAS.push({ x: 1 + Math.floor(hash(i * 1.7) * (W - 2)), y: 1 + Math.floor(hash(i * 2.9 + 4) * 12), v: 0.8 + hash(i * 5.1) * 2.4, f: hash(i * 8.3) * 6.28, cruz: i % 5 === 0 });
    })();
    var LUCIERNAGAS = [[4, 16, 0], [18, 13, 1.7], [27, 12, 3.1], [44, 12, 4.4], [13, 11, 2.3], [20, 17, 5.2], [39, 17, 0.9]];

    function dinNoche(f, masc, t) {
        var azul = rgb("#8d9fdc"), blanco = rgb("#ffffff");
        var i, e, a;
        for (i = 0; i < ESTRELLAS.length; i++) {
            e = ESTRELLAS[i];
            if (!masc[e.y * W + e.x]) continue;
            a = 0.5 + 0.5 * Math.sin(t * e.v + e.f);
            px(f, e.x, e.y, mezcla(azul, blanco, a));
            if (e.cruz && a > 0.55) {
                var c = mezcla(azul, blanco, a * 0.8);
                if (masc[e.y * W + e.x - 1]) px(f, e.x - 1, e.y, c);
                if (masc[e.y * W + e.x + 1]) px(f, e.x + 1, e.y, c);
                if (e.y > 0 && masc[(e.y - 1) * W + e.x]) px(f, e.x, e.y - 1, c);
                if (masc[(e.y + 1) * W + e.x]) px(f, e.x, e.y + 1, c);
            }
        }
        /* luna creciente */
        for (var y = 2; y <= 10; y++) for (var x = 31; x <= 40; x++) {
            var d1 = (x - 35) * (x - 35) + (y - 6) * (y - 6), d2 = (x - 36.4) * (x - 36.4) + (y - 5.2) * (y - 5.2);
            if (d1 <= 10.4 && d2 > 7.9) px(f, x, y, rgb("#fff6d2"));
            else if (d1 <= 22 && d1 > 10.4 && masc[y * W + x] && ((x + y) & 1) === 0) px(f, x, y, rgb("#3a4a82"), 0.55);
        }
        /* brillo de los hongos */
        var pul = 0.75 + 0.25 * Math.sin(t * 1.6);
        [[35, 12, 8], [43, 15, 5], [29, 16, 4]].forEach(function (g) {
            for (var yy = g[1] - g[2]; yy <= g[1] + g[2]; yy++) for (var xx = g[0] - g[2]; xx <= g[0] + g[2]; xx++) {
                var d = Math.sqrt((xx - g[0]) * (xx - g[0]) + (yy - g[1]) * (yy - g[1]));
                if (d < g[2] && d > 2 && ((xx + yy) & 1) === 0) px(f, xx, yy, rgb("#35e8d4"), 0.2 * pul * (1 - d / g[2]));
            }
        });
        /* luciernagas */
        for (i = 0; i < LUCIERNAGAS.length; i++) {
            var l = LUCIERNAGAS[i], lx = l[0] + 2.2 * Math.sin(t * 0.7 + l[2]), ly = l[1] + 1.6 * Math.sin(t * 1.1 + l[2] * 1.3);
            var br = 0.5 + 0.5 * Math.sin(t * 2.2 + l[2] * 2);
            px(f, lx, ly, rgb("#e6ff7a"), 0.35 + 0.65 * br);
        }
    }
    function dinDia(f, masc, t) {
        /* sol con halo que respira */
        var sol = rgb("#fff3b0"), halo = rgb("#ffe27a"), r = 3 + 0.4 * Math.sin(t * 1.2);
        for (var y = 0; y < 12; y++) for (var x = 0; x < 16; x++) {
            var d = Math.sqrt((x - 5) * (x - 5) + (y - 4) * (y - 4));
            if (!masc[y * W + x]) continue;
            if (d <= r) px(f, x, y, sol);
            else if (d < 8.5 && ((x + y) & 1) === 0) px(f, x, y, halo, 0.32 * (1 - d / 8.5));
        }
        /* nubes que derivan */
        [[33, 3, 0.35, 0], [18, 1, 0.22, 2.4]].forEach(function (n) {
            var ox = Math.round(3 * Math.sin(t * n[2] + n[3]));
            for (var j = 0; j < NUBE.length; j++) for (var i = 0; i < NUBE[j].length; i++) {
                var ch = NUBE[j].charAt(i), xx = n[0] + i + ox, yy = n[1] + j;
                if (ch === "." || xx < 0 || xx >= W || !masc[yy * W + xx]) continue;
                px(f, xx, yy, PAL_DIA.nube[ch]);
            }
        });
        /* mariposas */
        mariposa(f, 31 + 5 * Math.sin(t * 0.8), 9 + 2 * Math.sin(t * 1.5), t, "#3b7bff", "#a9c4ff");
        mariposa(f, 22 + 4 * Math.sin(t * 0.6 + 2), 15 + 1.6 * Math.sin(t * 1.3 + 1), t + 1, "#ff9a2e", "#ffd08a");
    }
    function mariposa(f, x, y, t, c1, c2) {
        var a = Math.sin(t * 9) > 0;
        px(f, x, y, rgb("#2a2036"));
        if (a) { px(f, x - 1, y - 1, rgb(c1)); px(f, x + 1, y - 1, rgb(c1)); px(f, x - 1, y, rgb(c2)); px(f, x + 1, y, rgb(c2)); }
        else { px(f, x - 1, y, rgb(c1)); px(f, x + 1, y, rgb(c1)); }
    }

    var ESC = null;
    function escenas() {
        if (ESC) return ESC;
        var sN = cielo([[0, rgb("#060a1d")], [8, rgb("#0f1a3e")], [18, rgb("#243872")]]);
        var sD = cielo([[0, rgb("#4aa8ee")], [10, rgb("#88caf5")], [18, rgb("#d3ecfa")]]);
        var sA = cielo([[0, rgb("#2c2368")], [6, rgb("#7b3c90")], [11, rgb("#e2556f")], [15, rgb("#ff8f5c")], [18, rgb("#ffc46b")]]);
        var mD = mundoDia();
        ESC = {
            noche: armar(sN, mundoNoche(), null),
            tarde: armar(sA, mD, function (c) { return mezcla([c[0] * 0.82, c[1] * 0.74, c[2] * 0.82], [255, 120, 90], 0.22); }),
            dia: armar(sD, mD, null)
        };
        ESC.noche.din = dinNoche; ESC.dia.din = dinDia;
        ESC.tarde.din = function (f, masc, t) {
            /* sol bajo en el horizonte */
            for (var y = 10; y < 18; y++) for (var x = 3; x < 15; x++) {
                var d = Math.sqrt((x - 9) * (x - 9) + (y - 16) * (y - 16));
                if (!masc[y * W + x]) continue;
                if (d <= 3.6) px(f, x, y, rgb("#ffe39a")); else if (d < 7 && ((x + y) & 1) === 0) px(f, x, y, rgb("#ffd27a"), 0.3 * (1 - d / 7));
            }
        };
        return ESC;
    }
    function marco(e, t) { e.f.set(e.base); e.din(e.f, e.masc, t); return e.f; }

    /* mezcla las escenas con tramado ordenado: p = 0 noche, 0.5 atardecer, 1 dia */
    function componer(salida, p, t) {
        var E = escenas(), A, B, k;
        if (p <= 0.5) { A = E.noche; B = E.tarde; k = p * 2; } else { A = E.tarde; B = E.dia; k = (p - 0.5) * 2; }
        var fa = marco(A, t), fb = k > 0.001 ? marco(B, t) : fa;
        var ke = k * k * (3 - 2 * k);
        for (var i = 0; i < W * H; i++) {
            var x = i % W, y = (i / W) | 0, o = i * 4;
            var s = ke > (BAYER[(y & 7) * 8 + (x & 7)] + 0.5) / 64 ? fb : fa;
            salida[o] = s[o]; salida[o + 1] = s[o + 1]; salida[o + 2] = s[o + 2]; salida[o + 3] = 255;
        }
    }

    /* ---------- el interruptor ---------- */
    function iniciar(btn) {
        var cv = btn.querySelector("canvas");
        if (!cv) { cv = document.createElement("canvas"); btn.appendChild(cv); }
        cv.setAttribute("aria-hidden", "true");
        var ctx = cv.getContext ? cv.getContext("2d") : null;
        var lo = document.createElement("canvas"); lo.width = W; lo.height = H;
        var lctx = lo.getContext ? lo.getContext("2d") : null;
        if (!ctx || !lctx || typeof lctx.createImageData !== "function") return false;
        try { escenas(); } catch (err) { return false; }
        var img = lctx.createImageData(W, H);

        var oscuro = html.getAttribute("data-bs-theme") === "dark";
        var Wc = 0, Hc = 0, dpr = 1, R = 0, cy = 0, xL = 0, xR = 0;
        var xh = 0, vh = 0, xObj = 0, hov = 0, pres = 0;
        var raf = null, tmo = null, ultimo = 0, encima = false, arrastra = false, presion = null, visible = true;

        function medir() {
            var w = btn.clientWidth, h = btn.clientHeight;
            if (!w || !h) return false;
            Wc = w; Hc = h; dpr = Math.min(window.devicePixelRatio || 1, 3);
            cv.width = Math.round(Wc * dpr); cv.height = Math.round(Hc * dpr);
            R = Hc * 0.455; cy = Hc / 2; xL = Hc / 2; xR = Wc - Hc / 2;
            xObj = oscuro ? xR : xL; xh = xObj; vh = 0;
            return true;
        }
        function pastilla(c, x, y, w, h) {
            var r = h / 2;
            c.beginPath(); c.moveTo(x + r, y); c.lineTo(x + w - r, y); c.arc(x + w - r, y + r, r, -Math.PI / 2, Math.PI / 2);
            c.lineTo(x + r, y + h); c.arc(x + r, y + r, r, Math.PI / 2, Math.PI * 1.5); c.closePath();
        }

        function dibujar() {
            var t = performance.now() / 1000;
            var m = clamp((xh - xL) / (xR - xL));      /* 0 = izquierda (dia), 1 = derecha (noche) */
            var p = 1 - m;
            componer(img.data, p, t);
            lctx.putImageData(img, 0, 0);

            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            ctx.clearRect(0, 0, Wc, Hc);
            ctx.imageSmoothingEnabled = false;
            if ("imageSmoothingQuality" in ctx) ctx.imageSmoothingQuality = "low";

            /* pastilla con la escena */
            ctx.save();
            pastilla(ctx, 0, 0, Wc, Hc); ctx.clip();
            ctx.drawImage(lo, 0, 0, W, H, 0, 0, Wc, Hc);
            var g = ctx.createLinearGradient(0, 0, 0, Hc);
            g.addColorStop(0, "rgba(255,255,255," + (0.16 + 0.06 * p).toFixed(3) + ")");
            g.addColorStop(0.38, "rgba(255,255,255,0)");
            g.addColorStop(0.72, "rgba(0,0,0,0)");
            g.addColorStop(1, "rgba(0,0,0,0.3)");
            ctx.fillStyle = g; ctx.fillRect(0, 0, Wc, Hc);
            ctx.restore();

            /* marco (oscuro de noche, claro de dia) */
            ctx.save();
            pastilla(ctx, 1, 1, Wc - 2, Hc - 2);
            ctx.lineWidth = 2.2; ctx.strokeStyle = css(mezcla(rgb("#0c1226"), rgb("#dcecf6"), p), 0.96); ctx.stroke();
            pastilla(ctx, 2.6, 2.6, Wc - 5.2, Hc - 5.2);
            ctx.lineWidth = 0.8; ctx.strokeStyle = "rgba(255,255,255," + (0.12 + 0.3 * p).toFixed(3) + ")"; ctx.stroke();
            ctx.restore();

            /* bola de cristal */
            var Rk = R * (1 + 0.035 * hov - 0.03 * pres);
            var sh = ctx.createRadialGradient(xh + 1.5, cy + 3, Rk * 0.6, xh + 1.5, cy + 3, Rk * 1.28);
            sh.addColorStop(0, "rgba(0,0,0,0.34)"); sh.addColorStop(1, "rgba(0,0,0,0)");
            ctx.save(); pastilla(ctx, 2, 2, Wc - 4, Hc - 4); ctx.clip();
            ctx.fillStyle = sh; ctx.beginPath(); ctx.arc(xh + 1.5, cy + 3, Rk * 1.28, 0, 6.2832); ctx.fill();
            ctx.restore();

            ctx.save();
            ctx.beginPath(); ctx.arc(xh, cy, Rk, 0, 6.2832); ctx.clip();
            var celdaX = Wc / W, celdaY = Hc / H, mag = 1.3;
            var sw = (2 * Rk) / (celdaX * mag), shh = (2 * Rk) / (celdaY * mag);
            ctx.drawImage(lo, xh / celdaX - sw / 2, cy / celdaY - shh / 2, sw, shh, xh - Rk, cy - Rk, 2 * Rk, 2 * Rk);
            var v = ctx.createRadialGradient(xh - Rk * 0.2, cy - Rk * 0.25, Rk * 0.15, xh, cy, Rk);
            v.addColorStop(0, "rgba(255,255,255," + (0.1 + 0.08 * p).toFixed(3) + ")");
            v.addColorStop(0.6, "rgba(255,255,255,0)");
            v.addColorStop(1, "rgba(" + (p > 0.5 ? "255,255,255,0.26" : "6,10,28,0.5") + ")");
            ctx.fillStyle = v; ctx.fillRect(xh - Rk, cy - Rk, 2 * Rk, 2 * Rk);
            /* reflejo largo arriba a la izquierda */
            ctx.save();
            ctx.translate(xh - Rk * 0.33, cy - Rk * 0.46); ctx.rotate(-0.62);
            var rf = ctx.createRadialGradient(0, 0, 0, 0, 0, Rk * 0.5);
            rf.addColorStop(0, "rgba(255,255,255," + (0.95 - 0.35 * p).toFixed(3) + ")"); rf.addColorStop(0.55, "rgba(255,255,255,0.3)"); rf.addColorStop(1, "rgba(255,255,255,0)");
            ctx.scale(1, 0.36); ctx.fillStyle = rf; ctx.beginPath(); ctx.arc(0, 0, Rk * 0.5, 0, 6.2832); ctx.fill();
            ctx.restore();
            ctx.fillStyle = "rgba(255,255,255,0.4)"; ctx.beginPath(); ctx.arc(xh + Rk * 0.46, cy + Rk * 0.5, Rk * 0.09, 0, 6.2832); ctx.fill();
            ctx.restore();
            /* arco de luz abajo a la derecha y aro del cristal */
            ctx.save();
            ctx.lineCap = "round"; ctx.lineWidth = 1.4; ctx.strokeStyle = "rgba(255,255,255,0.34)";
            ctx.beginPath(); ctx.arc(xh, cy, Rk * 0.82, 0.25, 1.35); ctx.stroke();
            ctx.lineWidth = 1.6; ctx.strokeStyle = "rgba(255,255,255," + (0.62 - 0.1 * p).toFixed(3) + ")";
            ctx.beginPath(); ctx.arc(xh, cy, Rk - 0.8, 0, 6.2832); ctx.stroke();
            ctx.lineWidth = 0.8; ctx.strokeStyle = "rgba(10,14,34,0.4)";
            ctx.beginPath(); ctx.arc(xh, cy, Rk + 0.4, 0, 6.2832); ctx.stroke();
            ctx.restore();
        }

        function paso(dt) {
            var k = arrastra ? 420 : 150, c = 2 * Math.sqrt(k) * (arrastra ? 0.95 : 0.58), h = dt / 2;
            for (var s = 0; s < 2; s++) { vh += ((xObj - xh) * k - vh * c) * h; xh += vh * h; }
            xh = clamp(xh, xL - R * 0.25, xR + R * 0.25);
            hov += ((encima ? 1 : 0) - hov) * (1 - Math.exp(-dt * 12));
            pres += ((presion ? 1 : 0) - pres) * (1 - Math.exp(-dt * 20));
        }
        function enMovimiento() { return Math.abs(vh) > 0.5 || Math.abs(xObj - xh) > 0.2 || Math.abs(hov - (encima ? 1 : 0)) > 0.01 || Math.abs(pres - (presion ? 1 : 0)) > 0.01; }
        function ciclo(ts) {
            raf = null; tmo = null;
            if (!Wc) { if (!medir()) return; }
            var dt = Math.min(0.05, (ts - ultimo) / 1000 || 0.016); ultimo = ts;
            paso(dt);
            dibujar();
            programar();
        }
        function programar() {
            if (raf || tmo) return;
            if (enMovimiento()) { raf = window.requestAnimationFrame(ciclo); return; }
            xh = xObj; vh = 0;
            if (reducir || !visible || document.hidden) { dibujar(); return; }
            tmo = window.setTimeout(function () { tmo = null; ultimo = performance.now(); ciclo(ultimo); }, 110);
        }
        function despertar() {
            if (tmo) { window.clearTimeout(tmo); tmo = null; }
            if (!raf) { ultimo = performance.now(); raf = window.requestAnimationFrame(ciclo); }
        }
        function posicionar(inmediato) {
            xObj = oscuro ? xR : xL;
            if (inmediato || reducir) { xh = xObj; vh = 0; dibujar(); programar(); } else despertar();
        }

        function marcar() {
            btn.setAttribute("aria-checked", oscuro ? "true" : "false");
            btn.setAttribute("aria-label", oscuro ? "Modo oscuro activado. Cambiar a modo claro" : "Modo claro activado. Cambiar a modo oscuro");
            btn.setAttribute("title", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
        }
        function aplicarSinAnimar(m) { window.biomaTema.aplicar(m); }
        function poner(esOscuro, desdeUsuario) {
            oscuro = esOscuro; marcar(); posicionar(false);
            if (!desdeUsuario) return;
            var m = oscuro ? "dark" : "light";
            window.biomaTema.poner(m);
        }

        btn.setAttribute("role", "switch");
        marcar();
        btn.addEventListener("pointerdown", function (e) {
            if (e.button !== 0) return;
            presion = { x: e.clientX, mov: false }; despertar();
            try { btn.setPointerCapture(e.pointerId); } catch (err) { /* sin captura: sigue el clic */ }
        });
        btn.addEventListener("pointermove", function (e) {
            if (!presion) return;
            if (!presion.mov && Math.abs(e.clientX - presion.x) > 5) { presion.mov = true; arrastra = true; }
            if (arrastra) { var r = cv.getBoundingClientRect(); xObj = clamp(e.clientX - r.left, xL, xR); despertar(); }
        });
        function soltar() {
            if (!presion) return;
            var movio = presion.mov; presion = null;
            if (!arrastra) { despertar(); return; }
            arrastra = false;
            btn._sinClic = movio;
            window.setTimeout(function () { btn._sinClic = false; }, 0);
            poner(xObj > (xL + xR) / 2, true);
        }
        btn.addEventListener("pointerup", soltar);
        btn.addEventListener("pointercancel", soltar);
        btn.addEventListener("click", function () {
            if (btn._sinClic) { btn._sinClic = false; return; }
            poner(!oscuro, true);
        });
        btn.addEventListener("pointerenter", function () { encima = true; despertar(); });
        btn.addEventListener("pointerleave", function () { encima = false; despertar(); });
        btn.addEventListener("keydown", function (e) {
            if (e.key === "ArrowLeft") { e.preventDefault(); if (oscuro) poner(false, true); }
            else if (e.key === "ArrowRight") { e.preventDefault(); if (!oscuro) poner(true, true); }
        });

        /* el modo cambio por otro lado (otra pestaña, window.biomaTema) */
        window.addEventListener("bioma:tema", function (e) {
            var m = e && e.detail && e.detail.modo ? e.detail.modo : (html.getAttribute("data-bs-theme") === "dark" ? "dark" : "light");
            var os = m === "dark";
            if (os !== oscuro) { oscuro = os; marcar(); posicionar(false); }
        });
        window.addEventListener("storage", function (e) {
            if (e.key !== LLAVE || !e.newValue) return;
            var m = e.newValue === "dark" ? "dark" : "light";
            if (m !== (html.getAttribute("data-bs-theme") === "dark" ? "dark" : "light")) aplicarSinAnimar(m);
        });
        document.addEventListener("visibilitychange", function () { if (!document.hidden) despertar(); });
        if (typeof IntersectionObserver === "function") {
            new IntersectionObserver(function (en) { visible = en[0].isIntersecting; if (visible) despertar(); }, { threshold: 0 }).observe(btn);
        }

        if (medir()) { btn.classList.add("is-lista"); dibujar(); programar(); }
        if (typeof ResizeObserver === "function") {
            var espera = null;
            new ResizeObserver(function () {
                window.clearTimeout(espera);
                espera = window.setTimeout(function () { if (medir()) { btn.classList.add("is-lista"); dibujar(); programar(); } }, 80);
            }).observe(btn);
        }
        window.setTimeout(function () { if (!Wc && medir()) { btn.classList.add("is-lista"); dibujar(); programar(); } }, 400);
        return true;
    }

    /* API global del tema (la usan el interruptor, las partículas y el pie nocturno) */
    window.biomaTema = {
        actual: function () { return html.getAttribute("data-bs-theme") === "dark" ? "dark" : "light"; },
        aplicar: function (m) {
            m = m === "dark" ? "dark" : "light";
            html.setAttribute("data-bs-theme", m);
            var meta = document.querySelector('meta[name="theme-color"]');
            if (meta) meta.setAttribute("content", m === "dark" ? "#0b140a" : "#20371A");
            try { window.dispatchEvent(new CustomEvent("bioma:tema", { detail: { modo: m } })); } catch (e) { /* navegador viejo */ }
        },
        poner: function (m) {
            m = m === "dark" ? "dark" : "light";
            try { window.localStorage.setItem(LLAVE, m); } catch (e) { /* sin almacenamiento */ }
            this.aplicar(m);
        }
    };

    function arrancar() {
        var botones = document.querySelectorAll("[data-tema-toggle]");
        for (var i = 0; i < botones.length; i++) {
            var b = botones[i], ok = false;
            try { ok = iniciar(b); } catch (err) { ok = false; }
            if (!ok) {
                /* Respaldo sin canvas: el botón sigue funcionando como interruptor simple */
                b.textContent = "Tema";
                b.addEventListener("click", function () { window.biomaTema.poner(window.biomaTema.actual() === "dark" ? "light" : "dark"); });
            }
        }
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", arrancar); else arrancar();
})();
