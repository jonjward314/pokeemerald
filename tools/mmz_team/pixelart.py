"""Small procedural pixel-art kit for 64x64 Gen 3 style battle sprites.

Shapes (ellipses, tapered capsules, polygons) are drawn in source space and
shaded with a fake light from the upper left into 3-tone material ramps.
A finishing pass outlines the silhouette and marks the edges where a shape
sits in front of a different material, the way hand-drawn sprites do.

The palette is always laid out as:
  0 background (transparent), 1 outline, 2-4 / 5-7 / 8-10 / 11-13 four
  material ramps (dark, mid, light), 14 white highlight, 15 accent.
"""
import math
import numpy as np

W = H = 64
OUT, WHITE, ACCENT = 1, 14, 15
MATS = {'A': [2, 3, 4], 'B': [5, 6, 7], 'C': [8, 9, 10], 'D': [11, 12, 13]}
L = np.array([-0.5, -0.62, 0.6]); L /= np.linalg.norm(L)
HV = L + np.array([0, 0, 1.0]); HV /= np.linalg.norm(HV)


def seg_dist(px, py, ax, ay, bx, by):
    """Distance from points to segment ab, and the projection parameter."""
    dx, dy = bx - ax, by - ay
    ll = dx * dx + dy * dy or 1e-9
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / ll, 0, 1)
    qx, qy = ax + t * dx, ay + t * dy
    return np.hypot(px - qx, py - qy), t, qx, qy


class Canvas:
    """mirror/scale/offset map source coordinates onto the 64x64 output
    (used to turn a front view into the larger, mirrored back view)."""

    def __init__(self, scale=1.0, ox=0.0, oy=0.0, mirror=False):
        self.px = np.zeros((H, W), np.int16)
        self.sid = np.full((H, W), -1, np.int16)
        self.grp = np.full((H, W), -1, np.int16)
        self.nsid = 0
        self.mirror = mirror
        X, Y = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
        x = (X - ox) / scale
        if mirror:
            x = W - x
        self.x, self.y = x, (Y - oy) / scale
        self.post = []

    # -- shading -------------------------------------------------------
    def _fill(self, mask, nx, ny, nz, mat, shine=0.0, bias=0.0, flat=None):
        if self.mirror:
            nx = -nx
        ramp = MATS[mat]
        if flat is not None:
            col = np.full(mask.shape, ramp[flat], np.int16)
        else:
            i = nx * L[0] + ny * L[1] + nz * L[2] + bias
            t = np.clip((i + 0.25) / 1.15, 0, 0.999)
            col = np.array(ramp, np.int16)[(t * 3).astype(int)]
            if shine:
                spec = nx * HV[0] + ny * HV[1] + nz * HV[2]
                col = np.where(spec > 1 - shine, WHITE, col)
        g = 'ABCD'.index(mat)
        self.px[mask] = col[mask]
        self.sid[mask] = self.nsid
        self.grp[mask] = g
        self.nsid += 1

    # -- primitives ----------------------------------------------------
    def ellipse(self, cx, cy, rx, ry, mat, **kw):
        nx = (self.x - cx) / rx
        ny = (self.y - cy) / ry
        d = nx * nx + ny * ny
        m = d <= 1
        nz = np.sqrt(np.clip(1 - d, 0, 1))
        self._fill(m, nx, ny, nz, mat, **kw)

    def capsule(self, ax, ay, bx, by, ra, rb, mat, **kw):
        d, t, qx, qy = seg_dist(self.x, self.y, ax, ay, bx, by)
        r = ra + (rb - ra) * t
        m = d <= r
        nx = (self.x - qx) / np.maximum(r, 1e-3)
        ny = (self.y - qy) / np.maximum(r, 1e-3)
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        self._fill(m, nx, ny, nz, mat, **kw)

    def poly(self, pts, mat, soft=3.0, **kw):
        x, y = self.x, self.y
        inside = np.zeros(x.shape, bool)
        n = len(pts)
        dmin = np.full(x.shape, 1e9)
        gx = np.zeros(x.shape); gy = np.zeros(x.shape)
        for i in range(n):
            (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
            cond = (ay > y) != (by > y)
            xint = ax + (y - ay) * (bx - ax) / ((by - ay) or 1e-9)
            inside ^= cond & (x < xint)
            d, t, qx, qy = seg_dist(x, y, ax, ay, bx, by)
            closer = d < dmin
            dmin = np.where(closer, d, dmin)
            gx = np.where(closer, x - qx, gx)
            gy = np.where(closer, y - qy, gy)
        # pillow shading: normals tilt outwards near the edges
        h = np.clip(dmin / soft, 0, 1)
        k = np.maximum(dmin, 1e-6)
        tilt = (1 - h) * 0.85
        nx = -gx / k * tilt
        ny = -gy / k * tilt
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        self._fill(inside, nx, ny, nz, mat, **kw)

    def dot(self, x, y, col):
        """A pixel placed after outlining (eyes, glints), in source coords."""
        self.post.append((x, y, col))

    # -- finishing -----------------------------------------------------
    def finish(self, inner=True):
        out = self.px.copy()
        sid, grp = self.sid, self.grp
        pad = np.pad(sid, 1, constant_values=-1)
        padg = np.pad(grp, 1, constant_values=-1)
        filled = sid >= 0
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb = pad[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx]
            nbg = padg[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx]
            ext = filled & (nb < 0)
            out[ext] = OUT
            if inner:
                edge = filled & (nb >= 0) & (nb < sid) & (nbg != grp) & (out != OUT)
                dark = np.array([2, 5, 8, 11], np.int16)[np.clip(grp, 0, 3)]
                out[edge] = np.where(np.isin(self.px[edge], [2, 5, 8, 11]), OUT, dark[edge])
        for x, y, col in self.post:
            # find output pixels whose source coords fall in this source pixel
            m = (np.floor(self.x) == x) & (np.floor(self.y) == y)
            out[m] = col
        self.px = out
        return out


def pal_file(path, pal):
    with open(path, 'w', newline='\r\n') as f:
        f.write('JASC-PAL\n0100\n16\n')
        for r, g, b in pal:
            f.write(f'{r} {g} {b}\n')
