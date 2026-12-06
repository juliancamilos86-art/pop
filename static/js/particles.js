/*
 * BIOMA · fondo de partículas (red de micelio)
 * Autor: Julián Camilo Quintero Martínez · Junior Infrastructure Engineer · 2026-12-06
 *
 * Conserva el comportamiento y la paleta originales (verdes #20371A, #4A6B41, #889E80; una partícula cada
 * ~12.000 px²; enlaces a menos de 120 px). Añadidos: nitidez en pantallas retina, pausa cuando la pestaña no
 * está visible, paleta clara en modo oscuro, un hilo de micelio que busca el cursor, "modo viaje" con el espectro
 * completo y, con prefers-reduced-motion, un cuadro estático en lugar de animación.
 */
document.addEventListener("DOMContentLoaded", function () {
    "use strict";
    var canvas = document.getElementById("bg-particles");
    if (!canvas || !canvas.getContext) return;
    var ctx = canvas.getContext("2d");
    var html = document.documentElement;

    var reducir = false, ahorro = false, puntero = false;
    try { reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { /* sin matchMedia */ }
    try { ahorro = !!(navigator.connection && navigator.connection.saveData); } catch (e) { /* sin Network Information */ }
    try { puntero = window.matchMedia("(hover: hover) and (pointer: fine)").matches; } catch (e) { /* sin matchMedia */ }

    var COLORES = {
        dia: ["#20371A", "#4A6B41", "#889E80"],        // Verdes BIOMA (originales)
        noche: ["#cfe3c4", "#9cc48c", "#6fa05f"],
        viaje: ["#ff4fd8", "#7a5cff", "#22d3ee", "#a3e635", "#fbbf24"]
    };
    var LINEA = { dia: "#20371A", noche: "#b9d6ad" };
    var MAX_DISTANCIA = 120;
    var DPR = Math.min(window.devicePixelRatio || 1, 2);
    var width = 0, height = 0, particles = [], raf = null, mouse = { x: -9999, y: -9999, activo: false };

    function modo() { return html.getAttribute("data-bs-theme") === "dark" ? "noche" : "dia"; }
    function viaje() { return html.getAttribute("data-viaje") === "on"; }
    function paleta() { return viaje() ? COLORES.viaje : COLORES[modo()]; }

    function crear() {
        var colores = paleta();
        var cantidad = Math.floor(width * height / 12000);
        cantidad = Math.min(cantidad, ahorro ? 60 : 180);
        particles = [];
        for (var i = 0; i < cantidad; i++) {
            particles.push({
                x: Math.random() * width,
                y: Math.random() * height,
                vx: (Math.random() - 0.5) * 0.7,
                vy: (Math.random() - 0.5) * 0.7,
                radius: Math.random() * 2 + 1,
                color: colores[Math.floor(Math.random() * colores.length)]
            });
        }
    }

    function recolorear() {
        var colores = paleta();
        for (var i = 0; i < particles.length; i++) particles[i].color = colores[Math.floor(Math.random() * colores.length)];
        if (reducir) dibujar();
    }

    function medir() {
        width = window.innerWidth;
        height = window.innerHeight;
        canvas.width = Math.round(width * DPR);
        canvas.height = Math.round(height * DPR);
        ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    }

    function dibujar() {
        ctx.clearRect(0, 0, width, height);
        var enViaje = viaje();
        var i, j, p;

        for (i = 0; i < particles.length; i++) {
            p = particles[i];
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
            ctx.fillStyle = p.color;
            ctx.globalAlpha = 0.7;
            ctx.fill();
        }

        ctx.globalAlpha = 0.2;
        ctx.lineWidth = 1;
        ctx.strokeStyle = enViaje ? "#7a5cff" : LINEA[modo()];
        for (i = 0; i < particles.length; i++) {
            for (j = i + 1; j < particles.length; j++) {
                var dx = particles[i].x - particles[j].x;
                var dy = particles[i].y - particles[j].y;
                if (dx > MAX_DISTANCIA || dx < -MAX_DISTANCIA || dy > MAX_DISTANCIA || dy < -MAX_DISTANCIA) continue;
                if (Math.sqrt(dx * dx + dy * dy) < MAX_DISTANCIA) {
                    ctx.beginPath();
                    ctx.moveTo(particles[i].x, particles[i].y);
                    ctx.lineTo(particles[j].x, particles[j].y);
                    ctx.stroke();
                }
            }
        }

        // Hilos de micelio que buscan el cursor
        if (mouse.activo && !reducir) {
            ctx.lineWidth = 1.2;
            for (i = 0; i < particles.length; i++) {
                p = particles[i];
                var mx = p.x - mouse.x, my = p.y - mouse.y, d = Math.sqrt(mx * mx + my * my);
                if (d < 150) {
                    ctx.globalAlpha = 0.5 * (1 - d / 150);
                    ctx.strokeStyle = enViaje ? p.color : (modo() === "noche" ? "#cfe3c4" : "#4A6B41");
                    ctx.beginPath();
                    ctx.moveTo(p.x, p.y);
                    ctx.lineTo(mouse.x, mouse.y);
                    ctx.stroke();
                }
            }
        }
        ctx.globalAlpha = 1;
    }

    function mover() {
        for (var i = 0; i < particles.length; i++) {
            var p = particles[i];
            p.x += p.vx;
            p.y += p.vy;
            if (p.x < 0 || p.x > width) p.vx *= -1;
            if (p.y < 0 || p.y > height) p.vy *= -1;
        }
    }

    function ciclo() {
        raf = window.requestAnimationFrame(ciclo);
        mover();
        dibujar();
    }
    function iniciar() { if (!raf && !reducir) raf = window.requestAnimationFrame(ciclo); }
    function detener() { if (raf) { window.cancelAnimationFrame(raf); raf = null; } }

    medir();
    crear();
    if (reducir) dibujar(); else iniciar();

    var espera = null;
    window.addEventListener("resize", function () {
        window.clearTimeout(espera);
        espera = window.setTimeout(function () { medir(); crear(); if (reducir) dibujar(); }, 120);
    });
    document.addEventListener("visibilitychange", function () { if (document.hidden) detener(); else iniciar(); });
    window.addEventListener("bioma:tema", recolorear);
    window.addEventListener("bioma:viaje", recolorear);
    if (puntero && !reducir) {
        window.addEventListener("pointermove", function (e) { mouse.x = e.clientX; mouse.y = e.clientY; mouse.activo = true; }, { passive: true });
        document.addEventListener("pointerleave", function () { mouse.activo = false; });
    }
});
