// The opening scene: 1,000 simulated matches, one ball each, dropped onto the score it ended with. Drag to turn it.
function pitch(canvas, reduced) {
  const ctx = canvas.getContext("2d"), N = 1000, M = 6, GAP = .235, SIDE = 3, HOME = "#ffcf3f", AWAY = "#62c3ff", DRAW = "#c2c9d6";
  const ball = color => { const c = document.createElement("canvas"); c.width = c.height = 48; const x = c.getContext("2d"), g = x.createRadialGradient(18, 15, 2, 24, 24, 23); g.addColorStop(0, "#fff"); g.addColorStop(.28, color); g.addColorStop(1, d3.color(color).darker(1.7)); x.fillStyle = g; x.beginPath(); x.arc(24, 24, 22.5, 0, 7); x.fill(); return c; };
  const sprite = [ball(HOME), ball(DRAW), ball(AWAY)], balls = d3.range(N).map(i => ({ i, cell: -1, x: 0, y: 12, z: 0, side: 1 }));
  let W, H, D, S, cx, cy, turn = 0, pull = 0, mx = 0, seen = true, busy = 0, names = ["Home", "Away"], top = [], raf = 0, ct, st, cp, sp, swing = 0;
  const kind = c => { const i = c / M | 0, j = c % M; return i > j ? 0 : i === j ? 1 : 2; };
  const spot = (c, k) => { const layer = k / (SIDE * SIDE) | 0, r = k % (SIDE * SIDE); return [(c / M | 0) + .5 + (r % SIDE - 1) * GAP, .12 + layer * GAP * .92, c % M + .5 + ((r / SIDE | 0) - 1) * GAP]; };

  function size() {
    D = Math.min(2, devicePixelRatio || 1); W = canvas.clientWidth; H = canvas.clientHeight; canvas.width = W * D; canvas.height = H * D;
    S = Math.min(W / 9.4, H / 7.2); cx = W / 2; cy = H * .56; draw(performance.now());
  }
  function project(x, y, z) {
    x -= M / 2; z -= M / 2; const a = x * ct - z * st, b = x * st + z * ct, up = y * cp - b * sp, deep = b * cp + y * sp, f = 15 / (15 - deep); return [cx + a * S * f, cy - up * S * f, f, deep];
  }
  const line = pts => { ctx.beginPath(); pts.forEach((p, i) => { const q = project(...p); i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }); };
  function floor() {
    for (let i = 0; i < M; i++) { line([[i, 0, 0], [i + 1, 0, 0], [i + 1, 0, M], [i, 0, M]]); ctx.closePath(); ctx.fillStyle = i % 2 ? "#17402c" : "#1b4a33"; ctx.fill(); }
    const glow = project(M / 2, 0, M / 2), g = ctx.createRadialGradient(glow[0], glow[1], 0, glow[0], glow[1], S * 4.6); g.addColorStop(0, "#4ea87433"); g.addColorStop(1, "#0e172a99"); line([[0, 0, 0], [M, 0, 0], [M, 0, M], [0, 0, M]]); ctx.closePath(); ctx.fillStyle = g; ctx.fill();
    ctx.strokeStyle = "#ffffff2e"; ctx.lineWidth = 1; for (let i = 1; i < M; i++) { line([[i, 0, 0], [i, 0, M]]); ctx.stroke(); line([[0, 0, i], [M, 0, i]]); ctx.stroke(); }
    ctx.strokeStyle = "#ffffffcc"; ctx.lineWidth = 1.6; line([[0, 0, 0], [M, 0, 0], [M, 0, M], [0, 0, M]]); ctx.closePath(); ctx.stroke(); line([[0, 0, 0], [M, 0, M]]); ctx.setLineDash([5, 6]); ctx.stroke(); ctx.setLineDash([]);
    ctx.textAlign = "center"; ctx.textBaseline = "middle"; const small = Math.max(13, S * .3);
    for (let i = 0; i < M; i++) { const n = i === M - 1 ? "5+" : i, a = project(i + .5, 0, M + .42), b = project(M + .42, 0, i + .5); ctx.font = `700 ${small}px Sofia, sans-serif`; ctx.fillStyle = HOME; ctx.fillText(n, a[0], a[1]); ctx.fillStyle = AWAY; ctx.fillText(n, b[0], b[1]); }
    ctx.font = `600 ${Math.max(13, S * .27)}px Sofia, sans-serif`;
    [[names[0], HOME, [M / 2, 0, M + 1.05], [[0, 0, M], [M, 0, M]]], [names[1], AWAY, [M + 1.05, 0, M / 2], [[M, 0, M], [M, 0, 0]]]].forEach(([t, color, at, edge]) => { const p = project(...at), [a, b] = edge.map(e => project(...e)); let r = Math.atan2(b[1] - a[1], b[0] - a[0]); if (r > 1.57) r -= Math.PI; if (r < -1.57) r += Math.PI; ctx.save(); ctx.translate(p[0], p[1]); ctx.rotate(r); ctx.fillStyle = color; ctx.fillText(`${t} goals`, 0, 0); ctx.restore(); });
  }
  const fall = t => { const n = 7.5625, d = 2.75; return t < 1 / d ? n * t * t : t < 2 / d ? n * (t -= 1.5 / d) * t + .75 : t < 2.5 / d ? n * (t -= 2.25 / d) * t + .9375 : n * (t -= 2.625 / d) * t + .984375; };
  function draw(now) {
    const a = .785 + turn + pull + mx * .09 + (reduced ? 0 : Math.sin(swing) * .1), b = .62; ct = Math.cos(a); st = Math.sin(a); cp = Math.cos(b); sp = Math.sin(b);
    ctx.setTransform(D, 0, 0, D, 0, 0); ctx.clearRect(0, 0, W, H); floor(); const list = [];
    for (const o of balls) {
      if (o.cell < 0) continue; let x = o.tx, y = o.ty, z = o.tz, side = kind(o.cell);
      if (o.t0 != null) { const t = (now - o.t0) / o.len; if (t < 0) { x = o.x; y = o.y; z = o.z; side = o.side; } else if (t < 1) { const e = t * t * (3 - 2 * t); if (o.drop) y = o.y + (o.ty - o.y) * fall(t); else { x = o.x + (o.tx - o.x) * e; z = o.z + (o.tz - o.z) * e; y = o.y + (o.ty - o.y) * e + Math.sin(Math.PI * t) * o.high; if (t < .5) side = o.side; } } else o.t0 = null; }
      o.nx = x; o.ny = y; o.nz = z; if (y > 11) continue; const p = project(x, y, z); list.push([p[3], p[0], p[1], p[2], side]);
    }
    list.sort((p, q) => p[0] - q[0]); const r = GAP * .54 * S; for (const p of list) { const k = r * p[3]; ctx.drawImage(sprite[p[4]], p[1] - k, p[2] - k, 2 * k, 2 * k); }
    const show = Math.max(0, Math.min(1, (now - busy + 300) / 300)); if (!show) return;
    ctx.globalAlpha = show; ctx.textAlign = "center";
    top.forEach((t, n) => { const p = project(t.i + .5, t.high + .3, t.j + .5), big = Math.max(n ? 17 : 22, S * (n ? .42 : .66)); ctx.lineJoin = "round"; ctx.lineWidth = 5; ctx.strokeStyle = "#0e172a"; ctx.fillStyle = "#ffffff"; ctx.font = `800 ${big}px SofiaXC, sans-serif`; const text = `${t.i}-${t.j}  ${(t.p * 100).toFixed(n ? 0 : 1)}%`; ctx.strokeText(text, p[0], p[1] - big * .5); ctx.fillText(text, p[0], p[1] - big * .5); });
    ctx.globalAlpha = 1;
  }
  let last = 0;
  function loop(now) { raf = 0; if (!seen) return; swing += Math.min(50, now - last) * .00022; last = now; if (!holding) pull *= .985; draw(now); raf = requestAnimationFrame(loop); }
  const wake = () => { if (!raf && seen && !reduced) { last = performance.now(); raf = requestAnimationFrame(loop); } };

  function set(match, home, away) {
    names = [home, away]; const p = new Array(M * M).fill(0); match.g.forEach((row, i) => row.forEach((v, j) => p[Math.min(i, 5) * M + Math.min(j, 5)] += v));
    const want = p.map(v => Math.floor(v * N)); p.map((v, i) => [v * N - want[i], i]).sort((a, b) => b[0] - a[0]).slice(0, N - d3.sum(want)).forEach(([, i]) => want[i]++);
    top = match.scores.filter(s => s[0] < 5 && s[1] < 5).slice(0, 3).map(([i, j, v]) => ({ i, j, p: v, high: Math.ceil(want[i * M + j] / 9) * GAP })).filter((t, n, all) => all.slice(0, n).every(o => Math.abs(o.i - t.i) + Math.abs(o.j - t.j) > 1 || n < 1));
    const now = performance.now(), first = balls[0].cell < 0, held = d3.range(M * M).map(() => []), free = [];
    d3.shuffle(balls.slice()).forEach(o => { if (o.cell >= 0 && held[o.cell].length < want[o.cell]) held[o.cell].push(o); else free.push(o); });
    held.forEach((h, c) => { while (h.length < want[c]) { const o = free.pop(); o.move = c; h.push(o); } });
    held.forEach((h, c) => { h.sort((a, b) => (a.move != null) - (b.move != null) || a.ty - b.ty); h.forEach((o, k) => {
      const [x, y, z] = spot(c, k), from = o.cell; if (from >= 0) o.side = kind(from); o.x = o.nx ?? x; o.y = o.ny ?? 12; o.z = o.nz ?? z; [o.tx, o.ty, o.tz] = [x, y, z]; o.cell = c; o.move = null;
      if (reduced) { o.t0 = null; return; }
      o.drop = first; if (first) { o.x = x; o.z = z; o.y = 12; o.t0 = now + 250 + k * 95 + Math.random() * 380; o.len = 1000; } else { o.t0 = now + Math.random() * 420; o.len = 720; o.high = from === c ? 0 : 1.2 + Math.random() * 1.6; }
    }); });
    busy = reduced ? 0 : d3.max(balls, o => o.t0 + o.len) + 300; reduced ? draw(performance.now()) : wake();
  }
  let holding = false, startX = 0, start = 0; canvas.style.touchAction = "pan-y";
  canvas.onpointerdown = e => { if (reduced) return; holding = true; startX = e.clientX; start = pull; canvas.setPointerCapture(e.pointerId); };
  canvas.onpointermove = e => { if (holding) pull = Math.max(-1.4, Math.min(1.4, start + (e.clientX - startX) / 260)); };
  canvas.onpointerup = canvas.onpointercancel = () => holding = false;
  if (!reduced) addEventListener("pointermove", e => { if (e.pointerType === "mouse") mx += ((e.clientX / innerWidth - .5) - mx) * .08; }, { passive: true });
  new IntersectionObserver(e => { seen = e[0].isIntersecting; wake(); }).observe(canvas); new ResizeObserver(size).observe(canvas); size(); document.fonts?.ready.then(() => draw(performance.now()));
  return { set };
}
