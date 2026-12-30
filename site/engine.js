// The same maths as src/model.py and src/evaluate.py, so the page can predict any match by itself.
const Engine = (() => {
  const N = 11;
  const poisson = l => { const p = [Math.exp(-l)]; for (let k = 1; k < N; k++) p.push(p[k - 1] * l / k); return p; };
  // Chance of every score. rho moves a little weight between 0-0, 1-0, 0-1 and 1-1, which the simple formula gets slightly wrong.
  function grid(h, a, rho) {
    const p = poisson(h), q = poisson(a), g = p.map(x => q.map(y => x * y)); let all = 0;
    g[0][0] *= 1 - h * a * rho; g[0][1] *= 1 + h * rho; g[1][0] *= 1 + a * rho; g[1][1] *= 1 - rho;
    for (const r of g) for (const x of r) all += x;
    return g.map(r => r.map(x => x / all));
  }
  const add = (g, when) => { let s = 0; for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) if (when(i, j)) s += g[i][j]; return s; };
  const outcome = g => [add(g, (i, j) => i > j), add(g, (i, j) => i === j), add(g, (i, j) => i < j)];
  const expected = (d, h, a) => { const H = d.clubs[h], A = d.clubs[a]; return [Math.exp(d.base[0] + d.base[1] + H.attack - A.defence), Math.exp(d.base[0] + A.attack - H.defence)]; };
  function match(d, h, a) {
    const [x, y] = expected(d, h, a), s = d.share, r = d.rho, g = grid(x, y, r), t = x + y, any = 1 - Math.exp(-t);
    const scores = []; g.forEach((row, i) => row.forEach((p, j) => scores.push([i, j, p]))); scores.sort((p, q) => q[2] - p[2]);
    return { x, y, g, scores, call: [x, y].map(v => Math.floor(v + .5)), result: outcome(g), first: outcome(grid(x * s, y * s, 0)), second: outcome(grid(x * (1 - s), y * (1 - s), 0)), more: outcome(grid(t * s, t * (1 - s), 0)),
      over15: add(g, (i, j) => i + j > 1), over25: add(g, (i, j) => i + j > 2), over35: add(g, (i, j) => i + j > 3), both: add(g, (i, j) => i && j), clean_home: add(g, (i, j) => !j), clean_away: add(g, (i, j) => !i),
      opener: [x / t * any, y / t * any], early: 1 - Math.exp(-t * s) };
  }
  // Chance a player scores. full: how much of the match he plays. The stronger the chance of goals in this match, the higher.
  const scores = (club, rate, x, full) => 1 - Math.exp(-rate * full * x / club.usual);
  return { match, scores, expected };
})();
if (typeof module !== "undefined") module.exports = Engine;
