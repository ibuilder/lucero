"""Ground, roads, yards, planting and energy. The ground is a made-up hillside until a survey exists: about 3% up from the entrance."""
import math, numpy as np
from .geo import *
from .program import *
CELL = 4.0
def natural(x, y): return 26 + .026*y + .6*np.sin(x/58.) + .4*np.cos(y/45. + x/80.) + 2.2*np.maximum(0, (y-235)/65.)**2
class Ground:
    def __init__(s, size, pads, nat=natural, x0=0, y0=0, basins=()):
        """pads: [cx, cy, half w, half d, turn, level]; vertices near a pad take its level, then blend out over 12 m."""
        s.x0, s.y0 = x0, y0; s.nx, s.ny = int(size[0]/CELL)+1, int(size[1]/CELL)+1; X, Y = np.meshgrid(x0+np.arange(s.nx)*CELL, y0+np.arange(s.ny)*CELL, indexing="ij"); Z = nat(X, Y).astype(float); W = np.zeros_like(Z); A = np.zeros_like(Z)
        for cx, cy, hw, hd, t, lv in pads:
            c, q = math.cos(math.radians(t)), math.sin(math.radians(t)); u, v = (X-cx)*c+(Y-cy)*q, -(X-cx)*q+(Y-cy)*c
            d = np.hypot(np.maximum(np.abs(u)-hw, 0), np.maximum(np.abs(v)-hd, 0)); w = np.clip(1-(d-6)/12, 0, 1); w = w*w*(3-2*w); w = np.where(d <= 6, 1e3, w); A += w*lv; W += w
        s.Z = np.where(W > 1, A/np.maximum(W, 1e-9), A + (1-np.minimum(W, 1))*Z); s.X, s.Y = X, Y
        for cx, cy, a, b, d in basins: s.Z -= d*np.clip(1-((X-cx)/a)**2-((Y-cy)/b)**2, 0, 1)**.7
    def at(s, x, y):
        u, v = np.clip((np.asarray(x, float)-s.x0)/CELL, 0, s.nx-1.001), np.clip((np.asarray(y, float)-s.y0)/CELL, 0, s.ny-1.001); i, j = u.astype(int), v.astype(int); f, g = u-i, v-j; Z = s.Z
        return np.where(f >= g, Z[i, j]+(Z[i+1, j]-Z[i, j])*f+(Z[i+1, j+1]-Z[i+1, j])*g, Z[i, j]+(Z[i, j+1]-Z[i, j])*g+(Z[i+1, j+1]-Z[i, j+1])*f)
    def mesh(s, skirt=6.0):
        n = s.nx*s.ny; V = np.c_[s.X.ravel(), s.Y.ravel(), s.Z.ravel()]; id_ = np.arange(n).reshape(s.nx, s.ny); a, b, c, d = id_[:-1, :-1].ravel(), id_[1:, :-1].ravel(), id_[1:, 1:].ravel(), id_[:-1, 1:].ravel()
        F = np.r_[np.c_[a, b, c], np.c_[a, c, d]]; rim = list(id_[:, 0]) + list(id_[-1, 1:]) + list(id_[-2::-1, -1]) + list(id_[0, -2:0:-1]); zb = s.Z.min()-skirt; m = len(rim)
        V = np.r_[V, np.c_[V[rim][:, :2], np.full(m, zb)]]; r = np.array(rim); r2 = np.roll(r, -1); q = n+np.arange(m); q2 = np.roll(q, -1); F = np.r_[F, np.c_[r, q, r2], np.c_[r2, q, q2]]; return ("mesh", V, F, False)
def resample(P, step):
    P = np.array(P, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(2, int(d[-1]/step)+1); t = np.linspace(0, d[-1], n); return np.c_[np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])]
