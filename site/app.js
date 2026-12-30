const $ = s => document.querySelector(s), reduced = matchMedia("(prefers-reduced-motion:reduce)").matches;
const pct = (p, d = 0) => p > 0 && p < .005 && !d ? "<1%" : p > .995 && p < 1 ? ">99%" : (p * 100).toFixed(d) + "%";
const three = p => { const v = p.map(x => Math.floor(x * 100)); p.map((x, i) => [x * 100 - v[i], i]).sort((a, b) => b[0] - a[0]).slice(0, 100 - d3.sum(v)).forEach(([, i]) => v[i]++); return v.map(x => x + "%"); }; // so three chances always add up to 100
const day = (d, o = { weekday: "long", day: "numeric", month: "long" }) => new Date(d + "T12:00").toLocaleDateString("en-GB", o), plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
const per = (a, b) => (a / b).toFixed(2), last = name => name.length > 11 && name.includes(" ") ? name.slice(name.indexOf(" ") + 1) : name;
const tip = $("#tip"), point = (el, html) => { el.addEventListener("pointermove", e => { tip.innerHTML = html(); const w = tip.offsetWidth; tip.style.cssText = `opacity:1;transform:translate(${Math.min(innerWidth - w - 8, e.clientX + 14)}px,${Math.max(8, e.clientY - tip.offsetHeight - 14)}px)`; }); el.addEventListener("pointerleave", () => tip.style.opacity = 0); };
const ROLE = ["Starts", "Off the bench", "Not playing"], FULL = [.9, .27, 0];

