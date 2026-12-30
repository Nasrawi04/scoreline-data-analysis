"""Draws the logo: a real football (a truncated icosahedron, turned a little) inside a ring of chances. Run: python src/logo.py [file for the big icon.svg]"""
import itertools, sys
from pathlib import Path
import numpy as np

BALL, RING, C = 152, 206, 256          # radius of the ball, radius of the ring, the middle
SHARES = [("#ffffff", 55), ("#7fb6ff", 20), ("#ffc62e", 25)]   # home win, draw, away win: they add up to 100

def ball(turn=(-.36, .3, .1)):
    """The 12 pentagons and the seams between hexagons, on a sphere, seen from the front."""
    g = (1 + 5 ** .5) / 2; ico = np.array([p for a, b in itertools.product((1, -1), repeat=2) for p in ((0, a, b * g), (a, b * g, 0), (b * g, 0, a))], float)
    a, b, c = turn; X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]); Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    top = ico[0] / np.linalg.norm(ico[0]); side = np.cross([1, 0, 0], top); side /= np.linalg.norm(side); ico = ico @ np.array([np.cross(side, top), side, top]).T @ (Z @ Y @ X).T   # one pentagon faces us, then a small turn
    near = [[j for j in range(12) if j != i and np.linalg.norm(ico[i] - ico[j]) < 2.1] for i in range(12)]; unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
    arc = lambda p, q: unit(np.linspace(p, q, 9)); corner = lambda i, j: (2 * ico[i] + ico[j]) / 3; pent, seams = [], []
    for i in range(12):
        n = unit(ico[i]); u = unit(np.cross(n, [.3, .9, .2])); v = np.cross(n, u); ring = sorted(near[i], key=lambda j: np.arctan2(ico[j] @ v, ico[j] @ u)); pts = np.vstack([arc(corner(i, p), corner(i, q))[:-1] for p, q in zip(ring, ring[1:] + ring[:1])])
        if (pts[:, 2] > 0).any(): pts[pts[:, 2] < 0, :2] = unit(pts[pts[:, 2] < 0, :2]) * 1.04; pent.append(pts)
        for j in near[i]:
            line = arc(corner(i, j), corner(j, i))
            if i < j and (line[:, 2] > 0).sum() > 1: seams.append(line[line[:, 2] > 0])
    return pent, seams

def path(p, close=False): return "M" + "L".join(f"{C + x * BALL:.1f} {C - y * BALL:.1f}" for x, y, _ in p) + ("Z" if close else "")

def ring(gap=7.6, r=RING, w=46, numbers=True):
    out, at = [], -90 - SHARES[0][1] * 1.8     # the biggest share sits at the top
    for color, share in SHARES:
        a, b = np.radians(at + gap), np.radians(at + share * 3.6 - gap); at += share * 3.6
        mid, half = (a + b) / 2, (b - a) / 2; low = np.sin(mid) > 0; q, e = (mid + half, mid - half) if low else (mid - half, mid + half); rr = r + 11.5 if low else r - 11.5; k = len(out)
        text = f'<path id="t{k}" d="M{C + rr * np.cos(q):.1f} {C + rr * np.sin(q):.1f}A{rr} {rr} 0 {int(b - a > np.pi)} {int(not low)} {C + rr * np.cos(e):.1f} {C + rr * np.sin(e):.1f}" stroke="none"/><text fill="#05225c" stroke="none" font-family="Helvetica Neue,Arial,sans-serif" font-weight="800" font-size="33" text-anchor="middle"><textPath href="#t{k}" startOffset="50%">{share}%</textPath></text>' if numbers else ""
        out.append(f'<path d="M{C + r * np.cos(a):.1f} {C + r * np.sin(a):.1f}A{r} {r} 0 {int(b - a > np.pi)} 1 {C + r * np.cos(b):.1f} {C + r * np.sin(b):.1f}" stroke="{color}" stroke-width="{w}"/>' + text)
    return "".join(out)

def svg(numbers):
    pent, seams = ball()
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs>
<radialGradient id="bg" cx=".5" cy=".38" r=".8"><stop offset="0" stop-color="#1a63d8"/><stop offset=".55" stop-color="#0a3f9e"/><stop offset="1" stop-color="#041d52"/></radialGradient>
<radialGradient id="ball" cx=".36" cy=".28" r=".85"><stop offset="0" stop-color="#fff"/><stop offset=".55" stop-color="#eaf1fc"/><stop offset="1" stop-color="#9db7de"/></radialGradient>
<radialGradient id="dark" gradientUnits="userSpaceOnUse" cx="205" cy="190" r="230"><stop offset="0" stop-color="#1450b4"/><stop offset="1" stop-color="#03163f"/></radialGradient></defs>
<rect width="512" height="512" fill="url(#bg)"/><g fill="none" stroke-linecap="round">{ring(numbers=numbers) if numbers else ring(6, RING, 34, False)}</g>
<clipPath id="in"><circle cx="256" cy="256" r="{BALL}"/></clipPath><g clip-path="url(#in)"><circle cx="256" cy="256" r="{BALL}" fill="url(#ball)"/><path d="{"".join(path(p) for p in seams)}" fill="none" stroke="#0a2c70" stroke-width="7" stroke-linecap="round"/><path d="{"".join(path(p, True) for p in pent)}" fill="url(#dark)" stroke="#0a2c70" stroke-width="4" stroke-linejoin="round"/></g></svg>'''

if __name__ == "__main__":
    site = Path(__file__).resolve().parents[1] / "site"; (site / "favicon.svg").write_text(svg(False)); pent, seams = ball()     # small: no numbers
    (site / "ball.js").write_text("// The logo's football, as shapes for the shared picture. Made by src/logo.py\n" + f'const BALL = {{ r: {BALL}, c: {C}, seams: "{"".join(path(p) for p in seams)}", pent: "{"".join(path(p, True) for p in pent)}" }};\n')
    if len(sys.argv) > 1: Path(sys.argv[1]).write_text(svg(True))     # big: with the percentages, for the app icon
