"""Horizontal round-hole test coupon.

Each tower matches the failing column on the spine plinth: 8 mm wide (X),
12 mm deep (Y), 14 mm tall, with one round hole running through Y. Hole
diameters 4 / 5 / 6 mm (left to right), centres 8 mm above the bed. Towers
are separate bodies 6 mm apart, so each is a thin isolated column like the
real part.

Usage: python make_hole_coupon.py out.stl
"""
import math, struct, sys

W, D, H, ZC, SEG, GAP = 8.0, 12.0, 14.0, 8.0, 96, 6.0
DIAMS = [4.0, 5.0, 6.0]

def strip_cap(x0, cx, r):
    """2D triangles (x,z) for rectangle [x0,x0+W]x[0,H] minus circle at (cx,ZC)."""
    x1 = x0 + W
    corners = [(x1, H), (x0, H), (x0, 0.0), (x1, 0.0)]
    angs = [2 * math.pi * i / SEG for i in range(SEG)]
    angs += [math.atan2(z - ZC, x - cx) % (2 * math.pi) for x, z in corners]
    angs = sorted(set(round(a, 9) for a in angs))
    def ray(a):
        dx, dz = math.cos(a), math.sin(a)
        ts = []
        if dx > 1e-12: ts.append((x1 - cx) / dx)
        if dx < -1e-12: ts.append((x0 - cx) / dx)
        if dz > 1e-12: ts.append((H - ZC) / dz)
        if dz < -1e-12: ts.append((0.0 - ZC) / dz)
        t = min(ts)
        return (cx + t * dx, ZC + t * dz)
    pts = [((cx + r * math.cos(a), ZC + r * math.sin(a)), ray(a)) for a in angs]
    tris, outer = [], []
    for i in range(len(pts)):
        (c0, b0), (c1, b1) = pts[i], pts[(i + 1) % len(pts)]
        tris += [(c0, b0, b1), (c0, b1, c1)]
        outer.append((b0, b1))
    inner = [(pts[i][0], pts[(i + 1) % len(pts)][0]) for i in range(len(pts))]
    return tris, outer, inner

facets = []
def tri(a, b, c): facets.append((a, b, c))

for k, dia in enumerate(DIAMS):
    x0 = k * (W + GAP)
    cx = x0 + W / 2
    tris, outer, inner = strip_cap(x0, cx, dia / 2)
    for a, b, c in tris:
        # front cap at y=0 faces -Y, back cap at y=D faces +Y
        tri((a[0], 0, a[1]), (b[0], 0, b[1]), (c[0], 0, c[1]))
        tri((a[0], D, a[1]), (c[0], D, c[1]), (b[0], D, b[1]))
    for (p, q) in outer:
        P0, P1, Q0, Q1 = (p[0], 0, p[1]), (p[0], D, p[1]), (q[0], 0, q[1]), (q[0], D, q[1])
        tri(P0, Q1, Q0); tri(P0, P1, Q1)  # outward
    for (p, q) in inner:
        P0, P1, Q0, Q1 = (p[0], 0, p[1]), (p[0], D, p[1]), (q[0], 0, q[1]), (q[0], D, q[1])
        tri(P0, Q0, Q1); tri(P0, Q1, P1)  # bore faces point into the hole

with open(sys.argv[1], "wb") as f:
    f.write(b"hole coupon".ljust(80, b" ") + struct.pack("<I", len(facets)))
    for a, b, c in facets:
        u = [b[i] - a[i] for i in range(3)]; v = [c[i] - a[i] for i in range(3)]
        n = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
        L = math.sqrt(sum(x*x for x in n)) or 1.0
        f.write(struct.pack("<3f", *[x / L for x in n]))
        for p in (a, b, c): f.write(struct.pack("<3f", *p))
        f.write(b"\0\0")
print(len(facets), "facets ->", sys.argv[1])
