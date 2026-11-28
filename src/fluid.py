"""Small 2D particle liquid (double-density relaxation, Clavet et al. 2005) plus a
metaball renderer that turns particles into a glossy liquid surface for cairo."""
import math

import cairo
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

W, H = 1080, 1920


class Fluid:
    def __init__(self, h=22.0, rho0=5.0, k=0.02, k_near=0.08, gravity=1900.0,
                 visc_sigma=0.0, visc_beta=0.02, max_n=4000):
        self.h = h
        self.rho0 = rho0
        self.k = k
        self.k_near = k_near
        self.g = gravity
        self.sigma = visc_sigma
        self.beta = visc_beta
        self.x = np.zeros((0, 2))
        self.v = np.zeros((0, 2))
        self.col = np.zeros((0, 3))
        self.tag = np.zeros(0, dtype=int)
        self.segs = np.zeros((0, 5))     # x1,y1,x2,y2,radius
        self.max_n = max_n
        self.circles = []                # [cx, cy, r] moving colliders
        self.ab = np.zeros((0, 3))       # pigment absorbance (for subtractive colour mixing)
        self.mix = 0.0                   # colour diffusion rate (0 = off)

    def _append(self, p, vel, color, tag):
        n = len(p)
        self.x = np.vstack([self.x, p])
        self.v = np.vstack([self.v, vel])
        self.col = np.vstack([self.col, np.tile(color, (n, 1))])
        ab = -np.log(np.clip(np.asarray(color, dtype=float), 0.03, 1.0))
        self.ab = np.vstack([self.ab, np.tile(ab, (n, 1))])
        self.tag = np.concatenate([self.tag, np.full(n, tag)])

    def fill_points(self, pts, color=(0.2, 0.6, 1.0), tag=0):
        pts = np.asarray(pts, dtype=float)
        self._append(pts, np.zeros_like(pts), color, tag)

    def remove_wall(self, idx):
        self.segs[idx] = [-5000, -5000, -5000, -5000, 1]

    # ------------------------------------------------------------ setup
    def add_wall(self, x1, y1, x2, y2, r=6):
        self.segs = np.vstack([self.segs, [x1, y1, x2, y2, r]])

    def add_poly(self, pts, r=6, closed=False):
        for a, b in zip(pts, pts[1:] + (pts[:1] if closed else [])):
            self.add_wall(*a, *b, r=r)

    def emit(self, x, y, vx, vy, n, spread=8, color=(0.2, 0.6, 1.0), tag=0, rng=None,
             spacing=9.0):
        """Emit up to n particles as a jittered lattice across [x-spread, x+spread]."""
        if len(self.x) >= self.max_n:
            return
        rng = rng or np.random
        cols = max(1, int(2 * spread / spacing) + 1)
        rows = max(1, int(math.ceil(n / cols)))
        xs, ys = np.meshgrid(np.linspace(x - spread, x + spread, cols),
                             y - np.arange(rows) * spacing)
        p = np.column_stack([xs.ravel(), ys.ravel()])[:n]
        n = min(len(p), self.max_n - len(self.x))
        p = p[:n] + rng.uniform(-1, 1, (n, 2))
        vel = np.column_stack([np.full(n, vx), np.full(n, vy)]) + rng.uniform(-10, 10, (n, 2))
        self._append(p, vel, color, tag)

    # ------------------------------------------------------------ physics
    def step(self, dt):
        if len(self.x) == 0:
            return
        x, v = self.x, self.v
        v[:, 1] += self.g * dt
        h = self.h
        tree = cKDTree(x)
        pairs = tree.query_pairs(h, output_type="ndarray")
        if len(pairs):
            i, j = pairs[:, 0], pairs[:, 1]
            d = x[j] - x[i]
            r = np.sqrt((d ** 2).sum(1)) + 1e-6
            n = d / r[:, None]
            q = 1 - r / h
            # viscosity impulses
            u = ((v[i] - v[j]) * n).sum(1)
            if self.mix > 0:
                dc = (self.ab[j] - self.ab[i]) * (self.mix * q)[:, None]
                np.add.at(self.ab, i, dc)
                np.add.at(self.ab, j, -dc)
                self.col = np.exp(-self.ab)
            m = u > 0
            if m.any():
                I = (dt * q[m] * (self.sigma * u[m] + self.beta * u[m] ** 2))[:, None] * n[m] * 0.5
                np.add.at(v, i[m], -I)
                np.add.at(v, j[m], I)
        prev = x.copy()
        x += v * dt
        if len(pairs):
            d = x[j] - x[i]
            r = np.sqrt((d ** 2).sum(1)) + 1e-6
            n = d / r[:, None]
            q = np.clip(1 - r / h, 0, None)
            N = len(x)
            rho = np.bincount(i, q ** 2, N) + np.bincount(j, q ** 2, N)
            rhon = np.bincount(i, q ** 3, N) + np.bincount(j, q ** 3, N)
            P = self.k * (rho - self.rho0)
            Pn = self.k_near * rhon
            D = ((P[i] + P[j]) * 0.5 * q + (Pn[i] + Pn[j]) * 0.5 * q ** 2)[:, None] * n
            D *= h * 0.5
            Dm = np.sqrt((D ** 2).sum(1)) + 1e-9
            cap = h * 0.08
            D *= np.minimum(1, cap / Dm)[:, None]
            np.add.at(x, i, -D)
            np.add.at(x, j, D)
        self._collide(x)
        self.v = (x - prev) / dt
        # clamp crazy speeds
        sp = np.sqrt((self.v ** 2).sum(1))
        big = sp > 3000
        if big.any():
            self.v[big] *= (3000 / sp[big])[:, None]
        # cull particles far off-screen
        keep = (x[:, 1] < H + 200) & (x[:, 0] > -200) & (x[:, 0] < W + 200)
        if not keep.all():
            self.x, self.v, self.col, self.tag = x[keep], self.v[keep], self.col[keep], self.tag[keep]
            self.ab = self.ab[keep]

    def _collide(self, x):
        pr = 4.0  # particle radius
        for cx, cy, r in self.circles:
            dx = x[:, 0] - cx
            dy = x[:, 1] - cy
            dist = np.sqrt(dx * dx + dy * dy) + 1e-9
            m = dist < r + pr
            if m.any():
                push = np.minimum(r + pr - dist[m], 6.0)
                x[m, 0] += dx[m] / dist[m] * push
                x[m, 1] += dy[m] / dist[m] * push
        for x1, y1, x2, y2, r in self.segs:
            ax, ay = x2 - x1, y2 - y1
            L2 = ax * ax + ay * ay + 1e-9
            t = np.clip(((x[:, 0] - x1) * ax + (x[:, 1] - y1) * ay) / L2, 0, 1)
            cx = x1 + t * ax
            cy = y1 + t * ay
            dx = x[:, 0] - cx
            dy = x[:, 1] - cy
            dist = np.sqrt(dx * dx + dy * dy) + 1e-9
            m = dist < r + pr
            if m.any():
                push = (r + pr - dist[m])
                x[m, 0] += dx[m] / dist[m] * push
                x[m, 1] += dy[m] / dist[m] * push


