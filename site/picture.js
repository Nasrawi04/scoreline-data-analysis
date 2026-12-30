// The match as a ticket to share: the two clubs' colours on top, the chances on the stub. Drawn here in the browser, nothing is sent anywhere.
const Card = (() => {
  const W = 1080, T = 1920, CUT = 1180, NUM = "SofiaXC, sans-serif", TXT = "Sofia, sans-serif";
  const LOOK = { dark: { base: "#0e172a", ink: "#ffffff", soft: "#a9b5cc", line: "#2b3a5c", draw: "#7a87a0" }, light: { base: "#f7f8fc", ink: "#0e172a", soft: "#546076", line: "#d5dce8", draw: "#a5afc1" } };
  const rgb = c => (c.length === 4 ? [...c.slice(1)].map(x => x + x) : c.slice(1).match(/../g)).map(x => parseInt(x, 16)), mix = (a, b, k) => "#" + rgb(a).map((v, i) => Math.round(v + (rgb(b)[i] - v) * k).toString(16).padStart(2, "0")).join("");
  const bright = c => rgb(c).reduce((s, v, i) => s + v * [.3, .59, .11][i], 0) / 255, far = (a, b) => Math.hypot(...rgb(a).map((v, i) => v - rgb(b)[i]));
  // the same colour, made light or dark enough to read on the ticket
  const lift = (c, l) => { const [r, g, b] = rgb(c).map(v => v / 255), hi = Math.max(r, g, b), lo = Math.min(r, g, b), d = hi - lo, s = d < .06 ? 0 : Math.max(.72, d / (1 - Math.abs(hi + lo - 1) || 1)), t = !d ? 0 : hi === r ? ((g - b) / d + 6) % 6 : hi === g ? (b - r) / d + 2 : (r - g) / d + 4, k = Math.min(1, s) * Math.min(l, 1 - l), f = n => { const q = (n + t * 2) % 12; return Math.round((l - k * Math.max(-1, Math.min(q - 3, 9 - q, 1))) * 255).toString(16).padStart(2, "0"); }; return "#" + f(0) + f(8) + f(4); };
  const store = { get: () => { try { return JSON.parse(localStorage.card || "{}"); } catch { return {}; } }, set: v => { try { localStorage.card = JSON.stringify(v); } catch { } } };
  const load = src => src ? new Promise(ok => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; }) : null;
  const box = document.createElement("dialog"); box.id = "ticket"; box.setAttribute("aria-label", "Share this prediction"); document.body.append(box);
  document.head.insertAdjacentHTML("beforeend", `<style>#ticket{border:1px solid var(--line);border-radius:20px;background:var(--card);color:var(--text);padding:18px;width:min(720px,calc(100vw - 24px));max-height:calc(100dvh - 24px);overflow-y:auto}#ticket::backdrop{background:#0a0f1ccc;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px)}#ticket[open]{animation:ticket .3s cubic-bezier(.2,.8,.2,1)}@keyframes ticket{from{opacity:0;transform:translateY(14px)}}#ticket .head{margin-bottom:14px;flex-wrap:nowrap}#ticket h2{font:800 1.6rem/1.1 var(--num)}#ticket .in2{display:grid;grid-template-columns:minmax(0,300px) minmax(0,1fr);gap:26px;align-items:center}#ticket canvas{display:block;width:100%;height:auto;filter:drop-shadow(0 10px 22px #0a0f1c55)}#ticket h3{font-size:.9375rem;font-weight:700;margin:0 0 7px}#ticket .opts{display:grid;gap:18px}#ticket .seg{display:flex}#ticket .seg button{flex:1}#ticket .do{display:flex;flex-wrap:wrap;gap:9px;margin-top:4px}#ticket .do .btn{flex:1;justify-content:center}#ticket .main{background:var(--act);border-color:var(--act);color:var(--onact);flex-basis:100%!important}#ticket .say{min-height:1.4em;margin:0;color:var(--soft);font-size:.9375rem}@media(max-width:620px){#ticket .in2{grid-template-columns:minmax(0,1fr);gap:16px}#ticket canvas{width:min(64%,calc(46dvh * 9 / 16));margin:0 auto}}@media(prefers-reduced-motion:reduce){#ticket[open]{animation:none}}</style>`);

  function draw(d, look) {
    const L = LOOK[look.tone], c = document.createElement("canvas"); c.width = W; c.height = T; const x = c.getContext("2d");
    const say = (t, X, Y, size, { color = L.ink, align = "left", face = NUM, weight = 800, room = W, min = 14 } = {}) => { x.textAlign = align; x.fillStyle = color; do x.font = `${weight} ${size}px ${face}`; while (x.measureText(t).width > room && (size -= 2) > min); x.fillText(t, X, Y); return x.measureText(t).width; };
    const small = (t, X, Y, o = {}) => say(t, X, Y, o.size || 31, { color: L.soft, face: TXT, weight: 600, ...o });
    const [h, a] = d.clubs, ball = (cx, cy, r, line, fill) => { x.save(); x.beginPath(); x.arc(cx, cy, r, 0, 7); x.clip(); x.translate(cx, cy); x.scale(r / BALL.r, r / BALL.r); x.translate(-BALL.c, -BALL.c); x.lineCap = "round"; x.lineWidth = 6; x.strokeStyle = line; x.stroke(new Path2D(BALL.seams)); x.fillStyle = fill; x.fill(new Path2D(BALL.pent)); x.restore(); };
    x.save(); x.beginPath(); x.roundRect(0, 0, W, T, 52); x.clip(); x.fillStyle = L.base; x.fillRect(0, 0, W, T);

    // the picture: each club's colour on its own side
    x.save(); x.beginPath(); x.rect(0, 0, W, CUT); x.clip();
    if (look.top === "clubs") {
      const right = far(h.color, a.color) < 95 ? mix(a.color, "#05070d", .5) : a.color;
      x.fillStyle = h.color; x.fillRect(0, 0, W, CUT); x.fillStyle = right; x.beginPath(); x.moveTo(660, 0); x.lineTo(W, 0); x.lineTo(W, CUT); x.lineTo(420, CUT); x.fill();
      x.strokeStyle = "#ffffff"; x.lineWidth = 7; x.beginPath(); x.moveTo(660, -5); x.lineTo(420, CUT + 5); x.stroke();
    } else { const g = x.createRadialGradient(W / 2, 480, 60, W / 2, 560, 900); g.addColorStop(0, "#1a63d8"); g.addColorStop(.55, "#0a3f9e"); g.addColorStop(1, "#041d52"); x.fillStyle = g; x.fillRect(0, 0, W, CUT); }
    let g = x.createLinearGradient(0, 0, 0, CUT); g.addColorStop(0, "#060b18b0"); g.addColorStop(.2, "#060b1826"); g.addColorStop(.5, "#060b1840"); g.addColorStop(1, "#060b18d8"); x.fillStyle = g; x.fillRect(0, 0, W, CUT);
    ball(W / 2, 925, 400, "#ffffff2b", "#ffffff1c"); x.restore();

    const mark = say("Scoreline", 132, 118, 60, { color: "#fff" }); if (d.logo) { x.save(); x.beginPath(); x.roundRect(56, 66, 62, 62, 15); x.clip(); x.drawImage(d.logo, 56, 66, 62, 62); x.restore(); }
    small(d.date, W - 60, 110, { color: "#fff", align: "right", size: 34, room: W - 260 - mark });
    [[h, 270], [a, W - 270]].forEach(([k, X]) => {
      x.save(); x.shadowColor = "#00000066"; x.shadowBlur = 40; x.shadowOffsetY = 14; x.fillStyle = k.crest ? "#fff" : k.paint[0]; x.beginPath(); x.arc(X, 372, 146, 0, 7); x.fill(); x.restore();
      if (k.crest) { const s = 204 / Math.max(k.crest.naturalWidth, k.crest.naturalHeight), w = k.crest.naturalWidth * s, q = k.crest.naturalHeight * s; x.imageSmoothingQuality = "high"; x.drawImage(k.crest, X - w / 2, 372 - q / 2, w, q); }
      else { x.strokeStyle = k.paint[1]; x.lineWidth = 9; x.beginPath(); x.arc(X, 372, 130, 0, 7); x.stroke(); say(k.code, X, 412, 118, { color: k.paint[1], align: "center", weight: 900 }); }
      say(k.name, X, 640, 104, { color: "#fff", align: "center", weight: 900, room: 440 });
    });
    small(`Predicted score, ${d.chance} likely`, W / 2, 760, { color: "#fff", align: "center", size: 38 });
    x.save(); x.shadowColor = "#00000080"; x.shadowBlur = 50; x.shadowOffsetY = 12; say(d.score[0], W / 2 - 58, 1080, 390, { color: "#fff", align: "right", weight: 900 }); say(d.score[1], W / 2 + 58, 1080, 390, { color: "#fff", weight: 900 }); x.fillStyle = "#fff"; x.fillRect(W / 2 - 32, 938, 64, 24); x.restore();

    // the stub
    x.fillStyle = L.line; for (let i = 72; i < W - 60; i += 26) { x.beginPath(); x.arc(i, CUT + 2, 5, 0, 7); x.fill(); }
    const dark = look.tone === "dark", seen = k => dark ? lift(k, .68) : bright(k) > .5 ? lift(k, .36) : k, one = seen(h.color), two = [seen(a.color), ...(dark ? ["#7cc4ff", "#ffcf3f"] : ["#1a5fb4", "#8a5b00"])].find(c => far(one, c) > 120);
    say(d.three[0], 60, 1342, 132, { color: one, weight: 900 }); say(d.three[1], W / 2, 1342, 92, { align: "center" }); say(d.three[2], W - 60, 1342, 132, { color: two, align: "right", weight: 900 });
    small(`${h.name} win`, 60, 1390, { room: 380 }); small("Draw", W / 2, 1390, { align: "center" }); small(`${a.name} win`, W - 60, 1390, { align: "right", room: 380 });
    let X = 60; [one, L.draw, two].forEach((k, i) => { const w = (W - 120 - 16) * d.result[i]; x.fillStyle = k; x.beginPath(); x.roundRect(X, 1418, w, 26, 8); x.fill(); X += w + 8; });
    d.facts.forEach(([t, v], i) => { const at = [60, W / 2, W - 60][i], align = ["left", "center", "right"][i]; say(v, at, 1552, 70, { align, room: 330 }); small(t, at, 1596, { align, room: 310, size: 29 }); });
    x.fillStyle = L.line; x.fillRect(60, 1634, W - 120, 2);
    if (d.scorers) { small("Most likely to score", W / 2, 1686, { align: "center", size: 29 }); d.scorers.forEach(([n, v], i) => { const at = i ? W - 60 : 60, align = i ? "right" : "left"; say(n, at, 1748, 52, { align, room: 440 }); say(v, at, 1802, 46, { align, color: i ? two : one }); }); }
    else if (d.goals) { small("Expected goals", W / 2, 1700, { align: "center", size: 29 }); say(d.goals, W / 2, 1782, 76, { align: "center" }); }
    d.foot.forEach((t, i) => small(t, W / 2, 1848 + i * 34, { align: "center", size: 23, weight: 500, room: W - 150 })); x.restore();
    x.save(); x.globalCompositeOperation = "destination-out"; [0, W].forEach(v => { x.beginPath(); x.arc(v, CUT, 40, 0, 7); x.fill(); }); x.restore(); return c;
  }

  // d: what to draw. Pictures (d.logo and each club's crest) come as addresses
  async function open(d) {
    const look = { top: "clubs", tone: "dark", ...store.get() }, seg = (k, t, list) => `<div><h3 id="tk-${k}">${t}</h3><div class="seg" role="group" aria-labelledby="tk-${k}">${list.map(([v, n]) => `<button type="button" data-look="${k}" data-to="${v}" aria-pressed="${look[k] === v}">${n}</button>`).join("")}</div></div>`;
    let blob = null, canvas = null; const file = () => new File([blob], d.file, { type: "image/png" }), can = (() => { try { return !!navigator.canShare?.({ files: [new File(["x"], "x.png", { type: "image/png" })] }); } catch { return false; } })(), copy = !!navigator.clipboard?.write && typeof ClipboardItem !== "undefined";
    box.innerHTML = `<div class="head"><h2>Share this prediction</h2><button type="button" class="btn" data-close>Close</button></div><div class="in2"><div class="pv"></div><div class="opts">${seg("top", "Picture", [["clubs", "Club colours"], ["ball", "Scoreline blue"]])}${seg("tone", "Ticket", [["dark", "Dark"], ["light", "Light"]])}<div class="do">${can ? '<button type="button" class="btn main" data-do="share">Share</button>' : ""}<button type="button" class="btn${can ? "" : " main"}" data-do="save">Save picture</button>${copy ? '<button type="button" class="btn" data-do="copy">Copy</button>' : ""}</div><p class="say" role="status"></p></div></div>`;
    const say = t => box.querySelector(".say").textContent = t; if (!box.open) box.showModal(); box.scrollTop = 0;
    const ready = Promise.all([load(d.logo), load(d.clubs[0].crest), load(d.clubs[1].crest), ...["900 90px SofiaXC", "800 90px SofiaXC", "600 30px Sofia", "500 30px Sofia"].map(f => document.fonts.load(f, "Aéğ1%"))]).then(([logo, p, q]) => ({ ...d, logo, clubs: [{ ...d.clubs[0], crest: p }, { ...d.clubs[1], crest: q }] }));
    let made; const paint = () => made = ready.then(async all => { canvas = draw(all, look); canvas.setAttribute("role", "img"); canvas.setAttribute("aria-label", `${d.clubs[0].name} v ${d.clubs[1].name}, predicted ${d.score.join("-")}`); box.querySelector(".pv").replaceChildren(canvas); blob = await new Promise(r => canvas.toBlob(r, "image/png")); Card.last = canvas; return blob; });
    box.onclick = async e => {
      if (e.target === box || e.target.closest("[data-close]")) return box.close(); const b = e.target.closest("button"); if (!b) return; const { look: k, to, do: act } = b.dataset;
      if (k) { look[k] = to; store.set(look); box.querySelectorAll(`[data-look=${k}]`).forEach(o => o.setAttribute("aria-pressed", o.dataset.to === to)); return paint(); }
      try {
        if (act === "share") { if (!blob) await made; await navigator.share({ files: [file()], title: "Scoreline" }); }
        if (act === "copy") { await navigator.clipboard.write([new ClipboardItem({ "image/png": made })]); say("Copied. Paste it anywhere."); }
        if (act === "save") { await made; const l = document.createElement("a"); l.href = URL.createObjectURL(blob); l.download = d.file; l.click(); setTimeout(() => URL.revokeObjectURL(l.href), 5000); say("Saved to your downloads."); }
      } catch (err) { if (err?.name !== "AbortError") say(act === "copy" ? "It couldn't be copied here. Try Save picture." : "That didn't work here. Try another button."); }
    };
    await paint();
  }
  return { open };
})();
