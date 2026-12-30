// The page's maths against Python, for all 380 possible matches
const fs = require("fs"), E = require("../site/engine.js"), d = JSON.parse(fs.readFileSync("site/data/site.json")), all = JSON.parse(fs.readFileSync("data/processed/check.json")); let worst = 0;
for (const c of all) { const m = E.match(d, c.h, c.a); for (const k of ["result", "first", "second", "more", "over15", "over25", "over35", "both", "clean_home", "clean_away"]) [m[k]].flat().forEach((v, i) => worst = Math.max(worst, Math.abs(v - c[k][i]))); worst = Math.max(worst, Math.abs(m.x - c.x[0]), Math.abs(m.y - c.x[1])); }
console.log(all.length, "matches, biggest difference", worst.toFixed(6)); if (worst > .001) process.exit(1);