fetch("data/site.json").then(r => r.json()).then(d => {
  const C = d.clubs, home = $("#home"), away = $("#away"), scene = pitch($("#pitch"), reduced), roles = {}, more = {}; let h, a, m, run;
  C.forEach((c, i) => { home.add(new Option(c.name.replace(" & Hove Albion", ""), i)); away.add(new Option(c.name.replace(" & Hove Albion", ""), i)); });
  const today = new Date(Date.now() - 4 * 36e5).toISOString().slice(0, 10), coming = d.next.filter(f => f[0] >= today), first = coming[0]?.[0], round = coming.filter(f => f[0] === first), chelsea = C.findIndex(c => c.name === "Chelsea");
  const asked = new URLSearchParams(location.hash.slice(1)), find = k => C.findIndex(c => c.code === asked.get(k)), start = round.find(f => f.includes(chelsea)) || round[0] || [0, 0, 1];
  h = find("home"); a = find("away"); if (h < 0 || a < 0 || h === a) [, h, a] = start; home.value = h; away.value = a; dropdown(home); dropdown(away);

  $("#next-h").textContent = round.length ? `Next matches, ${day(first)}` : "";
  round.forEach(([, x, y]) => { const b = document.createElement("button"); b.type = "button"; b.textContent = `${C[x].short} v ${C[y].short}`; b.dataset.m = `${x}-${y}`; b.onclick = () => go(x, y); $("#next").append(b); });

  function go(x, y) { h = x; a = y; home.value = x; away.value = y; home.sync(); away.sync(); show(); history.replaceState(null, "", `#home=${C[h].code}&away=${C[a].code}`); }
  home.onchange = () => { const x = +home.value; go(x, x === a ? h : a); }; away.onchange = () => { const y = +away.value; go(y === h ? a : h, y); };
  $("#swap").onclick = e => { e.currentTarget.classList.toggle("turn"); go(a, h); };

  const bar = p => `<div class="bar" aria-hidden="true">${["h", "d", "a"].map((k, i) => `<i class="${k}" style="flex-grow:${p[i]}"></i>`).join("")}</div>`;
  const grow = (el, from) => { if (!reduced && from) gsap.from(el, { scaleX: 0, duration: .8, stagger: .04, ease: "power3.out", clearProps: "transform" }); };
  // Keep the bars that are already there, so they slide to the new value instead of jumping
  function bars(box, p, html) { const old = [...box.querySelectorAll(".bar i")].map(i => i.style.flexGrow); box.innerHTML = html; const now = [...box.querySelectorAll(".bar i")]; if (old.length === now.length && !reduced) { const end = now.map(i => i.style.flexGrow); now.forEach((i, k) => { i.style.transition = "none"; i.style.flexGrow = old[k]; }); box.offsetWidth; now.forEach((i, k) => { i.style.transition = ""; i.style.flexGrow = end[k]; }); } }
  function slide(box, html) { const old = [...box.querySelectorAll("[data-x]")].map(i => i.dataset.x); box.innerHTML = html; const now = [...box.querySelectorAll("[data-x]")]; now.forEach((i, k) => { i.style.transition = "none"; i.style.transform = `scaleX(${reduced ? i.dataset.x : old[k] ?? 0})`; }); box.offsetWidth; now.forEach(i => { i.style.transition = ""; i.style.transform = `scaleX(${i.dataset.x})`; }); }

  function show() {
    const H = C[h], A = C[a]; m = Engine.match(d, h, a); const p = three(m.result); stop(); $("#live").hidden = true; $("#play").textContent = "Play one match";
    scene.set(m, H.short, A.short); document.querySelectorAll("#next button").forEach(b => b.setAttribute("aria-pressed", b.dataset.m === `${h}-${a}`)); $("#nav-match").textContent = `${H.short} v ${A.short}`;
    bars($("#odds"), 0, `<div class="h"><b>${p[0]}</b><span>${H.short} win</span></div><div class="d"><b>${p[1]}</b><span>Draw</span></div><div class="a"><b>${p[2]}</b><span>${A.short} win</span></div>${bar(m.result)}`);
    $("#m-title").innerHTML = `<span class="h-ink">${H.short}</span> v <span class="a-ink">${A.short}</span>`;
    bars($("#wins"), 0, [["Full match", m.result], ["First half only", m.first], ["Second half only", m.second]].map(([t, q]) => { const v = three(q); return `<div class="win"><p><span><b>${v[0]}</b> ${H.short}</span><em>${t}: draw ${v[1]}</em><span>${A.short} <b>${v[2]}</b></span></p>${bar(q)}</div>`; }).join(""));
    // Of each pair of opposites, the likelier one
    const pick = (yes, no, q) => q >= .5 ? [yes, q] : [no, 1 - q], fav = m.result[0] >= m.result[2] ? 0 : 2, F = fav ? A : H, halves = m.more.indexOf(Math.max(...m.more)), open = m.opener[0] > m.opener[1] ? 0 : 1;
    const list = [pick("2 goals or more", "0 or 1 goal", m.over15), pick("3 goals or more", "2 goals or fewer", m.over25), pick("4 goals or more", "3 goals or fewer", m.over35), pick("Both teams score", "At least one team doesn't score", m.both), pick(`${H.short} score`, `${H.short} don't score`, 1 - m.clean_away), pick(`${A.short} score`, `${A.short} don't score`, 1 - m.clean_home), pick("A goal before half-time", "No goals before half-time", m.early),
      [`${F.short} win or draw`, m.result[fav] + m.result[1]], [`${F.short} win`, m.result[fav]], [`${[H, A][open].short} score first`, m.opener[open]], [["More goals in the first half", "The same number of goals in each half", "More goals in the second half"][halves], m.more[halves]]].sort((x, y) => y[1] - x[1]);
    slide($("#likely"), list.map(([t, q]) => `<p class="like"><span>${t}</span><b>${pct(q)}</b></p>`).join("").replace(/<p class="like">(.*?)<\/p>/g, (_, x) => `<div class="like">${x}<div><i data-x="0"></i></div></div>`)); $("#likely").querySelectorAll("i").forEach((i, k) => { i.dataset.x = list[k][1]; i.style.transform = `scaleX(${list[k][1]})`; });
    const [b1, b2, b3] = m.scores, g = $("#grid"), most = b1[2]; g.style.setProperty("--b", `"${A.short} goals"`); g.style.setProperty("--a", `"${H.short} goals"`);
    g.innerHTML = "<span></span>" + d3.range(6).map(j => `<span>${j}</span>`).join("") + d3.range(6).map(i => `<span>${i}</span>` + d3.range(6).map(j => `<div class="${i > j ? "h" : i === j ? "d" : "a"}${i === b1[0] && j === b1[1] ? " best" : ""}" style="--p:${(m.g[i][j] / most).toFixed(3)}">${m.g[i][j] < .005 ? "" : pct(m.g[i][j])}</div>`).join("")).join("");
    $("#t-score").textContent = `Likeliest: ${b1[0]}-${b1[1]} (${pct(b1[2], 1)}), then ${b2[0]}-${b2[1]} (${pct(b2[2], 1)}) and ${b3[0]}-${b3[1]} (${pct(b3[2], 1)}). Even the favourite score usually doesn't happen. Empty squares are below 0.5%. On average, ${H.short} score ${m.x.toFixed(1)} and ${A.short} ${m.y.toFixed(1)}.`;
    teams(H, A); men("h", h, m.x); men("a", a, m.y);
    window.shown = [H.name, A.name]; document.dispatchEvent(new Event("match"));
  }

  function teams(H, A) {
    const w = c => c.all[1] * 3 + c.all[2], n = c => c.all[0]; $("#t-teams").textContent = `${H.short} are ${ord(H.place)} with ${plural(w(H), "point")} from ${n(H)} matches. ${A.short} are ${ord(A.place)} with ${plural(w(A), "point")} from ${n(A)}. The league averages ${d.average.goals.toFixed(2)} goals a match.`;
    const rows = [["Points per match", w(H) / n(H), w(A) / n(A), 3, 2], ["Goals per match", H.all[4] / n(H), A.all[4] / n(A), 3, 2], ["Conceded per match", H.all[5] / n(H), A.all[5] / n(A), 3, 2], [`Points: ${H.short} at home, ${A.short} away`, (H.home[1] * 3 + H.home[2]) / H.home[0], (A.away[1] * 3 + A.away[2]) / A.away[0], 3, 2],
      ["First-half goals per match", H.first[0] / n(H), A.first[0] / n(A), 2, 2], ["Second-half goals per match", (H.all[4] - H.first[0]) / n(H), (A.all[4] - A.first[0]) / n(A), 2, 2], ["Ahead at half-time", H.first_result[0] / n(H), A.first_result[0] / n(A), 1], ["Kept a clean sheet", H.clean / n(H), A.clean / n(A), 1], ["Didn't score", H.blank / n(H), A.blank / n(A), 1], ["Both teams scored", H.both / n(H), A.both / n(A), 1], ["3 goals or more", H.over25 / n(H), A.over25 / n(A), 1]];
    slide($("#versus"), `<div class="v names"><strong>${H.short}</strong><span>This season</span><strong>${A.short}</strong></div>` + rows.map(([t, x, y, max, dp]) => `<div class="v"><b>${dp ? x.toFixed(dp) : pct(x)}</b><div><i class="h" data-x="${Math.min(1, x / max)}"></i></div><span>${t}</span><div><i class="a" data-x="${Math.min(1, y / max)}"></i></div><b>${dp ? y.toFixed(dp) : pct(y)}</b></div>`).join(""));
    [["h", H], ["a", A]].forEach(([k, c]) => {
      $(`#f-${k}`).textContent = `${c.short}: last six matches`; $(`#form-${k}`).innerHTML = c.last.slice().reverse().map(([when, o, atHome, f, g]) => { const r = f > g ? "W" : f === g ? "D" : "L"; return `<div class="g"><i class="${r}">${r}</i><span>${C[o].short} ${atHome ? "at home" : "away"}</span><b>${f}-${g}</b><small>${day(when, { day: "numeric", month: "short" })}</small></div>`; }).join("");
      $(`#w-${k}`).textContent = `${c.short}: when the goals come`; when($(`#when-${k}`), c, Math.max(...H.scored_at, ...H.conceded_at, ...A.scored_at, ...A.conceded_at));
    });
    const met = d.met[[h, a].sort((x, y) => x - y).join("-")]; let t = `<p>No Premier League meetings since 2005.</p>`;
    if (met) { const [n2, w1, dr, all] = met, low = Math.min(h, a), mine = h === low ? w1 : n2 - w1 - dr, his = n2 - mine - dr; t = all.slice().reverse().map(([when, x, f, g]) => { const y = x === h ? a : h; return `<div class="m"><span>${C[x].short}</span><b>${f}-${g}</b><span>${C[y].short}</span><small>${day(when, { month: "short", year: "numeric" })}</small></div>`; }).join("") + `<p>In ${plural(n2, "Premier League meeting")} since 2005: ${H.short} won ${mine}, ${A.short} won ${his}, and ${dr} ${dr === 1 ? "was" : "were"} drawn.</p>`; }
    $("#met").innerHTML = t;
  }
  const ord = n => n + (n > 10 && n < 14 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");

  function when(box, c, max) {
    const W = box.clientWidth || 480, T = 210, x = d3.scaleBand().domain(d3.range(6)).range([0, W]).paddingInner(.22), y = d3.scaleLinear([0, max], [T - 30, 16]), s = d3.select(box).html("").append("svg").attr("viewBox", `0 0 ${W} ${T}`).attr("role", "img").attr("aria-label", `${c.short}, goals in each 15 minutes. Scored ${c.scored_at.join(", ")}. Conceded ${c.conceded_at.join(", ")}.`), bw = x.bandwidth() / 2 - 1;
    s.append("line").attr("x2", W).attr("y1", T - 30).attr("y2", T - 30).attr("stroke", "var(--edge)");
    [[c.scored_at, "var(--text)", 0], [c.conceded_at, "#5d7a6b", bw + 2]].forEach(([v, fill, off]) => { s.append("g").selectAll("path").data(v).join("path").attr("fill", fill).attr("d", (n, i) => { const X = x(i) + off, Y = y(n), r = Math.min(4, T - 30 - Y); return n ? `M${X} ${T - 30}V${Y + r}q0 ${-r} ${r} ${-r}h${bw - 2 * r}q${r} 0 ${r} ${r}V${T - 30}z` : ""; }); s.append("g").selectAll("text").data(v).join("text").attr("class", "val").attr("text-anchor", "middle").attr("x", (n, i) => x(i) + off + bw / 2).attr("y", n => y(n) - 6).text(n => n || ""); });
    s.append("g").attr("class", "axis").selectAll("text").data(["1-15", "16-30", "31-45", "46-60", "61-75", "76-90"]).join("text").attr("text-anchor", "middle").attr("x", (_, i) => x(i) + x.bandwidth() / 2).attr("y", T - 10).text(t => t);
  }

  const usual = (c, p) => c.covered && p[4] / c.covered >= .35 ? 0 : 1, roleOf = (i, k) => roles[`${i}-${k}`] ?? usual(C[i], C[i].squad[k]);
  function men(side, i, x) {
    const c = C[i], box = $(`#men-${side}`); $(`#s-${side}`).textContent = c.short; const rows = c.squad.map((p, k) => { const r = roleOf(i, k), start = usual(c, p); return { p, k, r, chance: Engine.scores(c, p[2], x, FULL[r]), order: Engine.scores(c, p[2], x, FULL[start]) }; }).sort((q, w) => w.order - q.order), shown = more[i] ? rows : rows.slice(0, 8);
    slide(box, shown.map(({ p, k, r, chance }) => `<div class="man${r === 2 ? " out" : ""}"><p>${p[0]}<small>${plural(p[3], "goal")}, ${c.total ? plural(p[4], "match").replace("matchs", "matches") : `${plural(p[4], "start")}${p[5] ? `, ${plural(p[5], "sub")}` : ""}`}</small></p><button type="button" data-k="${k}" data-role="${r}" aria-label="${p[0]}: ${ROLE[r]}. Press to change">${ROLE[r]}</button><b>${r === 2 ? "–" : pct(chance)}</b><div><i style="background:var(--${side === "h" ? "home" : "away"})" data-x="${Math.min(1, chance / .7)}"></i></div></div>`).join("") + (rows.length > 8 ? `<button type="button" class="button quiet" data-more>${more[i] ? "Show fewer" : `Show all ${rows.length} players`}</button>` : ""));
    box.onclick = e => { const b = e.target.closest("button"); if (!b) return; if ("more" in b.dataset) more[i] = !more[i]; else roles[`${i}-${b.dataset.k}`] = (roleOf(i, +b.dataset.k) + 1) % 3; const k = b.dataset.k; men(side, i, x); (k ? box.querySelector(`[data-k="${k}"]`) : box.querySelector("[data-more]")).focus({ preventScroll: true }); };
  }

  // One made-up match, played with the same chances
  const poisson = l => { let k = 0, p = Math.random(); const stopAt = Math.exp(-l); while (p > stopAt) { k++; p *= Math.random(); } return k; };
  function stop() { run?.kill(); run = null; }
  $("#play").onclick = () => {
    stop(); $("#live").hidden = false; $("#play").textContent = "Play it again"; const goals = [], box = $("#l-goals"); box.innerHTML = "";
    [[h, m.x, "h"], [a, m.y, "a"]].forEach(([i, x, side]) => { const early = poisson(x * d.share), late = poisson(x * (1 - d.share)), squad = C[i].squad.map((p, k) => [p[0], p[2] * FULL[roleOf(i, k)]]), all = d3.sum(squad, p => p[1]); for (let n = 0; n < early + late; n++) { let u = Math.random() * all, who = squad[0]?.[0] || ""; for (const p of squad) if ((u -= p[1]) <= 0) { who = p[0]; break; } goals.push({ t: n < early ? 1 + Math.random() * 44 : 46 + Math.random() * 44, side, who }); } });
    goals.sort((x, y) => x.t - y.t); const clock = { t: 0 }, H = C[h], A = C[a]; let next = 0; const s = { h: 0, a: 0 }, score = () => $("#l-score").innerHTML = `<span class="h-ink">${H.short}</span> ${s.h}-${s.a} <span class="a-ink">${A.short}</span>`; score(); $("#l-say").textContent = "One made-up match. Press again and it can go differently.";
    const tick = () => { $("#l-min").textContent = Math.floor(clock.t) + "'"; $("#l-bar").style.transform = `scaleX(${clock.t / 90})`; while (next < goals.length && goals[next].t <= clock.t) { const g = goals[next++]; s[g.side]++; score(); const dot = document.createElement("div"); dot.className = "goal"; dot.style.cssText = `left:${Math.max(4, Math.min(96, g.t / .9))}%;background:var(--${g.side === "h" ? "home" : "away"})`; dot.innerHTML = `<span>${last(g.who)} ${Math.ceil(g.t)}'</span>`; box.append(dot); if (!reduced) gsap.from(dot, { scale: 3.4, opacity: 0, duration: .5, ease: "back.out(2)" }); } };
    const end = () => { const q = m.g[s.h]?.[s.a] ?? 0; $("#l-say").textContent = `It ended ${s.h}-${s.a}. That exact score has a ${pct(q, 1)} chance. This was one made-up match, so press again and it can go differently.`; };
    if (reduced) { clock.t = 90; tick(); end(); } else run = gsap.to(clock, { t: 90, duration: 7, ease: "none", onUpdate: tick, onComplete: () => { tick(); end(); } });
  };
  $("#save").onclick = async e => { const b = e.currentTarget; b.disabled = true; try { const best = i => C[i].squad.map((p, k) => [p[0], Engine.scores(C[i], p[2], i === h ? m.x : m.y, FULL[roleOf(i, k)])]).sort((x, y) => y[1] - x[1])[0]; await picture(d, m, C[h], C[a], best(h), best(a), three, d.next.find(f => f[1] === h && f[2] === a)?.[0]); } finally { b.disabled = false; } };

  function record() {
    const done = d.record.filter(r => r.real), win = r => r.real[0] > r.real[1] ? 0 : r.real[0] === r.real[1] ? 1 : 2, top = r => r.chance.indexOf(Math.max(...r.chance)), right = done.filter(r => top(r) === win(r)).length, exact = done.filter(r => r.score[0] === r.real.join("-")).length, short = n => C.find(c => c.name === n)?.short || n;
    $("#t-record").textContent = "Every prediction is saved before kick-off with the time it was made, and never changed afterwards. " + (done.length ? `So far: the right winner or draw in ${right} of ${done.length}, and the exact score in ${exact}.` : "The first ones are waiting for their results.");
    const days = d3.groups(d.record, r => r.date).reverse(); $("#past").innerHTML = days.map(([when, list]) => `<div class="said day"><strong>${day(when)}</strong><span></span><span>I said</span><span>What happened</span></div>` + list.map(r => { const v = three(r.chance); return `<div class="said"><strong>${short(r.home)} v ${short(r.away)}</strong><div>${bar(r.chance)}<small><span>${v[0]}</span><span>${v[1]} draw</span><span>${v[2]}</span></small></div><span>${r.score[0]} likeliest</span>${r.real ? `<span class="${top(r) === win(r) ? "yes" : "no"}">${r.real.join("-")}, ${top(r) === win(r) ? "right result" : "wrong result"}</span>` : "<span>Not played yet</span>"}</div>`; }).join("")).join("");
  }

  function trust() {
    const T = d.test, me = T.models.find(x => x.model === "Version 1"), base = T.models[0], cal = T.calibration, bin = cal.find(c => c[0] > .6 && c[0] < .7);
    $("#t-trust").textContent = `I tested it on ${T.test.toLocaleString("en-US")} matches since 2019, predicting each week from earlier matches only. It got ${pct(me.right)} of results right. Always picking the home side gets ${pct(base.right)}. When it said about ${pct(bin[0])}, it happened ${pct(bin[1])} of the time.`;
    const NAME = { "Same chances every match": "The same chances for every match", "Version 1": "This model", "Logistic regression, with version 1": "Machine learning: logistic regression", "Gradient boosting, with version 1": "Machine learning: gradient boosting" }, rows = T.models.filter(x => NAME[x.model]).sort((x, y) => x.log_loss - y.log_loss), max = base.log_loss;
    $("#versions").innerHTML = rows.map(r => `<div class="ver${r.model === "Version 1" ? " me" : ""}"><span>${NAME[r.model]}</span><div><i style="transform:scaleX(${r.log_loss / max})"></i></div><b>${r.log_loss.toFixed(3)}</b></div>`).join("");
    $("#t-ml").textContent = "The score is log loss, which punishes being sure and wrong. I gave the machine learning models form, Elo ratings, rest days and this model's own answers. They still didn't beat it, so I kept the simpler one.";
    const S = T.scorers; $("#t-scorers").textContent = `Scorers were tested too. Using only what was known on 7 November, I estimated goals for the ${S.players} players who played after that, given how much each one played. It expected ${Math.round(d3.sum(S.groups, g => g.said))} goals and there were ${S.goals}. It was closer than using position alone, and much closer than using only a player's own goals so far.`;
    const box = $("#cal"), W = box.clientWidth, T2 = 380, x = d3.scaleLinear([0, 1], [44, W - 12]), y = d3.scaleLinear([0, 1], [T2 - 46, 12]), s = d3.select(box).html("").append("svg").attr("viewBox", `0 0 ${W} ${T2}`).attr("role", "img").attr("aria-label", "Dots close to the diagonal line mean the chances can be trusted. " + cal.map(c => `Said ${pct(c[0])}, happened ${pct(c[1])}`).join(". ")), ax = s.append("g").attr("class", "axis");
    [0, .25, .5, .75, 1].forEach(t => { ax.append("line").attr("x1", x(0)).attr("x2", x(1)).attr("y1", y(t)).attr("y2", y(t)); ax.append("text").attr("x", 36).attr("y", y(t) + 5).attr("text-anchor", "end").text(pct(t)); ax.append("text").attr("x", x(t)).attr("y", T2 - 24).attr("text-anchor", t === 1 ? "end" : "middle").text(pct(t)); });
    ax.append("text").attr("x", x(0)).attr("y", T2 - 3).text("The chance it gave"); ax.append("text").attr("x", x(0) + 8).attr("y", 26).text("How often it happened");
    s.append("line").attr("x1", x(0)).attr("y1", y(0)).attr("x2", x(1)).attr("y2", y(1)).attr("stroke", "#46604f").attr("stroke-dasharray", "4 5"); s.append("text").attr("class", "val").attr("x", x(.3)).attr("y", y(.3) + 44).text("Perfect is on the line");
    s.selectAll("circle").data(cal.filter(c => c[2] >= 50)).join("circle").attr("cx", c => x(c[0])).attr("cy", c => y(c[1])).attr("r", 8).attr("fill", "#0f7a4c").attr("stroke", "#eef3e6").attr("stroke-width", 2).each(function (c) { point(this, () => `<b>Said ${pct(c[0])}, happened ${pct(c[1])}</b>${c[2].toLocaleString("en-US")} predictions`); });
  }
  $("#t-share").textContent = `${pct(d.share)} of goals come before half-time, so each half gets its share of the expected goals.`;
  $("#t-made").textContent = `Results up to ${day(d.data_to, { day: "numeric", month: "long", year: "numeric" })}. The model learns from both of England's top two divisions.`;
  show(); record(); trust(); new IntersectionObserver(e => $(".top").classList.toggle("on", !e[0].isIntersecting)).observe($(".hero"));
  let w = innerWidth, timer; addEventListener("resize", () => { if (innerWidth === w) return; w = innerWidth; clearTimeout(timer); timer = setTimeout(() => { teams(C[h], C[a]); trust(); }, 150); });
  if (!reduced) gsap.from(".intro > *", { y: 22, opacity: 0, duration: .8, stagger: .08, ease: "power3.out", clearProps: "all" });
}).catch(e => { console.error(e); $(".lead").textContent = "The data didn't load. Please refresh the page."; });
