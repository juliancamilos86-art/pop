/*
 * Red de micelio: escena de la portada guiada por el scroll.
 * Autor: Julián Camilo Quintero Martínez · Junior Infrastructure Engineer · 2026-12-06
 *
 * - El scroll dentro del bloque alto (.rm__track) elige el hongo activo y su avance local (--t, --g).
 * - Un canvas dibuja una red de hifas que brota desde la base del hongo y se reconstruye distinta en cada escena.
 * - Con "reducir movimiento" no se activa nada: queda la lista estática del HTML.
 */
(function () {
  "use strict";
  var root = document.querySelector("[data-red-micelio]");
  if (!root) return;

  var stage = root.querySelector(".rm__stage");
  var track = root.querySelector(".rm__track");
  var canvas = root.querySelector(".rm__red");
  var escenas = [].slice.call(root.querySelectorAll(".rm-esc"));
  var puntos = [].slice.call(root.querySelectorAll(".rm__punto"));
  var n = escenas.length;
  if (!n || !canvas || !canvas.getContext) return;

  var ctx = canvas.getContext("2d");
  var mq = window.matchMedia("(prefers-reduced-motion: reduce)");
  var vivo = false, activa = -1, p = 0, g = 0, gObj = 0, w = 0, h = 0, dpr = 1;
  var redes = {}, enVista = false, raf = 0, rafScroll = 0, t0 = performance.now();
  var color = "#a87a22";

  function clamp(x, a, b) { return Math.max(a, Math.min(b, x)); }
  function ease(x) { return 1 - Math.pow(1 - clamp(x, 0, 1), 3); }

  // Generador pseudoaleatorio con semilla: cada especie siempre dibuja la misma red.
  function rng(seed) {
    var s = seed >>> 0;
    return function () { s = (s + 0x6D2B79F5) >>> 0; var t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }

  function origen() {
    // Se usa la posición de diseño (sin transformaciones) para que la red no dependa de la animación de entrada.
    var a = escenas[Math.max(0, activa)].querySelector(".rm-esc__arte");
    if (!a.offsetWidth) return { x: w * 0.3, y: h * 0.9 };
    return { x: a.offsetLeft + a.offsetWidth / 2, y: a.offsetTop + a.offsetHeight - 6 };
  }

  function rama(R, lista, x, y, ang, largo, prof, retraso) {
    var pasos = Math.max(4, Math.round(largo / 22)), pts = [{ x: x, y: y }], a = ang, l = largo / pasos, i;
    for (i = 0; i < pasos; i++) {
      a += (R() - 0.5) * 0.7;
      x += Math.cos(a) * l; y += Math.sin(a) * l;
      pts.push({ x: x, y: y });
    }
    var acum = [0];
    for (i = 1; i < pts.length; i++) acum.push(acum[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y));
    lista.push({ pts: pts, acum: acum, total: acum[acum.length - 1], prof: prof, retraso: retraso, dur: 0.22 + prof * 0.04 });
    if (prof >= 4) return;
    var hijos = 1 + Math.round(R() * 2);
    for (i = 0; i < hijos; i++) {
      var k = 1 + Math.floor(R() * (pts.length - 2)), s = pts[k];
      var lado = (R() < 0.5 ? -1 : 1) * (0.5 + R() * 0.7);
      rama(R, lista, s.x, s.y, a + lado, largo * (0.5 + R() * 0.25), prof + 1, retraso + (acum[k] / Math.max(1, acum[acum.length - 1])) * 0.2 + 0.05 + R() * 0.05);
    }
  }

  function construir(i) {
    var R = rng(777 + i * 131), o = origen(), lista = [], k;
    var raices = w < 768 ? 7 : 11;
    for (k = 0; k < raices; k++) {
      var ang = -Math.PI * (0.05 + 0.9 * (k / (raices - 1))) + (R() - 0.5) * 0.25;
      rama(R, lista, o.x, o.y, ang, Math.min(w, h) * (0.32 + R() * 0.3), 0, R() * 0.12);
    }
    return lista;
  }

  function dibujar(ahora) {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    if (activa < 0) return;
    var red = redes[activa] || (redes[activa] = construir(activa));
    var brillo = (ahora - t0) / 1000;
    ctx.lineCap = "round"; ctx.lineJoin = "round"; ctx.strokeStyle = color; ctx.fillStyle = color;
    for (var b = 0; b < red.length; b++) {
      var r = red[b], f = clamp((g - r.retraso) / r.dur, 0, 1);
      if (f <= 0) continue;
      var hasta = r.total * ease(f), j = 1;
      ctx.globalAlpha = 0.2 + 0.4 * (1 - r.prof / 5);
      ctx.lineWidth = Math.max(0.6, 2.6 - r.prof * 0.5);
      ctx.beginPath(); ctx.moveTo(r.pts[0].x, r.pts[0].y);
      while (j < r.pts.length && r.acum[j] <= hasta) { ctx.lineTo(r.pts[j].x, r.pts[j].y); j++; }
      var tx = r.pts[j - 1].x, ty = r.pts[j - 1].y;
      if (j < r.pts.length) {
        var u = (hasta - r.acum[j - 1]) / (r.acum[j] - r.acum[j - 1] || 1);
        tx += (r.pts[j].x - tx) * u; ty += (r.pts[j].y - ty) * u;
        ctx.lineTo(tx, ty);
      }
      ctx.stroke();
      // Punta viva (se apaga al terminar) y destello que viaja por las ramas gruesas.
      if (f < 1) { ctx.globalAlpha = 0.9; ctx.beginPath(); ctx.arc(tx, ty, 2.4 - r.prof * 0.3, 0, 6.2832); ctx.fill(); }
      else if (r.prof < 2) {
        var q = ((brillo * 0.18 + b * 0.173) % 1), pos = q * r.total, m = 1;
        while (m < r.acum.length - 1 && r.acum[m] < pos) m++;
        var uu = (pos - r.acum[m - 1]) / (r.acum[m] - r.acum[m - 1] || 1);
        ctx.globalAlpha = 0.85 * Math.sin(q * Math.PI);
        ctx.beginPath(); ctx.arc(r.pts[m - 1].x + (r.pts[m].x - r.pts[m - 1].x) * uu, r.pts[m - 1].y + (r.pts[m].y - r.pts[m - 1].y) * uu, 2.6, 0, 6.2832); ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
  }

  function bucle(ahora) {
    raf = 0;
    if (!vivo || !enVista) return;
    g += (gObj - g) * 0.12;
    if (Math.abs(gObj - g) < 0.001) g = gObj;
    dibujar(ahora);
    raf = requestAnimationFrame(bucle);
  }
  function arrancar() { if (!raf && vivo && enVista && !document.hidden) raf = requestAnimationFrame(bucle); }

  function medir() {
    var rs = stage.getBoundingClientRect();
    w = Math.round(rs.width); h = Math.round(rs.height);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    redes = {};
  }

  function activar(i) {
    if (i === activa) return;
    activa = i;
    escenas.forEach(function (e, k) {
      e.classList.toggle("on", k === i);
      e.setAttribute("aria-hidden", k === i ? "false" : "true");
    });
    puntos.forEach(function (d, k) { d.setAttribute("aria-current", k === i ? "true" : "false"); });
    var e = escenas[i];
    stage.style.setProperty("--rm-fondo", e.getAttribute("data-fondo"));
    stage.style.setProperty("--rm-acento", e.getAttribute("data-acento"));
    stage.style.setProperty("--rm-tinta", e.getAttribute("data-tinta"));
    if (e.hasAttribute("data-oscuro")) stage.setAttribute("data-oscuro", "1"); else stage.removeAttribute("data-oscuro");
    color = e.getAttribute("data-acento");
    g = 0; // la red se reconstruye desde cero con cada hongo
    delete redes[i];
  }

  function actualizar() {
    rafScroll = 0;
    if (!vivo) return;
    var r = track.getBoundingClientRect(), vh = window.innerHeight;
    var recorrido = Math.max(1, r.height - vh);
    p = clamp(-r.top / recorrido, 0, 1);
    var x = p * n, i = Math.min(n - 1, Math.floor(x)), t = x - i;
    if (p >= 1) { i = n - 1; t = 1; }
    activar(i);
    var avance = ease(t * 2.4); // el hongo brota en el primer 40 % de su tramo
    var e = escenas[i];
    e.style.setProperty("--t", t.toFixed(3));
    e.style.setProperty("--g", avance.toFixed(3));
    root.style.setProperty("--rm-p", p.toFixed(4));
    gObj = clamp(t * 1.5 + 0.08, 0, 1);
    enVista = r.top < vh && r.bottom > 0;
    arrancar();
  }

  function pedir() { if (!rafScroll) rafScroll = requestAnimationFrame(actualizar); }

  function encender() {
    if (vivo) return;
    vivo = true;
    root.classList.add("rm--vivo");
    root.style.setProperty("--rm-n", n);
    medir(); activa = -1; actualizar();
  }
  function apagar() {
    if (!vivo) return;
    vivo = false; activa = -1;
    root.classList.remove("rm--vivo");
    escenas.forEach(function (e) { e.classList.remove("on"); e.removeAttribute("aria-hidden"); e.style.removeProperty("--t"); e.style.removeProperty("--g"); });
    ["--rm-fondo", "--rm-acento", "--rm-tinta"].forEach(function (v) { stage.style.removeProperty(v); });
    stage.removeAttribute("data-oscuro");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
  }
  function sincronizar() { if (mq.matches) apagar(); else encender(); }

  puntos.forEach(function (d) {
    d.addEventListener("click", function () {
      var i = parseInt(d.getAttribute("data-ir"), 10);
      var base = track.getBoundingClientRect().top + window.pageYOffset;
      var recorrido = track.offsetHeight - window.innerHeight;
      window.scrollTo({ top: base + ((i + 0.55) / n) * recorrido, behavior: mq.matches ? "auto" : "smooth" });
    });
  });

  window.addEventListener("scroll", pedir, { passive: true });
  window.addEventListener("resize", function () { if (vivo) { medir(); pedir(); } });
  document.addEventListener("visibilitychange", arrancar);
  if (mq.addEventListener) mq.addEventListener("change", sincronizar); else if (mq.addListener) mq.addListener(sincronizar);

  sincronizar();
  window.__redMicelio = { escenas: n };
})();