# ---------------------------------------------------------------- rendering
SCALE = 3                      # render liquid field at 1/3 resolution
GW, GH = W // SCALE, H // SCALE


def liquid_surface(fl, sigma=2.4, thresh=0.55, gloss=True):
    """Return a cairo ImageSurface (GW x GH) with the liquid drawn as metaballs."""
    if len(fl.x) == 0:
        return None
    gx = np.clip((fl.x[:, 0] / SCALE).astype(int), 0, GW - 1)
    gy = np.clip((fl.x[:, 1] / SCALE).astype(int), 0, GH - 1)
    idx = gy * GW + gx
    dens = np.bincount(idx, minlength=GW * GH).astype(np.float32).reshape(GH, GW)
    cols = [np.bincount(idx, fl.col[:, c], GW * GH).astype(np.float32).reshape(GH, GW)
            for c in range(3)]
    dens_b = ndimage.gaussian_filter(dens, sigma)
    cols_b = [ndimage.gaussian_filter(c, sigma * 2.2) for c in cols]
    dens_c = ndimage.gaussian_filter(dens, sigma * 2.2)
    f = dens_b * (9.0 / SCALE) ** 2          # ~1.0 inside resting liquid
    a = np.clip((f - thresh * 0.45) / (thresh * 0.6), 0, 1)
    a = a * a * (3 - 2 * a)
    rgb = np.stack([c / (dens_c + 1e-6) for c in cols_b], -1)
    rgb = np.clip(rgb, 0, 1)
    if gloss:
        # light from top-left: brighten where the field rises toward the light
        gyy, gxx = np.gradient(dens_b)
        light = np.clip(-(gyy * 0.8 + gxx * 0.6) * (9.0 / SCALE) ** 2 * 1.5, 0, 1)[..., None]
        edge = np.clip(1 - np.abs(a - 0.5) * 2, 0, 1)[..., None]
        rgb = rgb * (0.8 + 0.2 * np.clip(f / 1.5, 0, 1))[..., None]
        rgb = np.clip(rgb + light * 0.55 + edge * 0.08, 0, 1)
    out = np.zeros((GH, GW, 4), dtype=np.uint8)
    out[..., 0] = (rgb[..., 2] * a * 255).astype(np.uint8)
    out[..., 1] = (rgb[..., 1] * a * 255).astype(np.uint8)
    out[..., 2] = (rgb[..., 0] * a * 255).astype(np.uint8)
    out[..., 3] = (a * 255).astype(np.uint8)
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, GW)
    assert stride == GW * 4
    surf = cairo.ImageSurface.create_for_data(memoryview(out).cast("B"), cairo.FORMAT_ARGB32, GW, GH)
    return surf, out


def draw_liquid(c, fl, **kw):
    res = liquid_surface(fl, **kw)
    if res is None:
        return
    s, _buf = res
    c.save()
    c.scale(SCALE, SCALE)
    c.set_source_surface(s, 0, 0)
    c.get_source().set_filter(cairo.FILTER_BILINEAR)
    c.paint()
    c.restore()


def draw_walls(c, fl, rgb=(0.9, 0.92, 1.0), alpha=0.9, extra=0):
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for x1, y1, x2, y2, r in fl.segs:
        c.set_source_rgba(*rgb, alpha)
        c.set_line_width(2 * r + extra)
        c.move_to(x1, y1)
        c.line_to(x2, y2)
        c.stroke()