def strip(g, P, w, up=.12, step=2.0):
    Q = resample(P, step); t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; m = max(3, int(w/2)+1); L = [Q + n*w*(i/(m-1)-.5) for i in range(m)]
    V = np.concatenate([np.c_[l, g.at(l[:, 0], l[:, 1])+up] for l in L]); k = len(Q); F = [(i*k+j, i*k+j+1, (i+1)*k+j+1) for i in range(m-1) for j in range(k-1)] + [(i*k+j, (i+1)*k+j+1, (i+1)*k+j) for i in range(m-1) for j in range(k-1)]
    return ("mesh", V, np.array(F)[:, ::-1], False)
def patch(g, P, up=.08, h=2.0):
    """Ground cover inside a polygon, draped over the ground."""
    from shapely.geometry import Polygon; import shapely, mapbox_earcut as ec
    P = Polygon(P); x0, y0, x1, y1 = P.bounds; V, F = [], []
    for i in range(int(x0//h), int(x1//h)+1):
        for j in range(int(y0//h), int(y1//h)+1):
            c = P.intersection(shapely.box(i*h, j*h, (i+1)*h, (j+1)*h))
            for q in getattr(c, "geoms", [c]):
                if q.geom_type != "Polygon" or q.area < 1e-3: continue
                r = np.array(q.exterior.coords[:-1]); r = r if q.exterior.is_ccw else r[::-1]; T = ec.triangulate_float64(r, np.array([len(r)], np.uint32)).reshape(-1, 3); n = sum(map(len, V)); V.append(np.c_[r, g.at(r[:, 0], r[:, 1])+up])
                for t in T: a, b, d = r[t]; F.append((t if (b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]) > 0 else t[::-1])+n)
    return ("mesh", np.concatenate(V), np.array(F), False)
def ellipse(cx, cy, a, b, turn=0, n=40):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); return [(cx+a*math.cos(t)*c-b*math.sin(t)*s, cy+a*math.cos(t)*s+b*math.sin(t)*c) for t in np.linspace(0, 2*math.pi, n, endpoint=False)]
def rect(cx, cy, w, d, turn=0):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); return [(cx+u*c-v*s, cy+u*s+v*c) for u, v in ((-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2))]
def fence(k, g, P, name, h=1.8, closed=True, step=3.0):
    P = list(P) + ([P[0]] if closed else []); posts, rails = [], []; Q = [resample((a, b), step) for a, b in zip(P, P[1:])]; Q = np.concatenate([q[:-1] for q in Q] + [Q[-1][-1:]]); z = g.at(Q[:, 0], Q[:, 1]); mesh = []
    for (x, y), a in zip(Q[:-1] if closed else Q, z): posts.append(k.tube((x, y, a-.3), (x, y, a+h), .035))
    for i in range(len(Q)-1):
        for u in ((h-.03, h*.5, .12)): rails.append(k.tube((*Q[i], z[i]+u), (*Q[i+1], z[i+1]+u), .018))
    k.add("IfcRailing", name, posts + rails, "fpost", predef="GUARDRAIL")
def palm(x, y, z, rng):
    h = rng.uniform(6, 10); lean = rng.uniform(-.8, .8, 2); P = [(x+lean[0]*t*t, y+lean[1]*t*t, z-.2+h*t) for t in np.linspace(0, 1, 5)]; V, F = [], []
    for i, p in enumerate(P): r = .2-.07*i/4; V += [(p[0]+r*math.cos(a), p[1]+r*math.sin(a), p[2]) for a in np.arange(6)*math.pi/3]
    for i in range(4): F += [(i*6+j, i*6+(j+1)%6, i*6+6+(j+1)%6) for j in range(6)] + [(i*6+j, i*6+6+(j+1)%6, i*6+6+j) for j in range(6)]
    trunk = ("mesh", np.array(V), np.array(F), False); top = np.array(P[-1]); V, F = [], []; n = 11
    for i in range(n):
        a = 2*math.pi*i/n + rng.uniform(-.15, .15); L = rng.uniform(2.6, 3.3); d = np.array((math.cos(a), math.sin(a), 0)); s = np.array((-d[1], d[0], 0)); b = len(V); up = rng.uniform(.3, .9)
        for t, w, hz in ((0, .08, 0), (.35, .42, up), (.7, .36, up*.6), (1, .03, -.9)): c = top + d*L*t + np.array((0, 0, hz)); V += [c-s*w+np.array((0, 0, -.18*w/.42)), c, c+s*w+np.array((0, 0, -.18*w/.42))]
        for j in range(3):
            for q in (0, 1): u = b+j*3+q; F += [(u, u+3, u+4), (u, u+4, u+1)]
    return trunk, ("mesh", np.array(V), np.array(F), False)
def tree(x, y, z, rng):
    h = rng.uniform(2.2, 3.4); r = rng.uniform(1.8, 3.0); t = unman(manifold3d.Manifold.cylinder(h+.6, .22, .14, 6).translate((x, y, z-.2)))
    M = manifold3d.Manifold.batch_boolean([ball((x+rng.uniform(-.9, .9), y+rng.uniform(-.9, .9), z+h+rng.uniform(0, 1.3)), r*rng.uniform(.6, 1), 8, .75) for _ in range(3)], manifold3d.OpType.Add); return t, unman(M)
def person(x, y, z, turn=0): S = manifold3d.Manifold; return unman(S.batch_boolean([S.cylinder(.85, .1, .13, 8), S.cylinder(.62, .16, .2, 8).translate((0, 0, .82)), ball((0, 0, 1.6), .12, 8), S.cylinder(.1, .06, .06, 6).translate((0, 0, 1.42))], manifold3d.OpType.Add).translate((x, y, z)))
def vehicle(k, x, y, z, turn, L=4.6, w=1.85, h=1.5, name="Car", color="d9dde0"):
    S = manifold3d.Manifold; van = h > 1.8; body = S.cube((L, w, h*.55), False).translate((-L/2, -w/2, .3)); cab = S.cube((L*(.82 if van else .55), w*.9, h*.5), False).translate((-L*(.5 if van else .3), -w*.45, .3+h*.5))
    M = S.batch_boolean([body, cab] + [S.cylinder(w+.06, .33, .33, 10).rotate((90, 0, 0)).translate((q*L*.31, w/2+.03, .33)) for q in (-1, 1)], manifold3d.OpType.Add).rotate((0, 0, turn)).translate((x, y, z)); k.add("IfcBuildingElementProxy", name, unman(M), "trailer", color)
def canopy(k, g, cx, cy, L=30, w=5.6, turn=0, name="Solar parking canopy"):
    z = float(g.at(cx, cy)); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); T = lambda u, v: (cx+u*c-v*s, cy+u*s+v*c); n = int(L//1.15)*2; posts = []
    for u in np.linspace(-L/2+2, L/2-2, 5): p = T(u, 0); posts.append(k.tube((*p, float(g.at(*p))-.6), (*p, z+3.0), .11)); a, b = T(u, -w/2+.4), T(u, w/2-.4); posts.append(k.tube((*a, z+2.75), (*b, z+3.25), .08))
    k.add("IfcColumn", name + " frame", posts, "canopy"); o = T(-L/2, 0); ax = np.array((c, s, 0)); d = ax; X = (-s, c, .09)
    k.add("IfcSolarDevice", name, k.ext(k.prof([(-w/2, 0), (w/2, 0), (w/2, .06), (-w/2, .06)]), (*o, z+3.1), d, L, X), "solar", predef="SOLARPANEL", Panels=n, kWp=round(n*.45, 1)); return n
def tank(k, x, y, z, r=2.2, h=3.6, name="Rainwater tank"): k.add("IfcTank", name, k.ext(k.circ(r), (x, y, z-.1), (0, 0, 1), h), "tank", Volume_m3=round(math.pi*r*r*h*.95, 0))
