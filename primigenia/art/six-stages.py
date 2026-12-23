#!/usr/bin/env python3
"""Draws the "Six stages, one lineage" panels into ../img/arc/*.svg, and the DNA strand that runs through them into ../index.html.

    python3 art/six-stages.py

Everything is vector, built here by hand. The animal's proportions, stance and markings were read from the
game's own render of the starter creature. What carries the lineage through all six pictures: five gold
rosettes in one fixed arrangement, the gold eye, the spines, and one place (two cliffs, a pass, a needle of rock).
Light always comes from the upper right. Each panel has one accent colour.
"""
import math, pathlib, random, re

W, H = 1600, 700
BONE, DAWN, GRASS, EMBER, SKY, NIGHT = '#efe8d8', '#f3c58f', '#8fcf4e', '#e5482f', '#9cc6e0', '#0e100c'
INK = '#1c150f'

# ---------------------------------------------------------------- helpers
def n(v):
    s = f'{v:.1f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s
def pts(p, close=True): return 'M' + 'L'.join(f'{n(x)} {n(y)}' for x, y in p) + ('Z' if close else '')
def smooth(p, close=True, k=6.0):
    """Catmull-Rom through the points, as cubic Beziers."""
    m = len(p); at = (lambda i: p[i % m]) if close else (lambda i: p[max(0, min(m - 1, i))])
    d = f'M{n(p[0][0])} {n(p[0][1])}'
    for i in range(m if close else m - 1):
        a, b, c, e = at(i - 1), at(i), at(i + 1), at(i + 2)
        d += 'C' + ' '.join(n(v) for v in (b[0] + (c[0] - a[0]) / k, b[1] + (c[1] - a[1]) / k, c[0] - (e[0] - b[0]) / k, c[1] - (e[1] - b[1]) / k, c[0], c[1]))
    return d + ('Z' if close else '')
def dense(p, per=8):
    out = []
    for i in range(len(p) - 1):
        a, b, c, e = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
        for j in range(per):
            t = j / per
            out.append(tuple(.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - e[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + e[q]) * t ** 3) for q in range(len(b))))
    return out + [p[-1]]
def tube(spine):
    """Outline of a limb given as (x, y, radius) stations."""
    s = dense(spine, 3); up, dn = [], []
    for i, (x, y, r) in enumerate(s):
        a, b = s[max(0, i - 1)], s[min(len(s) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1
        up.append((x + dy / l * r, y - dx / l * r)); dn.append((x - dy / l * r, y + dx / l * r))
    return up + dn[::-1]
def mix(a, b, t):
    a, b = a.lstrip('#'), b.lstrip('#')
    return '#' + ''.join(f'{round(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02x}' for i in (0, 2, 4))
def grad(i, stops, x1=0, y1=0, x2=0, y2=1):
    return f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">' + ''.join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a}"' if a != 1 else '') + '/>' for o, c, a in [(*s, 1)[:3] for s in stops]) + '</linearGradient>'
def glow(i, c, a=.9): return f'<radialGradient id="{i}"><stop offset="0" stop-color="{c}" stop-opacity="{a}"/><stop offset=".35" stop-color="{c}" stop-opacity="{a*.38:.2f}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'

# ---------------------------------------------------------------- the signature: five rosettes
SIGN = [(-1.9, .28), (-1.0, -.3), (0, -.5), (1.05, -.22), (1.75, .5)]
def signature(x, y, s, face=1, rot=0, ring=INK, core=DAWN, cls=''):
    out = ''
    c, q = math.cos(rot), math.sin(rot)
    for i, (a, b) in enumerate(SIGN):
        a *= face; px, py = x + (a * c - b * q) * s, y + (a * q + b * c) * s; r = s * (.36, .42, .46, .4, .32)[i]
        ro = math.degrees(rot) + face * (-14, -8, 0, 10, 20)[i]
        t = f'transform="rotate({n(ro)} {n(px)} {n(py)})"'
        if ring: out += f'<ellipse cx="{n(px)}" cy="{n(py)}" rx="{n(r)}" ry="{n(r*.76)}" fill="{ring}" {t}/>'
        out += f'<ellipse cx="{n(px)}" cy="{n(py)}" rx="{n(r*.56)}" ry="{n(r*.4)}" fill="{core}" {t}/>'
    return f'<g class="sig {cls}">{out}</g>'

# ---------------------------------------------------------------- the animal (drawn facing left, mirrored when placed)
BODY = [(838, 306, 7), (780, 303, 14), (720, 295, 24), (655, 279, 39), (590, 266, 52), (515, 257, 60), (445, 250, 56), (386, 238, 50), (340, 213, 42), (300, 170, 35), (266, 130, 31), (238, 98, 31)]
HEAD = [(-26, 20), (-22, -22), (2, -40), (34, -50), (60, -44), (82, -31), (100, -38), (117, -44), (130, -31), (133, -8), (124, 9), (104, 25), (72, 43), (40, 52), (4, 48)]
FRONT = [(362, 218, 12), (363, 238, 27), (367, 270, 33), (378, 318, 27), (404, 372, 20), (424, 412, 18), (418, 452, 15), (398, 512, 10), (376, 566, 9), (368, 584, 11)]
HIND = [(600, 226, 14), (600, 246, 34), (597, 288, 45), (584, 344, 37), (556, 400, 26), (540, 438, 20), (560, 484, 18), (590, 530, 12), (604, 566, 11), (606, 586, 12)]

def bend(spine, amount, start=7):
    """Turn the neck about the shoulders, a little more at every station."""
    s = [list(p) for p in spine]
    for i in range(start, len(s) - 1):
        a = amount / (len(s) - 1 - start); ox, oy = s[i][:2]
        for j in range(i + 1, len(s)):
            dx, dy = s[j][0] - ox, s[j][1] - oy
            s[j][0], s[j][1] = ox + dx * math.cos(a) - dy * math.sin(a), oy + dx * math.sin(a) + dy * math.cos(a)
    return [tuple(p) for p in s]

def beast(uid, x, ground, size, neck=0, nod=0, stride=0, light='#e9cf9d', dark='#a67a4b', deep='#4a3524', rim=BONE, spots='#3a2618', spines=5, eye=DAWN, sign=True, wear=None, far=.45, blink=True, detail=True):
    """size = height of the back in px; wear(parts) adds clothes on top."""
    rnd = random.Random(uid); body = bend(BODY, neck); o = tube(body); k = size / 415
    defs, out = '', ''
    def shaded(name, d, lit, shade, dx=-9, dy=-13, extra='', edge=1.0):
        nonlocal defs
        i = f'{uid}{name}'; defs += f'<clipPath id="{i}"><path d="{d}"/></clipPath>'
        return (f'<g clip-path="url(#{i})"><path d="{d}" fill="{shade}"/><path d="{d}" fill="{lit}" transform="translate({dx} {dy})"/>{extra}'
                f'<path d="{d}" fill="none" stroke="{rim}" stroke-width="5" stroke-opacity="{edge}" transform="translate(2.5 3.5)" stroke-dasharray="none" mask="url(#{uid}m)"/></g>')
    # rim light only on the side that faces the light (upper left before mirroring)
    defs += f'<linearGradient id="{uid}g" gradientUnits="userSpaceOnUse" x1="420" y1="90" x2="520" y2="330"><stop offset="0" stop-color="#fff"/><stop offset=".62" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="{uid}m" maskUnits="userSpaceOnUse" x="0" y="-160" width="900" height="860"><rect x="0" y="-160" width="900" height="860" fill="url(#{uid}g)"/></mask>'
    def leg(name, st, dx, lean, lit, shade, mark):
        st = [(px + dx + lean * max(0, py - 300) / 290, py, r) for px, py, r in st]
        ax, ay = st[-1][0], 584
        foot = [(ax + 12, ay - 12), (ax + 17, ay + 14), (ax + 8, ay + 28), (ax - 40, ay + 29), (ax - 78, ay + 28), (ax - 82, ay + 14), (ax - 58, ay + 2), (ax - 28, ay - 8), (ax - 10, ay - 16)]
        g = ''
        for q in (0, 1, 2):
            cx = ax - 80 + q * 21; g += f'<path d="M{n(cx+10)} {n(ay+13+q*1.5)}Q{n(cx-9)} {n(ay+13)} {n(cx-15)} {n(ay+31)}Q{n(cx-2)} {n(ay+27)} {n(cx+9)} {n(ay+27)}Z" fill="{deep}"/>'
        ticks = ''
        if detail:
            for u in range(5, len(st) * 3 - 5, 2):
                s = dense(st, 3)[u]; w = s[2] * .5
                if s[1] < 322: continue
                jx = 0; jx = rnd.uniform(-.55, .55) * s[2]
                ticks += f'M{n(s[0]+jx)} {n(s[1])}l{n(-w*.2)} {n(w*.4+1)}'
            ticks = f'<path d="{ticks}" stroke="{mark}" stroke-width="10" stroke-linecap="round" fill="none"/>'
        return shaded(name + 'f', smooth(foot), lit, shade, -4, -7, edge=.5) + g + shaded(name, smooth(tube(st)), lit, shade, -8, -4, ticks, .6)
    fl, fd, fm = mix(light, deep, far), mix(dark, deep, far + .15), mix(spots, deep, .4)
    out += leg('a', FRONT, -46, -34 - stride, fl, fd, fm) + leg('b', HIND, -52, -30 + stride, fl, fd, fm)
    # spines sit behind the back line
    dn, sp = dense(body, 8), ''
    for i in range(spines):
        q = 26 + i * (34 / max(1, spines - 1)) * .94; a, b = dn[int(q)], dn[int(q) + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy); ux, uy = dx / l, dy / l; nx, ny = -uy, ux
        if ny > 0: nx, ny = -nx, -ny
        bx, by = a[0] + nx * (a[2] - 5), a[1] + ny * (a[2] - 5); ht = (40, 56, 62, 52, 36, 30, 26)[i] ; bw = 11
        tip = (bx + nx * ht - ux * 16, by + ny * ht - uy * 16)
        at = lambda t, side: (bx + (tip[0] - bx) * t + side * ux * bw * (1 - t), by + (tip[1] - by) * t + side * uy * bw * (1 - t))
        sp += f'<path d="{pts([at(0,1), tip, at(0,-1)])}" fill="{BONE}"/><path d="{pts([at(0,1), at(.3,1), at(.3,-1), at(0,-1)])}{pts([at(.55,1), at(.78,1), at(.78,-1), at(.55,-1)])}" fill="{INK}"/>'
    out += sp
    marks = [''] * 2
    if detail:
        for row, v in enumerate((-.76, -.44, -.12, .2)):
            q = 9 + row * 1.7
            while q < 84:
                a, b = dn[int(q)], dn[int(q) + 1]; dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy); ux, uy = dx / l, dy / l
                nx, ny = -uy, ux
                if (nx * -.5 + ny * -1) < 0: nx, ny = -nx, -ny
                v2 = v + rnd.uniform(-.09, .09); px, py = a[0] - nx * a[2] * v2, a[1] - ny * a[2] * v2
                hold = sign and 484 < px < 694 and row > 0
                if not hold and not (row == 3 and rnd.random() < .45):
                    ln = rnd.uniform(3, 9) * min(1, a[2] / 32); an = rnd.uniform(-.5, .5)
                    ex, ey = (ux * math.cos(an) - uy * math.sin(an)) * ln, (uy * math.cos(an) + ux * math.sin(an)) * ln
                    marks[row % 2] += f'M{n(px)} {n(py)}l{n(ex)} {n(ey)}'
                q += rnd.uniform(4.2, 6.2) * (1.25 if row == 3 else 1)
    inner = f'<path d="{smooth([(p[0], p[1] + p[2] * .95, 0)[:2] for p in body] , False)}" fill="none" stroke="{BONE}" stroke-opacity=".34" stroke-width="34" stroke-linecap="round"/>'
    inner += f'<path d="{marks[0]}" stroke="{spots}" stroke-width="13" stroke-linecap="round" fill="none"/><path d="{marks[1]}" stroke="{spots}" stroke-width="10" stroke-linecap="round" fill="none"/>'
    # head
    hx, hy, _ = body[-1]; a, b = body[-2], body[-1]; ang = math.atan2(b[1] - a[1], b[0] - a[0]) - math.atan2(-32, -28) + nod
    ca, sa = math.cos(ang), math.sin(ang)
    hp = lambda u, v: (hx - u * ca - v * sa, hy - u * sa + v * ca)
    hd = smooth([hp(u, v) for u, v in HEAD]); ex, ey = hp(56, -20)
    out += shaded('t', smooth(o[::2]), light, dark, -6, -19, inner)
    stripes = ''.join(f'<path d="M{n(hp(u,v)[0])} {n(hp(u,v)[1])}L{n(hp(u+9,v+11)[0])} {n(hp(u+9,v+11)[1])}" stroke="{spots}" stroke-width="8" stroke-linecap="round"/>' for u, v in ((-2, -24), (14, -34), (4, 0), (20, 14), (-14, 12), (31, -38)))
    m0, m1, m2 = hp(130, -14), hp(98, -2), hp(58, 21)
    out += shaded('h', hd, light, dark, -5, -11, (stripes if detail else '') + f'<path d="M{n(m0[0])} {n(m0[1])}Q{n(m1[0])} {n(m1[1])} {n(m2[0])} {n(m2[1])}" fill="none" stroke="{deep}" stroke-width="4.5" stroke-linecap="round"/>')
    nx_, ny_ = hp(116, -38); out += f'<ellipse cx="{n(nx_)}" cy="{n(ny_)}" rx="9" ry="6.5" fill="{INK}"/>'
    out += f'<g class="{"blink" if blink else ""}"><ellipse cx="{n(ex)}" cy="{n(ey)}" rx="18" ry="16" fill="{INK}"/><circle cx="{n(ex)}" cy="{n(ey)}" r="12.5" fill="{eye}"/><ellipse cx="{n(ex-1)}" cy="{n(ey)}" rx="3.4" ry="10.6" fill="{INK}"/><circle cx="{n(ex-4)}" cy="{n(ey-4)}" r="3.2" fill="#fff"/></g>'
    near = leg('c', FRONT, 0, stride, light, dark, spots) + leg('d', HIND, 0, -stride, light, dark, spots)
    out += near
    if sign: out += f'<g clip-path="url(#{uid}t)">' + signature(584, 262, 45, -1, .13, spots, eye) + '</g>'
    if wear: out += wear(dict(hp=hp, body=body, dn=dn, uid=uid))
    return defs, f'<g transform="translate({n(x)} {n(ground)}) scale({-k:.3f} {k:.3f}) translate(-490 -612)">{out}</g>'

# ---------------------------------------------------------------- the place: two cliffs, a pass, a needle
LEFT = [(-20, 250), (60, 214), (120, 226), (190, 168), (262, 152), (330, 186), (400, 172), (470, 132), (560, 108), (650, 92), (720, 104), (800, 82), (880, 92), (946, 128), (972, 180), (992, 262), (1010, 350), (1034, 440)]
RIGHT = [(1126, 440), (1140, 340), (1150, 240), (1166, 158), (1196, 112), (1262, 82), (1330, 74), (1392, 98), (1450, 90), (1516, 122), (1570, 118), (1620, 150)]
NEEDLE = [(1056, 460), (1066, 330), (1074, 236), (1080, 196), (1087, 236), (1098, 330), (1112, 460)]
def place(uid, lit, shade, line, far, seed=3):
    """The valley wall every later panel comes back to."""
    rnd = random.Random(seed); d = pts(LEFT + [(1034, 720), (-20, 720)]); e = pts([(1126, 720)] + RIGHT + [(1620, 720)])
    s = f'<clipPath id="{uid}w"><path d="{d}{e}"/></clipPath>'
    out = f'<path d="{pts(NEEDLE)}" fill="{far}"/><path d="{pts([NEEDLE[3], NEEDLE[4], NEEDLE[5], NEEDLE[6], (1086, 460)])}" fill="{mix(far, lit, .55)}"/><g clip-path="url(#{uid}w)"><path d="{d}{e}" fill="url(#{uid}c)"/>'
    def folds(edge, lean):
        f1 = f2 = ''
        for i in range(len(edge) - 1):
            (x0, y0), (x1, y1) = edge[i], edge[i + 1]
            if x1 - x0 < 24: continue
            for a in (.0, .52):
                x = x0 + (x1 - x0) * a; y = y0 + (y1 - y0) * a; w = (x1 - x0) * rnd.uniform(.2, .34); drop = rnd.uniform(170, 330)
                jog = rnd.uniform(-16, 16)
                f1 += pts([(x, y - 3), (x + w, y + (y1 - y0) / (x1 - x0) * w - 3), (x + w * .8 + lean + jog, y + drop * .5), (x + w * .9 + lean, y + drop), (x - w * .2 + lean + jog, y + drop * .62)])
                x += w * 1.15; f2 += pts([(x, y + 4), (x + w * .5, y + 6), (x + w * .35 + lean, y + drop * .62), (x + lean * .6 + jog, y + drop * .3)])
        return f1, f2
    for edge, lean in ((LEFT, 16), (RIGHT, -12)):
        a, b = folds(edge, lean); out += f'<path d="{a}" fill="{shade}" fill-opacity=".62"/><path d="{b}" fill="{lit}" fill-opacity=".5"/>'
    st = ''
    for y in range(120, 470, 17):
        x = -20
        while x < 1610:
            l = rnd.uniform(40, 190); y0 = y + 9 * math.sin(x / 210 + y / 40)
            st += f'M{n(x)} {n(y0)}q{n(l/2)} {n(rnd.uniform(-5,5))} {n(l)} {n(9*math.sin((x+l)/210+y/40)-9*math.sin(x/210+y/40))}'; x += l + rnd.uniform(14, 90)
    out += f'<path d="{st}" fill="none" stroke="{line}" stroke-width="1.6" stroke-opacity=".42"/></g>'
    top = f'<path d="{pts(LEFT[:-3], False)}{pts(RIGHT[2:], False)}" fill="none" stroke="{line}" stroke-width="2" stroke-opacity=".55"/>'
    return s, out + top
def canopy(y, col, seed, lo=16, hi=34, x0=-20, x1=1620, gap=None, amp=14):
    rnd = random.Random(seed); d = f'M{x0} {y+130}L{x0} {y}'; x = x0
    while x < x1:
        r = rnd.uniform(lo, hi); base = y + amp * math.sin(x / 170 + seed)
        if gap and gap[0] < x < gap[1]: base += 60
        d += f'L{n(x)} {n(base)}a{n(r)} {n(r*rnd.uniform(.8,1.25))} 0 0 1 {n(r*2)} 0'; x += r * 1.7
    return f'<path d="{d}L{x1+80} {y+130}Z" fill="{col}"/>'
def blades(y, col, seed, count, h=(18, 60), x0=0, x1=1600, slope=None, op=1, lean=.35):
    rnd = random.Random(seed); d = ''
    for _ in range(count):
        x = rnd.uniform(x0, x1); t = rnd.uniform(*h); l = t * rnd.uniform(lean - .3, lean + .3); w = rnd.uniform(2.5, 5) ; g = (slope(x) if slope else y) + rnd.uniform(0, 10)
        d += f'M{n(x-w)} {n(g)}Q{n(x+l*.2)} {n(g-t*.6)} {n(x+l)} {n(g-t)}Q{n(x+l*.35+w)} {n(g-t*.5)} {n(x+w)} {n(g)}Z'
    return f'<path d="{d}" fill="{col}" fill-opacity="{op}"/>'
def hill(f, step=80): return smooth([(x, f(x)) for x in range(-40, 1700, step)], False) + f'L1660 720L-40 720Z'
def stars(seed, count, y1, col=BONE, y0=0):
    rnd = random.Random(seed); a = b = ''
    for i in range(count):
        s = f'M{n(rnd.uniform(0, 1600))} {n(y0 + (y1 - y0) * rnd.random() ** 1.3)}h0'
        if i % 6: a += s
        else: b += s
    return f'<g stroke="{col}" stroke-linecap="round"><path d="{a}" stroke-width="2" stroke-opacity=".55"/><path class="twinkle" d="{b}" stroke-width="3.6"/></g>'

# ---------------------------------------------------------------- the lineage strand
def strand(p, col, amp=11, turn=74, cls='line', w=1.8):
    """A double helix laid along a path. The page uncovers it from the top as the reader scrolls."""
    d = dense(p, 40); ln = [0]
    for i in range(1, len(d)): ln.append(ln[-1] + math.hypot(d[i][0] - d[i-1][0], d[i][1] - d[i-1][1]))
    total = ln[-1]; m = max(8, int(total / 9)); a, b, rungs, j = [], [], '', 0
    for i in range(m + 1):
        s = total * i / m
        while j < len(ln) - 2 and ln[j + 1] < s: j += 1
        t = (s - ln[j]) / ((ln[j + 1] - ln[j]) or 1); x = d[j][0] + (d[j+1][0] - d[j][0]) * t; y = d[j][1] + (d[j+1][1] - d[j][1]) * t
        dx, dy = d[j+1][0] - d[j][0], d[j+1][1] - d[j][1]; l = math.hypot(dx, dy) or 1; q = math.sin(s / turn * math.tau) * amp
        u, v = (x - dy / l * q, y + dx / l * q), (x + dy / l * q, y - dx / l * q); a.append(u); b.append(v)
        if abs(q) > amp * .3: rungs += f'M{n(u[0])} {n(u[1])}L{n(v[0])} {n(v[1])}'
    return (f'<g class="{cls}" fill="none" stroke-linecap="round"><path d="{smooth(a, False)}{smooth(b, False)}" stroke="{NIGHT}" stroke-opacity=".45" stroke-width="{w*3:.1f}"/><path d="{rungs}" stroke="{col}" stroke-width="{w*.8:.1f}" stroke-opacity=".6" class="rungs"/>'
            f'<path d="{smooth(a, False)}" stroke="{BONE}" stroke-width="{w}"/><path d="{smooth(b, False)}" stroke="{col}" stroke-width="{w}"/></g>')

# ---------------------------------------------------------------- the same animal, posable
# Facing right, ground at y = 0. A pose is a list of (x, y, radius) stations from tail tip to skull.
FACE = HEAD
class Rig:
    def __init__(s, uid, light=(.6, -.8), lit='#f2b878', shade='#6a3526', deep='#2a1512', rim='#ffe2b0', spots='#2a1512', eye=DAWN, soft=13, rw=5, far=.5, flat=None):
        l = math.hypot(*light); s.L = (light[0] / l, light[1] / l); s.__dict__.update(uid=uid, lit=lit, shade=shade, deep=deep, rim=rim, spots=spots, eye=eye, soft=soft, rw=rw, far=far, flat=flat); s.defs = ''; s.out = ''; s.k = 0; s.rnd = random.Random(uid)
    def add(s, x): s.out += '' if s.flat else x
    def part(s, P, extra='', lit=None, shade=None, soft=None, rw=None, far=False, rim=None, fade=None):
        d = smooth(P); s.k += 1
        if s.flat: s.out += f'<path d="{d}" fill="{s.flat}"/>'; return
        lit, shade = lit or s.lit, shade or s.shade; soft = s.soft if soft is None else soft; rw = s.rw if rw is None else rw
        if far: lit, shade = mix(lit, s.deep, s.far), mix(shade, s.deep, s.far); rw *= .7
        i = f'{s.uid}{s.k}'; s.defs += f'<clipPath id="{i}"><path d="{d}"/></clipPath>'; lx, ly = s.L
        mk = ''
        if fade:
            x0, y0, x1, y1 = fade; s.defs += f'<linearGradient id="{i}f" gradientUnits="userSpaceOnUse" x1="{n(x0)}" y1="{n(y0)}" x2="{n(x1)}" y2="{n(y1)}"><stop offset=".25" stop-color="#000"/><stop offset="1" stop-color="#fff"/></linearGradient><mask id="{i}m" maskUnits="userSpaceOnUse" x="-700" y="-900" width="1400" height="1000"><path d="M-700 -900H700V100H-700Z" fill="url(#{i}f)"/></mask>'; mk = f' mask="url(#{i}m)"'
        s.out += (f'<g{mk}><g clip-path="url(#{i})"><path d="{d}" fill="{shade}"/><path d="{d}" fill="{lit}" transform="translate({n(lx*soft)} {n(ly*soft)})"/>{extra}'
                  f'<path d="{d}{smooth([(x-lx*rw, y-ly*rw) for x, y in P])}" fill="{rim or s.rim}" fill-rule="evenodd"/></g></g>')
    # ---- along the body
    def at(s, body, t, v=0):
        """Point at t (0 tail .. 1 skull) and v (-1 belly edge .. 1 back edge), with the direction of travel."""
        d = dense(body, 12); q = t * (len(d) - 2); i = int(q); f = q - i; a, b = d[i], d[i + 1]; dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1
        x, y, r = (a[j] + (b[j] - a[j]) * f for j in (0, 1, 2)); return x + dy / l * r * v, y - dx / l * r * v, math.atan2(dy, dx), r
    def spot(s, x, y, a, l): return f'M{n(x)} {n(y)}l{n(math.cos(a)*l)} {n(math.sin(a)*l)}'
    def coat(s, body, t0=.1, t1=.98, rows=(.72, .36, 0, -.3), step=.032, hold=None, w=12):
        o = ['', '']
        for j, v in enumerate(rows):
            t = t0 + j * step / 2
            while t < t1:
                x, y, a, r = s.at(body, t, v + s.rnd.uniform(-.09, .09))
                if not (hold and hold[0] < t < hold[1] and hold[2] < v < hold[3]) and not (j == len(rows) - 1 and s.rnd.random() < .4): o[j % 2] += s.spot(x, y, a + s.rnd.uniform(-.5, .5), s.rnd.uniform(2, 9) * min(1, r / 34))
                t += step * s.rnd.uniform(.85, 1.25)
        return ''.join(f'<path d="{p}" stroke="{s.spots}" stroke-width="{w - 3*i}" stroke-linecap="round" fill="none"/>' for i, p in enumerate(o))
    def rings(s, body, t, v, size, ring=None, core=None):
        x, y, a, r = s.at(body, t, v); return signature(x, y, size, 1, a, ring or s.spots, core or s.eye)
    def belly(s, body, t0, t1, v=-.8, w=34, op=.4, col=BONE): return f'<path d="{smooth([s.at(body, t0 + (t1 - t0) * i / 9, v)[:2] for i in range(10)], False)}" fill="none" stroke="{col}" stroke-opacity="{op}" stroke-width="{w}" stroke-linecap="round"/>'
    def spike(s, x, y, a, h, w=12, tip=None):
        """A banded spine growing from (x, y) towards angle a."""
        ux, uy = math.cos(a), math.sin(a); P = lambda t, q: (x + ux * h * t - uy * w * (1 - t) * q, y + uy * h * t + ux * w * (1 - t) * q)
        if s.flat: s.out += f'<path d="{pts([P(0,1), P(1,0), P(0,-1)])}" fill="{s.flat}"/>'; return
        s.out += f'<path d="{pts([P(-.1,1), P(1,0), P(-.1,-1)])}" fill="{BONE}"/><path d="{pts([P(-.1,1), P(.26,1), P(.26,-1), P(-.1,-1)])}{pts([P(.5,1), P(.74,1), P(.74,-1), P(.5,-1)])}" fill="{INK}"/>' + (f'<path d="{pts([P(.7,1), P(1,0), P(.7,-1)])}" fill="{tip}"/>' if tip else '')
    def spines(s, body, ts, hs, lean=.35, v=.9, w=12, tip=None):
        for t, h in zip(ts, hs): x, y, a, _ = s.at(body, t, v); s.spike(x, y, a - math.pi / 2 - lean, h, w, tip)
    # ---- limbs
    def limb(s, st, far=False, marks=True, skip=.3, w=10):
        ex = ''
        if marks:
            d = dense(st, 4)
            for i in range(int(len(d) * skip), len(d) - 3, 2):
                a, b = d[i], d[i + 1]; an = math.atan2(b[1] - a[1], b[0] - a[0]); q = s.rnd.uniform(-.5, .5) * a[2]; ex += s.spot(a[0] - math.sin(an) * q, a[1] + math.cos(an) * q, an + .5, a[2] * .22)
            ex = f'<path d="{ex}" stroke="{mix(s.spots, s.deep, .4) if far else s.spots}" stroke-width="{w}" stroke-linecap="round" fill="none"/>'
        a, b = st[0], st[1]; l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; q = max(l, b[2]) * 1.25
        s.part(tube(st), ex, soft=s.soft * .7, far=far, fade=None if far else (a[0], a[1], a[0] + (b[0] - a[0]) / l * q, a[1] + (b[1] - a[1]) / l * q))
    def claw(s, x, y, a, l, w=5): ux, uy = math.cos(a), math.sin(a); s.out += f'<path d="M{n(x-uy*w)} {n(y+ux*w)}Q{n(x+ux*l*.7-uy*w)} {n(y+uy*l*.7+ux*w*.2)} {n(x+ux*l-uy*-l*.25)} {n(y+uy*l+ux*l*.25)}Q{n(x+ux*l*.4+uy*w)} {n(y+uy*l*.4-ux*w)} {n(x+uy*w)} {n(y-ux*w)}Z" fill="{s.flat or s.deep}"/>'
    def foot(s, x, y=0, far=False, k=1.0, face=1):
        P = [(x - face * u * k, y + (v - 29) * k) for u, v in ((18, 4), (20, 18), (10, 29), (-40, 30), (-80, 29), (-88, 18), (-64, 5), (-30, -6), (-6, -14))]
        s.part(P, soft=5, rw=3, far=far)
        for q in (0, 1, 2): s.claw(x + face * (84 - q * 22) * k, y - (12 - q * 2) * k, 0 if face > 0 else math.pi, 24 * k, 5.5 * k)
    def digit(s, st, far=False, k=1.0):
        s.part(tube(st), soft=3 * k, rw=2.6 * k, far=far); (x0, y0, _), (x1, y1, r) = st[-2:]; an = math.atan2(y1 - y0, x1 - x0)
        s.claw(x1 + math.cos(an) * r * .4, y1 + math.sin(an) * r * .4, an, 17 * k, r * .8)
    def palm(s, x, y, a, far=False, k=1.0): ux, uy = math.cos(a), math.sin(a); s.part([(x + (ux * u - uy * v) * k, y + (uy * u + ux * v) * k) for u, v in ((-20, -13), (4, -18), (20, -14), (24, 0), (18, 14), (2, 18), (-20, 13))], soft=4, rw=3, far=far)
    def grip(s, x, y, a, far=False, k=1.0, shaft=None):
        """Forelimb closed round a shaft running along angle a. The palm lies behind it, three fingers come over the front, the fourth digit locks them from below."""
        ux, uy = math.cos(a), math.sin(a); W_ = lambda u, v: (x + ux * u * k - uy * v * k, y + uy * u * k + ux * v * k)   # u along the shaft, v across it, away from the arm
        s.part([W_(u, v) for u, v in ((-24, -17), (-6, -25), (20, -20), (27, -4), (22, 9), (-20, 9), (-29, -3))], soft=4, rw=3, far=far)
        if shaft and not s.flat:
            for col, w, o in shaft: p, q = W_(-42, o), W_(42, o); s.out += f'<path d="M{n(p[0])} {n(p[1])}L{n(q[0])} {n(q[1])}" stroke="{col}" stroke-width="{w}"/>'
        for u, l in ((-16, 1.0), (0, 1.1), (16, 1.0)):
            s.digit([(*W_(u - 1, -17), 8.5 * k), (*W_(u + 2, -2), 9.5 * k), (*W_(u + 1, 12 * l), 7.5 * k), (*W_(u - 5, 19 * l), 5 * k)], far, k)
        s.digit([(*W_(-24, -14), 8 * k), (*W_(-34, -3), 7.5 * k), (*W_(-31, 9), 5 * k)], far, k * .85)
    def paw(s, x, y, a, far=False, k=1.0, bend=.55, spread=.34):
        """The same hand open: laid on something or hanging loose."""
        q = a - 1.0; P = lambda r, an: (x + math.cos(an) * r * k, y + math.sin(an) * r * k)
        s.digit([(*P(4, q), 8 * k), (*P(20, q), 7 * k), (*P(31, q + .3), 4.6 * k)], far, k * .85); s.palm(x, y, a, far, k)
        for i in (-1, 0, 1): an = a + i * spread; s.digit([(*P(10, an), 8.5 * k), (*P(29, an), 7.5 * k), (*P(45, an + bend * .35), 5 * k)], far, k)
    def forefoot(s, x, y=0, far=False, k=.86): s.foot(x, y, far, k); s.digit([(x - 4 * k, y - 30 * k, 7 * k), (x + 14 * k, y - 27 * k, 6 * k), (x + 24 * k, y - 19 * k, 4.5 * k)], far, k * .8)
    # ---- heads
    def head(s, x, y, a=0, k=1.0, squash=1.0, blink=True):
        ca, sa = math.cos(a) * k, math.sin(a) * k; hp = lambda u, v: (x + u * squash * ca - v * sa, y + u * squash * sa + v * ca); s.hp = hp
        st = ''.join(s.spot(*hp(u, v), a + .9, 13 * k) for u, v in ((-2, -24), (14, -34), (4, 0), (20, 14), (-14, 12), (31, -38))); m = [hp(130, -14), hp(98, -2), hp(58, 21)]
        s.part([hp(u, v) for u, v in FACE], f'<path d="{st}" stroke="{s.spots}" stroke-width="{n(8*k)}" stroke-linecap="round"/><path d="M{n(m[0][0])} {n(m[0][1])}Q{n(m[1][0])} {n(m[1][1])} {n(m[2][0])} {n(m[2][1])}" fill="none" stroke="{s.deep}" stroke-width="{n(4.5*k)}" stroke-linecap="round"/>', soft=11 * k)
        nx, ny = hp(116, -38); s.add(f'<ellipse cx="{n(nx)}" cy="{n(ny)}" rx="{n(9*k)}" ry="{n(6.5*k)}" fill="{INK}"/>'); s.eyeball(*hp(56, -20), k, 1, blink)
    def eyeball(s, x, y, k, w=1.0, blink=True): s.add(f'<g{" class=" + chr(34) + "blink" + chr(34) if blink else ""}><ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(18*k*w)}" ry="{n(16*k)}" fill="{INK}"/><ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(12.5*k*w)}" ry="{n(12.5*k)}" fill="{s.eye}"/><ellipse cx="{n(x+k)}" cy="{n(y)}" rx="{n(3.4*k*w)}" ry="{n(10.6*k)}" fill="{INK}"/><circle cx="{n(x+4*k*w)}" cy="{n(y-4*k)}" r="{n(3.2*k)}" fill="#fff"/></g>')
    def head_to(s, x, y, a=0, k=1.0):
        """The profile head swung a little towards us: same muzzle, eye and stripes; of the far eye only the brow shows."""
        q = .93; ca, sa = math.cos(a) * k, math.sin(a) * k; hp = lambda u, v: (x + u * q * ca - v * sa, y + u * q * sa + v * ca); s.hp = hp
        s.part([hp(u, v) for u, v in ((60, -34), (70, -46), (82, -47), (94, -42), (100, -34), (84, -26))], soft=4, rw=3)
        st = ''.join(s.spot(*hp(u, v), a + .9, 13 * k) for u, v in ((-2, -24), (14, -36), (4, 0), (20, 14), (-14, 12), (30, -41)))
        F = [(-26, 20), (-22, -22), (2, -41), (34, -51), (60, -45), (82, -33), (102, -40), (122, -43), (138, -30), (142, -8), (133, 11), (108, 27), (74, 46), (40, 55), (4, 49)]
        top = [hp(u, v) for u, v in ((62, -45), (82, -33), (102, -40), (122, -43), (136, -31), (120, -26), (96, -20), (76, -24))]; m = [hp(140, -10), hp(104, 1), hp(60, 24)]; m2 = [hp(141, -12), hp(134, -2), hp(124, -5)]
        s.part([hp(u, v) for u, v in F], f'<path d="{smooth(top)}" fill="{mix(s.lit, BONE, .45)}" fill-opacity=".8"/><path d="{smooth([hp(u, v) for u, v in ((142, 0), (112, 10), (70, 30), (44, 60), (90, 60), (150, 30))])}" fill="{mix(s.lit, BONE, .45)}" fill-opacity=".45"/><path d="{st}" stroke="{s.spots}" stroke-width="{n(8.5*k)}" stroke-linecap="round"/><path d="{smooth(m, False)}" fill="none" stroke="{s.deep}" stroke-width="{n(4.8*k)}" stroke-linecap="round"/>', soft=11 * k)
        e = hp(126, -36); s.add(f'<g transform="rotate({n(math.degrees(a)+12)} {n(e[0])} {n(e[1])})"><ellipse cx="{n(e[0])}" cy="{n(e[1])}" rx="{n(13*k)}" ry="{n(8.5*k)}" fill="{INK}"/><path d="M{n(e[0]-5*k)} {n(e[1]-4*k)}q{n(5*k)} {n(-3*k)} {n(10*k)} 0" stroke="#fff" stroke-opacity=".45" stroke-width="{n(2*k)}" fill="none" stroke-linecap="round"/></g>'); s.eyeball(*hp(54, -19), k)
    def head_away(s, x, y, a=0, k=1.0):
        """The same head swung away from us: back of the skull, cheek and brow near; the muzzle runs off beyond them."""
        ca, sa = math.cos(a) * k, math.sin(a) * k; hp = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca); s.hp = hp
        st = ''.join(s.spot(*hp(u, v), a + an, 14 * k) for u, v, an in ((-8, -28, .8), (12, -40, .7), (-18, -6, .9), (4, -8, .9), (30, -44, .7), (8, 14, 1), (27, -4, 1)))
        F = [(-34, 24), (-37, -14), (-22, -43), (10, -57), (40, -54), (61, -43), (78, -36), (94, -40), (109, -38), (118, -26), (117, -8), (106, 8), (86, 22), (62, 38), (28, 50), (-6, 48)]
        line = lambda q, w, o, c: f'<path d="{smooth([hp(u, v) for u, v in q], False)}" fill="none" stroke="{c}" stroke-width="{n(w*k)}" stroke-opacity="{o}" stroke-linecap="round"/>'
        s.part([hp(u, v) for u, v in F], f'<path d="{st}" stroke="{s.spots}" stroke-width="{n(8.5*k)}" stroke-linecap="round"/>' + line([(48, 0), (56, 14), (52, 30), (36, 42)], 10, .38, s.shade) + line([(118, -13), (100, -4), (76, 11)], 4.6, 1, s.deep), soft=11 * k)
        e = hp(108, -35); s.add(f'<ellipse cx="{n(e[0])}" cy="{n(e[1])}" rx="{n(8*k)}" ry="{n(6*k)}" fill="{INK}"/>'); s.eyeball(*hp(67, -20), k, .74)
        s.add(line([(48, -36), (62, -38), (76, -30)], 6, 1, s.spots))
    def put(s, x, y, k, more=''): return f'<g transform="translate({n(x)} {n(y)}) scale({k})"{more}>{s.out}</g>'

# half risen on the haunches, one forelimb still on the ground
RISING = [(-400, -40, 6), (-330, -34, 13), (-255, -60, 24), (-175, -118, 42), (-100, -176, 60), (-20, -232, 66), (60, -300, 62), (122, -366, 52), (164, -430, 40), (190, -494, 31), (222, -548, 27), (262, -584, 27)]
# reared up: hips over the feet, tail as the third leg
UPRIGHT = [(-336, -14, 7), (-272, -17, 15), (-205, -44, 25), (-140, -100, 39), (-75, -172, 57), (-20, -246, 71), (28, -322, 70), (62, -398, 59), (84, -462, 45), (96, -522, 33), (112, -580, 28), (142, -628, 27)]
HAUNCH = [(-34, -270, 26), (-20, -228, 60), (22, -170, 54), (54, -122, 36), (44, -86, 23), (2, -58, 17), (-14, -42, 15), (2, -18, 14)]
def shift(st, dx, dy=0): return [(x + dx, y + dy, r) for x, y, r in st]

OUT = {}
def panel(name, defs, body, motion='', m=False):
    vw, vh = (800, 860) if m else (W, H); name += '-m' if m else ''
    css = ('.blink{animation:b 7s infinite;transform-box:fill-box;transform-origin:center}@keyframes b{0%,95%,100%{transform:scaleY(1)}97.5%{transform:scaleY(.08)}}'
           '.twinkle{animation:t 6s ease-in-out infinite alternate}@keyframes t{from{opacity:.95}to{opacity:.35}}' + motion + '@media (prefers-reduced-motion:reduce){*{animation:none!important}}')
    OUT[name] = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vh}" width="{vw}" height="{vh}" preserveAspectRatio="xMidYMid slice"><style>{css}</style><defs>{defs}</defs>{body}</svg>\n'
def rect(fill, y=0, h=H, op=1): return f'<rect y="{y}" width="{W}" height="{h}" fill="{fill}"' + (f' fill-opacity="{op}"' if op != 1 else '') + '/>'

# ================================================================ 1 cell
def cell(m=False):
    r = random.Random(4); ac = '#63c9b4'
    d = grad('s', [(0, '#2c7f7d'), (.45, '#14494d'), (1, '#071517')]) + glow('g', '#bff3df', .55) + grad('ray', [(0, '#d8fff0', .3), (1, '#d8fff0', 0)])
    b = rect('url(#s)') + '<ellipse cx="1330" cy="-20" rx="760" ry="460" fill="url(#g)"/>'
    # the surface seen from below, and the same two cliffs beyond it
    b += '<g class="ray">' + ''.join(f'<path d="M{x} -10L{x+w} -10L{x+w-l*1.5:.0f} {l}L{x-l*.95-w:.0f} {l}Z" fill="url(#ray)"/>' for x, w, l in ((1130, 60, 560), (1290, 110, 680), (1490, 50, 600), (900, 34, 420))) + '</g>'
    b += ''.join(f'<path d="{smooth([(x, y + 7*math.sin(x/60+y)) for x in range(-40, 1700, 60)], False)}" fill="none" stroke="#d8fff0" stroke-opacity="{o}" stroke-width="{w}"/>' for y, o, w in ((22, .5, 3), (46, .28, 2), (78, .14, 1.6)))
    # pool walls
    b += f'<path d="{smooth([(-40,120),(60,150),(150,230),(170,330),(260,400),(300,500),(430,560),(620,606),(840,632),(1060,622),(1240,580),(1330,500),(1450,450),(1500,330),(1640,250),(1700,800),(-60,800)])}" fill="#0d3335"/>'
    b += f'<path d="{smooth([(-40,300),(50,330),(110,430),(200,520),(380,610),(640,650),(900,668),(1160,650),(1380,590),(1490,500),(1640,440),(1700,820),(-60,820)])}" fill="#081f21"/>'
    # diatoms: pattern as texture
    def diatom(x, y, R, k, op):
        s = f'<g transform="translate({x} {y})" fill="none" stroke="{ac}" stroke-opacity="{op}" stroke-width="1.6"><circle r="{R}"/><circle r="{R*.86:.0f}"/><circle r="{R*.3:.0f}"/><path d="'
        for i in range(k):
            a = i / k * math.tau; s += f'M{n(R*.34*math.cos(a))} {n(R*.34*math.sin(a))}L{n(R*.8*math.cos(a))} {n(R*.8*math.sin(a))}'
        return s + '"/></g>'
    b += diatom(250, 190, 74, 28, .5) + diatom(1390, 330, 48, 20, .6) + diatom(470, 470, 26, 12, .55) + diatom(1205, 120, 22, 10, .7)
    for x, y, a, l in ((1240, 470, -24, 70), (120, 470, 30, 60), (520, 110, 18, 52), (1010, 560, -10, 44)):
        b += f'<g transform="translate({x} {y}) rotate({a})"><rect x="{-l}" y="-13" width="{2*l}" height="26" rx="13" fill="#1d6262" stroke="{ac}" stroke-opacity=".6" stroke-width="1.6"/><path d="' + ''.join(f'M{q} -9v18' for q in range(-l + 16, l - 10, 11)) + f'" stroke="{ac}" stroke-opacity=".5" stroke-width="1.6"/></g>'
    # our cell: nose to the light, spines along the back, tail behind
    o = [(1010, 262), (1002, 330), (930, 402), (820, 446), (700, 452), (600, 424), (536, 370), (520, 306), (560, 246), (650, 204), (760, 178), (880, 176), (966, 206)]
    path = smooth(o); d += f'<clipPath id="c"><path d="{path}"/></clipPath>' + grad('cb', [(0, '#f2d8a6'), (.5, '#c99c66'), (1, '#6b4a35')], .75, 0, .3, 1)
    tail = [(548, 340, 22), (480, 352, 15), (410, 330, 11), (340, 356, 8), (262, 330, 5), (190, 350, 2.5)]
    tl = f'<path d="{smooth(tube(tail))}" fill="#b98c5a"/><path d="{smooth([(x, y - rr*.5) for x, y, rr in tail], False)}" fill="none" stroke="#f2d8a6" stroke-width="4" stroke-linecap="round"/><path d="' + ''.join(f'M{n(x)} {n(y-3)}l-7 6' for x, y, _ in dense(tail, 4)[1:-4:2]) + '" stroke="#3a2618" stroke-width="7" stroke-linecap="round"/>'
    cil = ''
    for i in range(24):
        p = dense(o + [o[0]], 8)[14 + i * 2]; q = dense(o + [o[0]], 8)[15 + i * 2]; dx, dy = q[0] - p[0], q[1] - p[1]; l = math.hypot(dx, dy); nx, ny = dy / l, -dx / l
        cil += f'M{n(p[0])} {n(p[1])}q{n(nx*-16-8)} {n(ny*-16)} {n(nx*-26-20)} {n(ny*-26+4)}'
    sp = ''
    for i, (x, y) in enumerate([(610, 222), (684, 190), (762, 176), (840, 172), (912, 184)]):
        t = (x - 26 + i * 5, y - (44, 58, 64, 56, 40)[i]); at = lambda u, s: (x + (t[0] - x) * u + s * 12 * (1 - u), y + 8 + (t[1] - y - 8) * u)
        sp += f'<path d="{pts([at(0,1), t, at(0,-1)])}" fill="{BONE}"/><path d="{pts([at(.1,1), at(.36,1), at(.36,-1), at(.1,-1)])}{pts([at(.56,1), at(.78,1), at(.78,-1), at(.56,-1)])}" fill="{INK}"/>'
    inn = f'<path d="{path}" fill="url(#cb)"/><path d="{path}" fill="none" stroke="#3b2a22" stroke-opacity=".5" stroke-width="54" transform="translate(16 -26)"/>'
    inn += f'<path d="{smooth([(560,300),(650,250),(790,222),(920,232),(960,290),(900,360),(780,410),(650,410),(580,370)])}" fill="#f7e3b8" fill-opacity=".38"/>'
    for x, y, a in ((620, 372, 20), (700, 404, 4), (856, 384, -22)):   # mitochondria
        inn += f'<g transform="translate({x} {y}) rotate({a})"><ellipse rx="34" ry="15" fill="#a8653f" stroke="#5d3524" stroke-width="2.4"/><path d="M-24 0q4 -14 8 0t8 0t8 0t8 0t8 0t8 0" fill="none" stroke="#f0c690" stroke-width="2.6"/></g>'
    inn += '<path d="' + ''.join(f'M{n(r.uniform(560, 960))} {n(r.uniform(330, 440))}h0' for _ in range(46)) + '" stroke="#5d3524" stroke-width="6" stroke-linecap="round" stroke-opacity=".6"/>'
    inn += ''.join(f'<path d="M{x} {y}l{q} {w}" stroke="#3a2618" stroke-width="11" stroke-linecap="round"/>' for x, y, q, w in ((556, 300, -6, 8), (590, 330, 9, 4), (574, 262, 8, -5), (900, 206, 10, 4), (960, 340, -4, 9), (930, 372, -8, 6), (640, 336, 9, 4), (548, 352, 5, 7)))
    inn += signature(728, 268, 66, 1, -.1, '#3a2618', DAWN)
    lip = ''.join(f'M{n(x)} {n(y)}h0' for x, y in [p[:2] for p in dense(o + [o[0]], 9)])
    eye = f'<g class="blink"><circle cx="934" cy="276" r="37" fill="{INK}"/><circle cx="934" cy="276" r="28" fill="{DAWN}"/><circle cx="934" cy="276" r="28" fill="none" stroke="#c98a45" stroke-width="5"/><ellipse cx="937" cy="276" rx="7.5" ry="24" fill="{INK}"/><circle cx="946" cy="264" r="6.5" fill="#fff"/></g>'
    b += f'<g class="swim"><path d="{cil}" fill="none" stroke="#d9b27c" stroke-width="3" stroke-linecap="round"/>{tl}{sp}<g clip-path="url(#c)">{inn}<path d="{path}" fill="none" stroke="#fff6dc" stroke-width="12" stroke-opacity=".7" transform="translate(-5 8)" stroke-dasharray="620 2000" stroke-dashoffset="-1010"/></g><path d="{path}" fill="none" stroke="#5d3e2a" stroke-width="9"/><path d="{lip}" stroke="{BONE}" stroke-width="5.5" stroke-linecap="round"/>{eye}</g>'
    b += '<g fill="none" stroke="#d8fff0" stroke-width="1.8" class="rise">' + ''.join(f'<circle cx="{x}" cy="{y}" r="{q}" stroke-opacity=".55"/>' for x, y, q in ((1066, 210, 7), (1084, 176, 4), (1058, 150, 10), (1310, 220, 6), (420, 250, 6), (436, 226, 3.5))) + '</g>'
    # weed in the foreground
    w = ''
    for x, h in ((40, 330), (92, 250), (150, 170), (1470, 220), (1524, 320), (1580, 390)):
        p = [(x + 16 * math.sin(i * 1.1 + x), 720 - h * i / 6, 15 - i * 2) for i in range(7)]; w += smooth(tube(p))
    b += f'<path d="{w}" fill="#041012"/><path d="{smooth([(-40,560),(120,600),(330,640),(600,676),(900,690),(1200,676),(1440,630),(1660,560),(1700,820),(-60,820)])}" fill="#050f10"/>'
    panel('cell', d, zoom(m, 448, b), '.swim{animation:s 9s ease-in-out infinite alternate}@keyframes s{from{transform:translateY(-5px)}to{transform:translateY(6px)}}.rise{animation:r 11s ease-in-out infinite alternate}@keyframes r{to{transform:translateY(-26px)}}', m)

# ================================================================ 2 creature
# three quarters from the front, low to the ground, weight on three feet
PROWL = [(-392, -330, 6), (-344, -322, 13), (-282, -304, 22), (-212, -290, 36), (-138, -284, 53), (-58, -280, 65), (24, -278, 72), (98, -294, 68), (152, -334, 53), (188, -392, 40), (212, -450, 33), (240, -500, 31)]
def grazer(x, y, k, face=1, up=False, lit='#c9d98a', shade='#3f5a34'):
    """A round, small-eared grazer of the valley, far off."""
    B = [(-92, -58), (-80, -98), (-36, -124), (20, -122), (62, -100), (78, -66), (58, -36), (0, -28), (-64, -32)]; H_ = [(56, -112), (74, -146), (102, -150), (126, -128), (128, -112), (104, -100), (76, -84)] if up else [(58, -90), (80, -92), (104, -66), (118, -36), (106, -26), (84, -38), (64, -54)]
    e = (84, -148) if up else (78, -90); g = ''.join(f'<path d="M{q} -44l-4 44h24l0 -44Z" fill="{shade}"/>' for q in (-62, -30, 22, 48))
    return f'<g transform="translate({x} {y}) scale({k*face} {k})">{g}<path d="{smooth(B)}{smooth(H_)}" fill="{shade}"/><path d="{smooth([(u*.9+8*face, v*.93-14) for u, v in B])}" fill="{mix(shade, lit, .35)}"/><path d="{smooth(B[1:6], False)}M{H_[0][0]} {H_[0][1]}L{H_[1][0]} {H_[1][1]}L{H_[2][0]} {H_[2][1]}" fill="none" stroke="{lit}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><ellipse cx="{e[0]}" cy="{e[1]}" rx="6" ry="13" fill="{shade}" stroke="{lit}" stroke-width="4"/></g>'
def creature(m=False):
    X, Y, s = (356, 744, .92) if m else (640, 628, .93)
    d = grad('s', [(0, '#5e9bb5'), (.42, '#b9d6c4'), (.72, '#fbeeb8')]) + glow('g', '#fff6cf', 1) + grad('v1c', [(0, '#a3a184'), (1, '#93a777')]) + grad('hz', [(0, '#fbeeb8', 0), (.55, '#fbeeb8', .75), (1, '#fbeeb8', 0)])
    pd, p = place('v1', '#efe0b0', '#6c7a68', '#56634f', '#a9b48f'); d += pd
    b = rect('url(#s)') + '<circle cx="1330" cy="96" r="460" fill="url(#g)"/><circle cx="1330" cy="96" r="38" fill="#fffdf0"/>'
    b += ''.join(f'<path d="{smooth([(x-w,y),(x-w*.5,y-13),(x,y-19),(x+w*.6,y-11),(x+w,y),(x,y+5)])}" fill="#fff" fill-opacity="{o}"/>' for x, y, w, o in ((300, 66, 130, .5), (430, 84, 80, .4), (1010, 48, 100, .55)))
    b += f'<g transform="translate(0 56)">{p}</g>' + canopy(452, '#9cb276', 5, 10, 20) + '<rect x="-20" y="410" width="1660" height="90" fill="url(#hz)"/>' + canopy(480, '#6a8d4c', 6, 16, 30) + canopy(502, '#456b36', 7, 20, 38) + rect('#456b36', 560, 150)
    # a long meadow, seen from down in it
    f = lambda x: 524 + 9 * math.sin(x / 240 + 1); b += f'<path d="{hill(f)}" fill="#a9d95f"/><path d="{hill(lambda x: f(x) + 26 + 6*math.sin(x/90))}" fill="#7cbc45"/><path d="{hill(lambda x: f(x) + 62 + 8*math.sin(x/130+2))}" fill="#4c8a2f"/>'
    b += '<path d="M1090 524C1150 530 1200 536 1180 546S1090 566 1130 584S1290 612 1330 720H1560C1480 620 1300 600 1230 580S1290 556 1290 544S1190 526 1110 522Z" fill="#dff0dc"/><path d="M1160 536q40 4 60 8M1170 572q40 14 80 22M1300 616q50 20 80 50" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" class="twinkle"/>'
    b += ''.join(f'<path d="M{x-60*k:.0f} {y}q-90 6 -150 10q90 8 190 -4Z" fill="#2f5a22" fill-opacity=".5"/>' for x, y, k in ((1330, 570, .7), (1236, 546, .44), (1424, 550, .5)))
    gz = grazer(1236, 546, .44, 1) + grazer(1424, 550, .5, -1) + grazer(1330, 570, .7, -1, True)
    b += f'<g transform="translate(-116 4)">{gz}</g>' if m else gz
    b += blades(0, '#cdf07e', 11, 170, (10, 26), slope=lambda x: f(x) + 6) + blades(0, '#5c9c35', 12, 170, (14, 36), slope=lambda x: f(x) + 40)
    if m: b = f'<g transform="translate(-250 0)">{b}</g>'
    b = zoom(m, 345, b)
    # the nest it is standing over
    def nest(x, y, k):
        r = random.Random(3); o = f'<g transform="translate({x} {y}) scale({k})"><ellipse cx="0" cy="12" rx="150" ry="26" fill="#16320f" fill-opacity=".8"/><path d="M-128 -22Q0 -54 128 -22L112 14Q0 34 -112 14Z" fill="#7a5a30"/>'
        def egg(cx, cy, rot, h=1): return f'<g transform="translate({cx} {cy}) rotate({rot}) scale({h})"><path d="M0 -52C26 -52 38 -14 38 6C38 30 20 42 0 42C-20 42 -38 30 -38 6C-38 -14 -26 -52 0 -52Z" fill="#b9a888"/><path d="M6 -50C28 -46 38 -12 38 6C38 26 24 38 8 40C-14 34 -22 10 -16 -14C-12 -34 -4 -48 6 -50Z" fill="#fbf3dd"/><path d="M-8 -20l6 5M14 -6l7 -2M-4 12l5 6M18 18l5 -3M4 -34l5 1" stroke="{INK}" stroke-opacity=".75" stroke-width="7" stroke-linecap="round"/></g>'
        o += egg(-34, -44, -14) + egg(38, -46, 10, 1.05)
        for col, w, q in (('#5a3f20', 9, 26), ('#c99a52', 6, 34), ('#f3d58e', 4, 22)):
            t = ''
            for _ in range(q): u = r.uniform(-122, 96); v = -16 + 26 * (1 - (u / 130) ** 2) + r.uniform(-16, 8); t += f'M{n(u)} {n(v)}l{n(r.uniform(24, 58))} {n(r.uniform(-15, 13))}'
            o += f'<path d="{t}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>'
        return o + '</g>'
    b += f'<path d="{smooth([(X-430*s, Y-8), (X-160*s, Y-26), (X+120*s, Y-14), (X+240*s, Y+6), (X+40*s, Y+30), (X-300*s, Y+22), (X-520*s, Y+14)])}" fill="#1f4417" fill-opacity=".8"/>'
    r = Rig('b', light=(.84, -.54), lit='#efd49c', shade='#9a6c46', deep='#3f2a1c', rim='#fffbe2', spots='#3a2618', soft=17, rw=8, far=.42); B = PROWL
    # far side: hind leg pushing off, forefoot lifted in mid step
    r.limb([(-90, -290, 30), (-62, -222, 48), (-22, -160, 35), (-34, -104, 21), (-76, -56, 15), (-74, -22, 13)], far=True); r.foot(-70, -14, far=True, k=.92)
    r.limb([(142, -318, 24), (178, -254, 31), (222, -206, 21), (232, -150, 15), (206, -112, 12), (200, -100, 12)], far=True); r.paw(202, -94, 1.95, far=True, k=.92, bend=-.5, spread=.26)
    r.spines(B, (.37, .45, .53, .61, .69), (46, 62, 68, 60, 44), .3, .92, 12)
    chest = smooth([(118, -346), (160, -356), (196, -410), (222, -440), (232, -400), (206, -330), (160, -262), (100, -236), (92, -276)])
    r.part(tube(B), f'<path d="{chest}" fill="{BONE}" fill-opacity=".5"/>' + r.belly(B, .3, .62, -.86, 30, .4) + r.coat(B, .08, .97, (.74, .42, .1, -.24), .034, (.36, .66, -.1, .66), 13))
    r.limb([(-168, -300, 28), (-158, -246, 60), (-116, -176, 47), (-88, -124, 29), (-108, -78, 19), (-140, -42, 15), (-134, -12, 14)]); r.foot(-128, 0)
    r.out += r.rings(B, .47, .26, 47)
    r.limb([(76, -330, 26), (92, -268, 43), (110, -194, 29), (98, -128, 20), (92, -66, 14), (102, -14, 14)]); r.forefoot(108, 12, k=.98)
    r.head_to(240, -500, -.1, 1.04)
    d += r.defs; b += r.put(X, Y, s)
    b += nest(*((566, 764, .95) if m else (934, 634, .95)))
    # down among the stems
    g = lambda x: 668 + 10 * math.sin(x / 150 + .6)
    fg = blades(0, '#2f6420', 13, 90, (20, 52), slope=lambda x: g(x) - 6) + f'<path d="{hill(g)}" fill="#10220c"/>' + blades(0, '#10220c', 14, 230, (22, 76), slope=lambda x: g(x) + 10) + blades(720, '#0b1808', 21, 34, (150, 330), 1440, 1640) + blades(720, '#0b1808', 22, 20, (120, 260), -30, 130)
    fg += ''.join(f'<path d="M{x} 720Q{x+q*.3:.0f} {y+130} {x+q} {y}" stroke="#0b1808" stroke-width="5" fill="none"/><path d="M{x+q} {y}' + ''.join(f'm0 0l{-13 if i % 2 else 13} -9m{13 if i % 2 else -13} -3' for i in range(9)) + '" stroke="#0b1808" stroke-width="8" stroke-linecap="round" fill="none"/>' for x, q, y in ((1486, -34, 420), (1532, 20, 370), (1580, -20, 450), (60, 26, 470)))
    b += zoom(m, 345, fg)
    if m: b += '<path d="M0 836H800V860H0Z" fill="#10220c"/>'
    panel('creature', d, b, '', m)

# ================================================================ 4 realm
def spine_tower(x, y, w, h, stone, lit, band, win='#ffd58a'):
    """A tower shaped like the animal's own banded spines."""
    at = lambda t, s: (x + s * w * (1 - t * .62) + h * .02 * t, y - h * t)
    o = f'<path d="{pts([at(0,-1), at(.78,-1), (x+h*.02, y-h*1.16), at(.78,1), at(0,1)])}" fill="{stone}"/><path d="{pts([at(0,.15), at(.78,.15), (x+h*.02, y-h*1.16), at(.78,1), at(0,1)])}" fill="{lit}"/>'
    o += ''.join(f'<path d="{pts([at(t,-1.02), at(t+.09,-1.02), at(t+.09,1.02), at(t,1.02)])}" fill="{band}"/>' for t in (.34, .6))
    o += f'<path d="{pts([at(.78,-1.25), at(.82,-1.25), at(.82,1.35), at(.78,1.35)])}" fill="{band}"/>'
    return o + '<path d="' + ''.join(f'M{n(at(t,s)[0])} {n(at(t,s)[1])}v{n(h*.035)}' for t, s in ((.16, -.4), (.2, .4), (.5, -.2), (.52, .5), (.72, 0))) + f'" stroke="{win}" stroke-width="{n(max(3, w*.16))}" stroke-linecap="round"/>'
def houses(x0, x1, y, seed, wall, lit, roof, win, s=1):
    r = random.Random(seed); o = ''; a = b = c = e = ''; x = x0
    while x < x1:
        w = r.uniform(26, 46) * s; h = r.uniform(24, 58) * s; q = y(x) if callable(y) else y; t = r.uniform(12, 24) * s
        a += pts([(x, q + 30), (x, q - h), (x + w, q - h), (x + w, q + 30)]); b += pts([(x + w * .62, q + 30), (x + w * .62, q - h), (x + w, q - h), (x + w, q + 30)])
        c += pts([(x - 4, q - h), (x + w * .5, q - h - t), (x + w + 4, q - h)])
        for i in range(r.randint(1, 3)): e += f'M{n(x+w*r.uniform(.2,.75))} {n(q-h*r.uniform(.25,.75))}v{n(5*s)}'
        x += w * r.uniform(.86, 1.05)
    return f'<path d="{a}" fill="{wall}"/><path d="{b}" fill="{lit}"/><path d="{c}" fill="{roof}"/><path d="{e}" stroke="{win}" stroke-width="{4*s:.1f}" stroke-linecap="round"/>'
PM = 860 / 700
def zoom(m, dx, s, dy=0): return f'<g transform="scale({PM:.4f}) translate({-dx} {dy})">{s}</g>' if m else s
FIRE = '<path d="M-60 0C-90 -60 -48 -90 -42 -134C-18 -110 -14 -90 -16 -74C4 -110 -4 -160 18 -194C20 -144 60 -120 52 -74C64 -84 68 -96 68 -106C92 -60 76 -20 58 0Z" fill="#e5482f"/><path d="M-42 0C-54 -38 -28 -54 -24 -84C-8 -66 -6 -54 -6 -44C8 -70 6 -100 18 -124C22 -90 44 -70 38 -42C44 -46 48 -52 50 -58C56 -32 50 -12 40 0Z" fill="#f79a4b"/><path d="M-22 0C-26 -24 -8 -32 -4 -54C4 -38 12 -50 14 -66C26 -40 34 -20 22 0Z" fill="#fff0c4"/>'

# ================================================================ 3 band: low, by torchlight
def band(m=False):
    X, Y, s = (285, 782, .92) if m else (744, 646, .8)
    fx, fy = X + 440 * s, Y - 616 * s
    d = grad('s', [(0, '#0a0d1a'), (.6, '#1d1626'), (1, '#4a2026')]) + glow('g', '#ff8a4a', .9) + grad('v1c', [(0, '#3a2830'), (1, '#4c2422')])
    pd, p = place('v1', '#8a5a54', '#1c1420', '#0e0a14', '#2a1c28'); d += pd
    def hut(x, y, k, mark=False, flip=1):
        o = f'<g transform="translate({x} {y}) scale({k*flip} {k})"><path d="M-150 0L-560 34L-300 40L150 0Z" fill="#0d0607" fill-opacity=".7"/><path d="M-150 0C-140 -120 -70 -190 0 -196C70 -190 140 -120 150 0Z" fill="#43221f"/><path d="M-10 -196C70 -190 140 -120 150 0L62 0C62 -90 30 -160 -10 -196Z" fill="#c4633a"/>'
        o += ''.join(f'<path d="M{a} 6C{a*.94:.0f} -110 {a*.5:.0f} -190 {a*.06-8:.0f} -226" fill="none" stroke="{BONE}" stroke-opacity="{q}" stroke-width="10" stroke-linecap="round"/>' for a, q in ((-150, .3), (-92, .4), (-34, .5), (92, .9), (150, 1)))
        return o + '<path d="M-60 0C-60 -60 -40 -92 -22 -94C0 -90 12 -50 12 0Z" fill="#120a0c"/>' + (signature(8, -118, 32, 1, .5, INK, DAWN) if mark else '') + '</g>'
    # a huge shadow of the animal on the wall behind
    def pose(r):
        r.limb([(-60, -210, 30), (-48, -170, 54), (6, -120, 46), (44, -84, 29), (14, -54, 18), (-26, -38, 14), (-22, -14, 12)], far=True); r.foot(-18, -6, far=True)
        r.limb([(130, -350, 20), (148, -270, 26), (176, -190, 18), (164, -110, 12), (176, -20, 11)], far=True); r.forefoot(180, 0, far=True)
        r.spines(RISING, (.3, .39, .48, .57, .66, .75), (38, 54, 62, 58, 46, 34))
        r.part(tube(RISING), r.belly(RISING, .3, .92) + r.coat(RISING, .1, .97, hold=(.36, .66, -.1, .7)))
        r.limb([(-118, -190, 30), (-100, -160, 62), (-42, -112, 54), (2, -78, 34), (-28, -50, 21), (-74, -34, 15), (-70, -14, 13)]); r.foot(-66, 0)
        r.add(r.rings(RISING, .53, .26, 46))
    f = Rig('f', flat='#07040a'); pose(f); f.head(262, -584, .12); f.limb([(110, -350, 16), (140, -330, 27), (215, -285, 20), (270, -280, 16), (330, -330, 12), (392, -404, 11)]); f.out += '<path d="M352 -200L440 -616" stroke="#07040a" stroke-width="16"/>'
    b = zoom(m, 470, rect('url(#s)') + stars(8, 120, 330) + f'<g transform="translate(0 78)">{p}</g>')
    sx, sy = (X - 190 * s, Y - 66) if not m else (X - 60, Y - 80); sh = f'<g opacity=".62" transform="translate({n(sx - 150*s)} {n(sy)}) skewX(6) scale({s*.88:.2f})">{f.out}</g>'
    if m: sh = f'<g transform="translate(470 0) scale({1/PM:.4f})">{sh}</g>'   # a shadow falls on rock, never on the sky
    b += zoom(m, 470, f'<g transform="translate(0 78)"><g clip-path="url(#v1w)"><g transform="translate(0 -78)">{sh}</g></g></g>')
    b += zoom(m, 470, canopy(540, '#1a0f16', 6, 18, 38))
    fl = Y - 74
    b += f'<path d="{hill(lambda x: fl + ((x - fx) / 520) ** 2 * 9)}" fill="#4d231c"/><ellipse cx="{n(fx-60)}" cy="{fl+66}" rx="560" ry="74" fill="#d9733d" fill-opacity=".5"/><circle cx="{n(fx)}" cy="{n(fy-40)}" r="{430 if not m else 400}" fill="url(#g)"/>'
    H = ((70, 26, .4, 0, 1), (690, 30, .34, 0, -1)) if m else ((250, 30, .5, 0, 1), (440, 16, .36, 0, 1), (1500, 22, .46, 0, -1), (1322, 34, .7, 1, -1))
    b += ''.join(hut(x, fl + y, k, mk, q) for x, y, k, mk, q in H)
    if m: b += hut(560, fl + 34, .5, True, 1)
    warm = dict(light='#e9a566', dark='#5c2e22', deep='#2a1512', spots='#2a1512', rim='#ffd9a0', far=.6, spines=4, sign=False)
    for u, x, g, h, fc, nk in ((('p', 640, 48, 50, -1, .1), ('q', 730, 60, 62, -1, .3)) if m else (('p', 384, 48, 60, 1, .1), ('q', 1200, 52, 60, -1, .2), ('r', 1462, 64, 84, -1, -.2), ('t', 1262, 66, 42, -1, .3), ('v', 476, 44, 44, 1, .3))):
        q = beast(u, 0, fl + g, h, nk, **warm); d += q[0]; b += f'<g transform="translate({x} 0) scale({fc} 1)">{q[1]}</g>'
    b += f'<path d="{smooth([(X-430*s, Y-4), (X-100*s, Y-20), (X+200*s, Y-12), (X+240*s, Y+4), (X, Y+16), (X-560*s, Y+20)])}" fill="#120707" fill-opacity=".85"/>'
    r = Rig('b', light=(.92, -.4), lit='#f2ae6c', shade='#542a24', rim='#fff0c0', soft=17, rw=7); pose(r)
    # crest and paint, then the torch in its grip
    r.head(262, -584, .12); hp = r.hp
    for i, (u, v, L) in enumerate(((-14, -30, 78), (0, -40, 100), (16, -46, 84))):
        x, y = hp(u, v); ex, ey = hp(u - L * .95, v - L * .8); mx, my = hp(u - L * .2, v - L * .75); r.out += f'<path d="M{n(x)} {n(y)}Q{n(mx)} {n(my)} {n(ex)} {n(ey)}Q{n(mx+18)} {n(my+18)} {n(x+10)} {n(y+4)}Z" fill="{(EMBER, BONE, EMBER)[i]}"/>'
    a, e = hp(36, -30), hp(66, 16); r.out += f'<path d="M{n(a[0])} {n(a[1])}L{n(e[0])} {n(e[1])}" stroke="{EMBER}" stroke-width="8" stroke-linecap="round" stroke-dasharray="1 15"/>'
    r.out += f'<path d="M352 -200L440 -612" stroke="#2a1512" stroke-width="15" stroke-linecap="round"/><path d="M356 -202L443 -606" stroke="#f0a860" stroke-width="4" stroke-linecap="round"/><path d="M430 -566L442 -622" stroke="{BONE}" stroke-width="22"/><path d="M426 -572l22 4M429 -588l22 4M433 -604l22 4" stroke="#7a4a30" stroke-width="4"/><g class="fire" transform-origin="444 -616"><g transform="translate(442 -612) scale(.62 .6)">{FIRE}</g></g>'
    r.limb([(110, -350, 16), (140, -330, 27), (215, -285, 20), (270, -280, 16), (330, -330, 12), (388, -396, 11)]); r.grip(396, -409, -1.36, k=1.12, shaft=(('#2a1512', 15, 0), ('#f0a860', 4, 4)))
    d += r.defs; b += r.put(X, Y, s)
    b += f'<path class="twinkle" d="M{n(fx-40)} {n(fy-60)}h0M{n(fx+36)} {n(fy-30)}h0M{n(fx+60)} {n(fy+70)}h0M{n(fx-66)} {n(fy+30)}h0M{n(fx+90)} {n(fy-10)}h0" stroke="#ffb066" stroke-width="5" stroke-linecap="round"/>'
    # near the lens: grass, out of the light
    b += zoom(m, 470, f'<path d="{hill(lambda x: 676 + 9*math.sin(x/170))}" fill="#0c0506"/>' + blades(0, '#0c0506', 15, 190, (16, 60), slope=lambda x: 684 + 9*math.sin(x/170)) + blades(720, '#070304', 16, 26, (120, 260), 1420, 1620) + blades(720, '#070304', 17, 18, (100, 230), -20, 120))
    if m: b += '<path d="M0 820H800V860H0Z" fill="#0c0506"/>'
    panel('band', d, b, '.fire{animation:f 3.4s ease-in-out infinite alternate}@keyframes f{from{transform:scale(1)}to{transform:scale(.95,1.07)}}', m)

# ================================================================ 4 realm: from behind, over its own valley
def realm(m=False):
    gold = '#f0b45a'; X, Y, s = (236, 838, .96) if m else (610, 664, .84); vx = 1086; r = random.Random(12)
    d = grad('s', [(0, '#5d6a92'), (.3, '#c98f86'), (.58, '#ffdca0')]) + glow('g', '#fff1c4', 1) + grad('v1c', [(0, '#c08f7c'), (1, '#e0b088')]) + grad('hz', [(0, '#ffe3ae', 0), (.5, '#ffe3ae', .85), (1, '#ffe3ae', 0)]) + grad('fl', [(0, '#ffe3ae', .7), (1, '#ffe3ae', 0)])
    pd, p = place('v1', '#f3c79a', '#94675f', '#7b524f', '#d8ab8c'); d += pd
    b = rect('url(#s)') + f'<circle cx="{vx}" cy="318" r="430" fill="url(#g)"/><circle cx="{vx}" cy="318" r="50" fill="#fffbe6"/>'
    b += ''.join(f'<path d="{smooth([(x-w,y),(x-w*.4,y-9),(x+w*.5,y-7),(x+w,y),(x,y+4)])}" fill="#ffe3bd" fill-opacity=".6"/>' for x, y, w in ((300, 74, 170), (980, 58, 130), (1290, 40, 150)))
    b += f'<g transform="translate(0 8) scale(1 .88)">{p}</g>' + canopy(400, '#c79a72', 5, 8, 16, amp=5)
    # the valley floor in perspective: a patchwork of fields running to the pass
    b += rect('#b98f45', 404, 300); rows = [404, 418, 438, 466, 504, 556, 626, 712]; pal = ('#d9ab56', '#b3933f', '#8f8a40', '#c98f45', '#a9a14e'); hat = ''
    P = lambda u, y: (vx + u * (y - 388), y + (y - 400) * .06 * math.sin(u * 1.7 + y * .05))
    for j in range(len(rows) - 1):
        y0, y1 = rows[j], rows[j + 1]; u = -34 + r.random()
        while u < 20:
            w = r.uniform(1.0, 2.1); a, b2, c, e = P(u, y0), P(u + w, y0), P(u + w, y1), P(u, y1)
            if c[0] > -30 and e[0] < 1650:
                b += f'<path d="{pts([a, b2, c, e])}" fill="{mix("#f2cf90", r.choice(pal), min(1, .3 + j * .15))}" stroke="#f7dc9c" stroke-opacity=".6" stroke-width="{n(.8+j*.35)}"/>'
                for q in range(1, 6): t = u + w * q / 6; g, h = P(t, y0 + (y1 - y0) * .1), P(t, y1 - (y1 - y0) * .1); hat += f'M{n(g[0])} {n(g[1])}L{n(h[0])} {n(h[1])}'
            u += w
    b += f'<path d="{hat}" stroke="#5f4a2a" stroke-opacity=".34" stroke-width="1.8"/>'
    riv = [(vx, 398, 3), (1110, 414, 6), (1066, 436, 9), (1130, 466, 14), (1090, 508, 21), (1010, 566, 32), (1080, 650, 52), (1190, 740, 80)]
    b += f'<path d="{smooth(tube(riv))}" fill="#ffeec2"/><path d="{smooth([(x-q*.5, y) for x, y, q in riv], False)}" stroke="#e7b777" stroke-width="3" fill="none" stroke-opacity=".7"/>'
    # the city, small, far below
    for x0, x1, y, sd, k in ((1180, 1450, 470, 3, .34), (1150, 1500, 492, 4, .42), (1140, 1470, 520, 5, .52)):
        b += houses(x0, x1, y, sd, '#a8705a', '#ffd9a0', '#7a463e', '#ffe9b0', k)
        if sd == 3:
            for x, w, h in ((1206, 13, 104), (1254, 15, 146), (1306, 17, 178), (1358, 15, 142), (1404, 12, 98)): b += spine_tower(x, 494, w, h, '#8d5a4e', '#ffd49a', '#4a2c2c', '#ffe9b0')
    b += '<path d="M1132 536Q1300 560 1490 532L1490 546Q1300 576 1132 550Z" fill="#8d5a4e"/><path d="M1132 536Q1300 560 1490 532" stroke="#ffd9a0" stroke-width="3" fill="none"/>'
    b += '<rect x="-20" y="392" width="1660" height="70" fill="url(#hz)"/><path d="M600 424q40 -9 90 0t120 0M1210 452q50 -8 120 2t150 -4M870 470q60 -8 120 0" stroke="#fff3d2" stroke-width="7" stroke-opacity=".5" fill="none" stroke-linecap="round"/>'
    b += '<path d="M1176 236q9 -9 17 0q8 -9 17 0M1226 216q7 -7 13 0q6 -7 13 0M1150 262q6 -6 11 0q5 -6 11 0" fill="none" stroke="#5a3a3c" stroke-width="2.6" stroke-linecap="round"/>'
    b = zoom(m, 772, b)
    # the height it stands on, in its own shadow
    L = [(-40, Y - 40), (X - 330 * s, Y - 26), (X - 160 * s, Y - 6), (X, Y), (X + 190 * s, Y - 4), (X + 262 * s, Y + 10)]
    b += f'<path d="{pts(L + [(X+290*s, Y+44), (X+278*s, Y+90), (X+320*s, Y+140), (-40, Y+240)])}" fill="#3a2326"/><path d="{pts(L, False)}" fill="none" stroke="#f3bd84" stroke-width="5" stroke-linejoin="round"/><path d="M{n(X-120*s)} {Y+16}l60 6M{n(X+60*s)} {Y+20}l110 4M{n(X+150*s)} {Y+36}l60 6M{n(X-300*s)} {Y+12}l90 8" stroke="#1d1013" stroke-width="5" stroke-linecap="round"/>'
    K = lambda *q: [(X + x * s, Y + y * s) for x, y in q]
    b += f'<path d="{pts(K((-420, 40), (-372, -96), (-318, -168), (-286, -258), (-222, -286), (-160, -274), (-132, -196), (-104, -120), (-96, 30)))}" fill="#2c1a1e"/><path d="{pts(K((-222, -286), (-160, -274), (-132, -196), (-104, -120), (-96, 20), (-150, 20), (-168, -110), (-204, -190)))}" fill="#7a4a40"/><path d="{pts(K((-286, -258), (-222, -286), (-204, -190), (-250, -120), (-318, -168)))}" fill="#472b2d"/><path d="{pts(K((-318, -168), (-286, -258), (-222, -286), (-160, -274), (-132, -196), (-104, -120), (-96, 16)), False)}" fill="none" stroke="#f3bd84" stroke-width="4.5" stroke-linejoin="round"/>'
    # the animal from behind: spine down the middle, tail towards us
    k = Rig('b', light=(.85, -.52), lit='#dca56c', shade='#6b3f35', deep='#2c1719', rim='#fff2c8', spots='#321d18', soft=-10, rw=8, far=.35); k.soft = 15
    k.limb([(22, -470, 22), (74, -446, 27), (152, -394, 17), (190, -416, 13), (214, -440, 12)], far=False)
    B = [(4, -140, 24), (4, -176, 62), (2, -236, 90), (-2, -310, 86), (-2, -380, 74), (4, -446, 62), (14, -506, 43), (24, -560, 32), (34, -606, 28), (50, -650, 27)]
    T = [(4, -300, 40), (0, -232, 54), (-10, -172, 50), (-34, -118, 42), (-92, -54, 31), (-172, -18, 22), (-258, -8, 14), (-340, -20, 7)]
    for q in (1, -1):
        k.limb([(q * 40, -262, 30), (q * 72, -216, 60), (q * 98, -150, 48), (q * 92, -100, 28), (q * 78, -62, 18), (q * 86, -18, 16)]); fx = q * 92
        k.part([(fx - 22, -14), (fx - 26, 8), (fx - 8, 16), (fx + 14, 16), (fx + 30, 8), (fx + 24, -14), (fx, -24)], soft=5, rw=3)
    tw = lambda t: -.3 + 1.0 * (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (t - .42) / .5)))   # where the ridge runs: it winds round the neck as the head turns
    rows = ['', '']
    for j, v0 in enumerate((-1.1, -.76, -.42, .42, .78, 1.12, 1.46)):
        q = .13 + (j % 2) * .025
        while q < .97:
            v = tw(q) + v0 + k.rnd.uniform(-.07, .07)
            if -.95 < v < .95 and not (q < .66 and v0 > .3 and v > .02): x, y, a, _ = k.at(B, q, v); a2 = a - 1.15 * (q > .5) * min(1, (q - .5) / .2); rows[j % 2] += k.spot(x, y, a2 + k.rnd.uniform(-.3, .3), k.rnd.uniform(4, 9))
            q += .047 * k.rnd.uniform(.85, 1.2)
    fold = lambda t0, v0, t1, v1, w, o, c: '<path d="' + smooth([k.at(B, t0 + (t1 - t0) * i / 5, v0 + (v1 - v0) * i / 5)[:2] for i in range(6)], False) + f'" fill="none" stroke="{c}" stroke-width="{w}" stroke-opacity="{o}" stroke-linecap="round"/>'
    folds = fold(.64, -.95, .84, .5, 12, .4, k.shade) + fold(.7, -1, .92, .7, 8, .35, k.shade) + fold(.6, -.75, .78, .3, 6, .5, '#ffe2ae') + fold(.40, .72, .60, .12, 13, .35, k.shade) + fold(.42, -.98, .6, -.62, 10, .35, k.shade)
    k.part(tube(B), folds + ''.join(f'<path d="{p}" stroke="{k.spots}" stroke-width="{w}" stroke-linecap="round" fill="none"/>' for p, w in zip(rows, (13, 11))))
    # rings on the left flank, spines down the ridge
    k.out += signature(-42, -346, 42, 1, -1.5, k.spots, DAWN)
    k.limb([(-22, -472, 20), (-70, -436, 27), (-112, -350, 16), (-148, -314, 13), (-170, -302, 12)])
    k.paw(-180, -298, 2.86, bend=-.75, k=.95)
    k.part(tube(T), k.coat(T, .3, .96, (.5, 0, -.5), .055, None, 12), fade=(4, -300, -6, -190))
    for q, h in ((.32, 60), (.42, 68), (.52, 68), (.62, 58), (.71, 46), (.79, 36), (.865, 27)):
        x, y, a, _ = k.at(B, q, tw(q)); k.spike(x, y, a + .5 - 1.35 * (tw(q) + .3), h, 12.5, gold)
    for i, (x, y, h) in enumerate(((10, -214, 46), (-8, -156, 38), (-44, -100, 30))): k.spike(x, y, -1.15 - i * .1, h, 12)
    for t in (.895, .935): a, e = k.at(B, t, 1.08), k.at(B, t, -1.08); k.out += f'<path d="M{n(a[0])} {n(a[1])}Q{n((a[0]+e[0])/2)} {n((a[1]+e[1])/2+13)} {n(e[0])} {n(e[1])}" fill="none" stroke="{gold}" stroke-width="9" stroke-linecap="round"/>'
    k.head_away(46, -650, -.05, 1.06)
    # the standard, in the wind
    fl = [(232, -738), (286, -754), (344, -730), (404, -748), (462, -738), (446, -690), (464, -640), (406, -628), (346, -606), (288, -632), (232, -616)]
    k.out += f'<path d="M226 0L232 -752" stroke="#2c1719" stroke-width="13" stroke-linecap="round"/><path d="M230 -4L236 -748" stroke="#ffd9a0" stroke-width="4"/><circle cx="232" cy="-760" r="11" fill="{gold}"/>'
    k.out += f'<g class="wind"><path d="{smooth(fl, True, 7)}" fill="#b8402f"/><path d="{smooth([(344,-730),(404,-748),(462,-738),(446,-690),(464,-640),(406,-628),(346,-606),(362,-668)], True, 7)}" fill="#e0694a"/><path d="M286 -752q-16 60 2 118M404 -746q-18 60 2 116" stroke="#7a241f" stroke-width="5" fill="none"/>{signature(344, -676, 30, 1, 0, None, "#ffd98a")}</g>'
    k.grip(229.5, -448, -1.56, k=1.1, shaft=((k.deep, 13, 0), ('#ffd9a0', 4, 4)))
    d += k.defs; b += k.put(X, Y, s) + blades(0, '#241418', 31, 70, (14, 46), -20, X + 230 * s, slope=lambda x: Y + 26)
    b += f'<path d="M-40 {Y+22}Q{X*.5:.0f} {Y+30} {X} {Y+34}L{X+250*s:.0f} {Y+60}L{X+300*s:.0f} {Y+240}H-40Z" fill="#1d1013"/>'
    panel('realm', d, b, '.wind{animation:w 5s ease-in-out infinite alternate;transform-origin:232px -680px}@keyframes w{from{transform:skewY(-2deg)}to{transform:skewY(2.5deg) scaleX(.97)}}', m)

# ================================================================ 5 industry: close, against the furnace
def industry(m=False):
    cu, lamp = '#e08a4c', '#ffd27a'; X, Y, s = (318, 806, .98) if m else (690, 664, .93); fx, fy, fr = (640, 330, 190) if m else (1196, 286, 200)
    d = grad('s', [(0, '#24333d'), (.55, '#6f6c62'), (1, '#c9925e')]) + glow('g', '#ff9a4a', 1) + '<radialGradient id="st"><stop offset="0" stop-color="#ffd9ae"/><stop offset=".5" stop-color="#ffd9ae" stop-opacity=".5"/><stop offset="1" stop-color="#ffd9ae" stop-opacity="0"/></radialGradient>' + '<radialGradient id="fu"><stop offset="0" stop-color="#fffbe0"/><stop offset=".45" stop-color="#ffd27a"/><stop offset=".8" stop-color="#f08a3c"/><stop offset="1" stop-color="#b8431f"/></radialGradient>' + grad('v1c', [(0, '#46504f'), (1, '#6a5a4a')])
    pd, p = place('v1', '#7d7a68', '#37403f', '#262d2e', '#646a60'); d += pd
    # outside, tilted: the valley at work
    o = rect('url(#s)', -200, 1100) + f'<g transform="translate(-250 40)">{p}</g>'
    r = random.Random(5); e = ''
    for y in range(230, 470, 24):
        for x in range(-240, 770, 15):
            if r.random() < .3: e += f'M{x} {y + (x % 7)}v6'
    o += f'<path d="{e}" stroke="{lamp}" stroke-width="4.5" stroke-opacity=".85"/>'
    st = ((420, 440, 150, 13), (352, 456, 212, 18), (268, 480, 292, 25), (162, 512, 390, 34), (24, 560, 520, 46)) if not m else ((410, 420, 150, 13), (348, 436, 206, 17), (270, 456, 280, 23), (176, 480, 360, 30), (64, 510, 450, 38))
    for i, (x, y, h, w) in enumerate(st):
        at = lambda t, q: (x + q * w * (1 - t * .5), y - h * t); sm = w / 30
        o += f'<path class="smoke" d="{smooth([(x-w*.4, y-h), (x-50*sm, y-h-40*sm), (x-120*sm, y-h-64*sm), (x-230*sm, y-h-70*sm), (x-120*sm, y-h-108*sm), (x-20*sm, y-h-84*sm), (x+22*sm, y-h-34*sm), (x+w*.4, y-h)])}" fill="#d9cdb4" fill-opacity=".42"/>'
        o += f'<path d="{pts([at(0,-1), at(1,-1), at(1,1), at(0,1)])}" fill="#3f3631"/><path d="{pts([at(0,.35), at(1,.35), at(1,1), at(0,1)])}" fill="{cu}"/>' + ''.join(f'<path d="{pts([at(t,-1), at(t+.11,-1), at(t+.11,1), at(t,1)])}" fill="{c}"/><path d="{pts([at(t,.35), at(t+.11,.35), at(t+.11,1), at(t,1)])}" fill="{c2}"/>' for t, c, c2 in ((.5, '#a39c8c', BONE), (.61, INK, '#4a3524'), (.72, '#a39c8c', BONE), (.83, INK, '#4a3524')))
    o += f'<path d="M-300 470H900V900H-300Z" fill="#2a2823"/>' + houses(-260, 640, 500, 12, '#25231f', '#8a6240', '#171513', lamp, 1.0)
    # crane: one long diagonal
    o += '<path d="M330 520L640 -120M372 520L672 -120" stroke="#171614" stroke-width="10"/><path d="' + ''.join(f'M{330+i*31} {520-i*64}L{372+(i+1)*30} {520-(i+1)*64}' for i in range(10)) + '" stroke="#171614" stroke-width="5"/>'
    b = f'<g transform="rotate(-7 400 350)">{o}</g>'
    # the wall of the works and the furnace mouth
    W0, H0 = (800, 860) if m else (W, H); wx = 392 if m else 742
    b += f'<path d="M{wx} -10H{W0+10}V{H0+10}H{wx-190}Z" fill="#231713"/><path d="M{wx} -10L{wx-190} {H0+10}" stroke="{cu}" stroke-width="5" stroke-opacity=".7"/>'
    b += f'<path d="' + ''.join(f'M{x} -10L{x-190} {H0+10}' for x in range(wx + 90, W0 + 300, 116)) + f'" stroke="#150d0b" stroke-width="16"/><path d="' + ''.join(f'M{x} {y}h0' for y in range(30, H0, 54) for x in range(int(wx + 64 - y * .22), W0 + 40, 116)) + f'" stroke="#5a3020" stroke-width="8" stroke-linecap="round"/>'
    b += f'<circle cx="{fx}" cy="{fy}" r="{fr*2.5:.0f}" fill="url(#g)" class="glow"/><circle cx="{fx}" cy="{fy}" r="{fr+34}" fill="#1b100d"/><circle cx="{fx}" cy="{fy}" r="{fr+34}" fill="none" stroke="#6e3a22" stroke-width="6"/><circle cx="{fx}" cy="{fy}" r="{fr}" fill="url(#fu)"/><path d="' + ''.join(f'M{n(fx+(fr+18)*math.cos(i*math.tau/16))} {n(fy+(fr+18)*math.sin(i*math.tau/16))}h0' for i in range(16)) + f'" stroke="{cu}" stroke-width="13" stroke-linecap="round"/>'
    # its mark cast into the furnace rim
    b += f'<path d="M{fx-fr*.98:.0f} {fy-26}H{fx+fr*.98:.0f}M{fx-fr*.93:.0f} {fy+70}H{fx+fr*.93:.0f}" stroke="#7a2f18" stroke-width="13"/><path d="M{fx-54} {fy-fr*.97:.0f}V{fy+fr*.97:.0f}M{fx+54} {fy-fr*.97:.0f}V{fy+fr*.97:.0f}" stroke="#7a2f18" stroke-width="13"/>'
    b += f'<g transform="translate({fx} {fy+fr+58}) scale(.9)"><path d="M-104 -36H104V40H-104Z" fill="#4a241a"/><path d="M-104 -36H104" stroke="{cu}" stroke-width="6"/>{signature(0, 2, 36, 1, 0, None, "#ffc27a")}</g>'
    steam = lambda x, y, k, o_: f'<path class="steam" d="{smooth([(x-120*k,y),(x-150*k,y-50*k),(x-90*k,y-88*k),(x-40*k,y-150*k),(x+40*k,y-132*k),(x+96*k,y-86*k),(x+160*k,y-54*k),(x+130*k,y+4*k)])}" fill="url(#st)" fill-opacity="{o_}"/>'
    b += steam(fx - 230, H0 - 20, 1.5, .5) + steam(fx + 210, H0 + 10, 2, .45)
    # the floor, lit from the furnace mouth
    b += f'<path d="M-20 {Y-34}H{W0+20}V{H0+20}H-20Z" fill="#1a110e"/><path d="M-20 {Y-34}H{W0+20}" stroke="{cu}" stroke-width="4" stroke-opacity=".8"/><path d="' + ''.join(f'M{fx+(x-fx)*.55:.0f} {Y-32}L{x} {H0+10}' for x in range(-900, W0 + 900, 120)) + f'" stroke="#4a2a1c" stroke-width="4"/><ellipse cx="{fx-60}" cy="{Y+4}" rx="{fr*1.7:.0f}" ry="26" fill="#f08a3c" fill-opacity=".38"/><path d="{smooth([(X-360*s, Y-2), (X-80*s, Y-14), (X+190*s, Y-10), (X+210*s, Y+6), (X-60*s, Y+16), (X-340*s, Y+12)])}" fill="#0a0605" fill-opacity=".8"/>'
    # machine
    pvx, pvy = X + 276 * s, Y - 96 * s
    b += f'<path d="M{pvx-96:.0f} {Y+2}V{pvy-14:.0f}Q{pvx:.0f} {pvy-92:.0f} {pvx+96:.0f} {pvy-14:.0f}V{Y+2}Z" fill="#3a221b"/><path d="M{pvx-40:.0f} {pvy-56:.0f}Q{pvx+60:.0f} {pvy-70:.0f} {pvx+96:.0f} {pvy-14:.0f}V{Y+2}" fill="none" stroke="{cu}" stroke-width="6"/>'
    k = Rig('b', light=(.9, -.42), lit='#c98a52', shade='#54302a', deep='#24130e', rim='#fff0bd', spots='#2c1811', soft=20, rw=9, far=.4)
    B = [(-352, -40, 11), (-262, -62, 25), (-172, -122, 44), (-96, -190, 68), (-22, -258, 86), (50, -334, 86), (108, -410, 74), (146, -474, 54), (170, -528, 39), (194, -574, 34), (222, -604, 32)]
    # far leg and far arm
    k.limb([(70, -262, 30), (98, -216, 58), (140, -152, 48), (156, -100, 31), (128, -58, 20), (110, -16, 17)], far=True); k.foot(118, 0, far=True)
    lev = lambda t: (276 + 84 * t, -96 - 410 * t); hx, hy = lev(.76); qx, qy = lev(.56)
    k.limb([(150, -440, 22), (202, -418, 26), (270, -400, 18), (hx - 14, hy, 12)], far=True)
    k.out += f'<path d="M276 -96L360 -506" stroke="#1b100d" stroke-width="22" stroke-linecap="round"/><path d="M281 -96L365 -506" stroke="{cu}" stroke-width="7" stroke-linecap="round"/><circle cx="361" cy="-514" r="24" fill="{EMBER}"/><circle cx="369" cy="-521" r="8" fill="#ffd0a0"/><circle cx="276" cy="-96" r="30" fill="#24130e" stroke="{cu}" stroke-width="7"/>'
    sh_ = (('#1b100d', 22, 0), (cu, 7, 5)); k.grip(hx, hy, -1.37, far=True, k=1.12, shaft=sh_)
    k.spines(B, (.27, .35, .43, .51, .59, .67, .75), (40, 56, 68, 72, 64, 52, 38), .25, .92, 14)
    chest = f'<path d="{smooth([k.at(B, .36 + .56 * i / 8, -.38)[:2] for i in range(9)] + [k.at(B, .92 - .56 * i / 8, -1.2)[:2] for i in range(9)])}" fill="#f3cf9a" fill-opacity=".62"/>' + '<path d="' + ''.join('M{} {}Q{} {} {} {}'.format(*[n(v) for q in (k.at(B, t, -.42), k.at(B, t - .012, -.72), k.at(B, t, -1)) for v in q[:2]]) for t in (.44, .5, .56, .62, .68, .74, .8)) + '" stroke="#8a5638" stroke-width="4" fill="none" stroke-opacity=".7"/>'
    k.part(tube(B), chest + k.coat(B, .08, .97, (.76, .42, .08), .034, (.36, .68, -.1, .6), 13))
    k.limb([(-34, -290, 30), (-14, -240, 70), (40, -172, 60), (72, -114, 38), (44, -72, 24), (4, -44, 18), (12, -14, 16)]); k.foot(20, 0)
    k.out += k.rings(B, .53, .22, 48)
    k.limb([(100, -408, 22), (134, -366, 32), (194, -312, 23), (262, -310, 16), (qx - 12, qy, 13)]); k.grip(qx, qy, -1.37, k=1.3, shaft=sh_)
    k.head_to(226, -606, .05, 1.12)
    d += k.defs; b += k.put(X, Y, s)
    # sparks, and the dark edge of a wheel close to us
    b += f'<path class="twinkle" d="M{fx-250} {fy+60}h0M{fx-290} {fy-60}h0M{fx-232} {fy-130}h0M{fx-262} {fy+150}h0M{fx-330} {fy+20}h0" stroke="{lamp}" stroke-width="6" stroke-linecap="round"/>'
    def wheel(x, y, R, k_):
        ps = [(x + q * math.cos((i + a) / k_ * math.tau), y + q * math.sin((i + a) / k_ * math.tau)) for i in range(k_) for a, q in ((.0, R), (.32, R), (.42, R * 1.13), (.86, R * 1.13))]
        return f'<path d="{pts(ps)}" fill="#0f0a08"/><circle cx="{x}" cy="{y}" r="{R*.72:.0f}" fill="none" stroke="#5a3020" stroke-width="7"/>'
    b += wheel(W0 - 40, H0 + 50, 130, 18)
    panel('industry', d, b, '.glow{animation:g 5s ease-in-out infinite alternate}@keyframes g{from{opacity:1}to{opacity:.78}}.steam{animation:sm 13s ease-in-out infinite alternate}@keyframes sm{to{transform:translate(-14px,-22px)}}', m)

# ================================================================ 6 space: wide, and very small in it
def ship():
    s = [(560, 262), (536, 300), (450, 326), (330, 326), (240, 300), (214, 262), (250, 226), (340, 200), (450, 200), (530, 224)]; sp = smooth(s)
    o = '<g class="ship"><path d="M206 246L-60 262L206 278Z" fill="#9cc6e0" fill-opacity=".4"/><path d="M206 252L90 262L206 272Z" fill="#fff"/><path d="M240 226L196 236V288L240 298Z" fill="#39455c"/><path d="M330 316L262 372L300 372L410 322Z" fill="#39455c"/>'
    for i, x in enumerate((290, 338, 388, 438, 484)): h = (40, 54, 60, 50, 34)[i]; o += f'<path d="M{x-13} 214L{x-24} {206-h}L{x+13} 212Z" fill="{BONE}"/><path d="M{x-16} {212-h*.35:.0f}L{x-19} {212-h*.6:.0f}L{x-5} {212-h*.6:.0f}L{x+2} {212-h*.35:.0f}Z" fill="{INK}"/>'
    o += f'<g clip-path="url(#h)"><path d="{sp}" fill="#c3cdd8"/><path d="{sp}" fill="#4a5772" transform="translate(-8 -44)"/><path d="{sp}{smooth([(x-6, y-7) for x, y in s])}" fill="#ffe9c0" fill-rule="evenodd"/><path d="M280 180V340M420 180V340M500 180V340M200 288H580" stroke="#26324a" stroke-width="2.4" stroke-opacity=".6"/></g>' + signature(384, 258, 38, 1, 0, '#1a2338', DAWN) + f'<g class="blink"><circle cx="516" cy="254" r="22" fill="{INK}"/><circle cx="516" cy="254" r="16" fill="{DAWN}"/><ellipse cx="518" cy="254" rx="4" ry="13" fill="{INK}"/><circle cx="522" cy="247" r="3.6" fill="#fff"/></g></g>'
    return f'<clipPath id="h"><path d="{sp}"/></clipPath>', o
def space(m=False):
    X, Y, s = (330, 712, .4) if m else (748, 584, .345); W0, H0 = (800, 860) if m else (W, H)
    d = grad('s', [(0, '#04060d'), (.55, '#111c33'), (.86, '#4a5578')]) + glow('g', '#f0a27c', .8) + glow('n', '#4f7fae', .42) + grad('v1c', [(0, '#56648a'), (1, '#8d8fae')])
    q = ship(); d += q[0]; pd, p = place('v1', '#a9b2cc', '#2f3a58', '#1a2338', '#5a688c', 8); d += pd
    b = rect('url(#s)', 0, H0) if not m else f'<rect width="800" height="860" fill="url(#s)"/>'
    b += '<ellipse cx="620" cy="190" rx="820" ry="170" fill="url(#n)" transform="rotate(-14 620 190)"/>' + stars(21, 460, H0 * .72)
    # five suns in the lineage's own arrangement
    cx, cy, k = (330, 112, 104) if m else (812, 156, 112); c = [(cx + a * k, cy + v * k * .9) for a, v in SIGN]
    b += f'<path d="{pts(c, False)}" fill="none" stroke="{SKY}" stroke-opacity=".6" stroke-width="2" stroke-dasharray="3 8"/>' + ''.join(f'<g transform="rotate({ro} {n(x)} {n(y)})"><ellipse cx="{n(x)}" cy="{n(y)}" rx="{w*1.9:.0f}" ry="{w*1.4:.0f}" fill="none" stroke="{DAWN}" stroke-opacity=".75" stroke-width="3.4"/></g><circle cx="{n(x)}" cy="{n(y)}" r="{w}" fill="{DAWN}"/><circle cx="{n(x)}" cy="{n(y)}" r="{w*.5:.0f}" fill="#fff6dc"/>' for (x, y), w, ro in zip(c, (11, 13, 15, 12, 10), (-14, -8, 0, 10, 20)))
    b += f'<g transform="translate({20 if m else 60} {84 if m else 70}) scale({.78 if m else .86})">{q[1]}</g>'
    # the alien valley: two cliffs, a pass, a needle, and the sun coming up through it
    hz = f'<circle cx="1084" cy="{520}" r="470" fill="url(#g)"/><circle cx="1084" cy="500" r="42" fill="#fffbe9"/><g transform="translate(0 338) scale(1 .5)">{p}</g><path d="{hill(lambda x: 552 + 8*math.sin(x/210))}" fill="#5d678c"/><path d="M1010 556q80 -8 150 0M960 572q130 -10 270 2M1040 592q60 -6 130 0" stroke="#ffe3b4" stroke-width="5" stroke-opacity=".8" stroke-linecap="round" fill="none"/><path d="{hill(lambda x: 592 + 12*math.sin(x/150+2))}" fill="#3b4668"/>'
    hz += ''.join(f'<g transform="translate({x} {y})"><ellipse rx="{w}" ry="{w*.17:.0f}" fill="#222c48"/><path d="M{-w} 0A{w} {w*.17:.0f} 0 0 0 {w} 0" fill="none" stroke="#ffe3b4" stroke-width="3" stroke-opacity=".8"/></g>' for x, y, w in ((1290, 606, 70), (1470, 590, 40), (1010, 622, 36)))
    b += f'<g transform="scale(1.0) translate(-496 116)">{hz}</g>' if m else hz
    if m: b += '<path d="M0 790H800V860H0Z" fill="#3b4668"/>'
    # the ridge under its feet
    rg = [(-40, Y + 122), (X - 420 * s * 1.6, Y + 92), (X - 460 * s, Y + 34), (X - 330 * s, Y + 8), (X - 100 * s, Y - 2), (X + 130 * s, Y), (X + 210 * s, Y + 12), (X + 300 * s, Y + 44), (X + 560 * s, Y + 66), (X + 900 * s, Y + 98), (W0 + 40, Y + 108)]
    b += f'<path d="{pts(rg + [(W0+40, H0+20), (-40, H0+20)])}" fill="#0a0f1e"/><path d="{pts(rg, False)}" fill="none" stroke="#ffe3b4" stroke-width="3.4" stroke-opacity=".85" stroke-linejoin="round"/>'
    r = Rig('b', light=(.93, -.3), lit='#e6e4e6', shade='#4d5a7c', deep='#1d2742', rim='#fff6dc', spots='#26324f', soft=20, rw=11, far=.45); B = UPRIGHT
    r.limb(shift(HAUNCH, 46, -4), far=True, w=13); r.foot(58, -4, far=True); r.limb([(84, -430, 16), (96, -404, 21), (96, -360, 17), (134, -332, 14), (172, -346, 12)], far=True, w=12); r.paw(180, -344, .25, far=True, k=.9)
    r.spines(B, (.27, .35, .43, .51, .59, .67), (50, 68, 80, 80, 68, 54), .3, .9, 16)
    r.part(tube(B), r.coat(B, .1, .9, (.66, .2, -.3), .05, (.38, .72, -.2, .7), 15))
    band_ = lambda t, w=15: (lambda a, e: f'<path d="M{n(a[0])} {n(a[1])}L{n(e[0])} {n(e[1])}" stroke="#e8a75f" stroke-width="{w}" stroke-linecap="round"/>')(r.at(B, t, .96), r.at(B, t, -.96))
    r.out += band_(.09, 12) + band_(.17, 13) + band_(.26)
    r.limb(HAUNCH, w=13); r.foot(8, 0); r.out += '<path d="M-14 -62L20 -44" stroke="#e8a75f" stroke-width="13" stroke-linecap="round"/>'
    r.out += r.rings(B, .55, .12, 47)
    r.limb([(62, -430, 16), (70, -404, 24), (62, -354, 19), (98, -318, 15), (140, -330, 12)], w=12); r.paw(148, -326, .35, k=.95)
    x, y, a, _ = r.at(B, .74, 1.5); r.out += f'<g transform="rotate({n(math.degrees(a))} {n(x)} {n(y)})"><rect x="{n(x-50)}" y="{n(y-24)}" width="100" height="60" rx="20" fill="#aab4c8" stroke="#1d2742" stroke-width="5"/><rect x="{n(x-50)}" y="{n(y-24)}" width="100" height="26" rx="13" fill="#e8a75f"/></g>'
    r.head(142, -628, -.28, 1.0); hp = r.hp
    V = [hp(48 + (u - 48) * 1.3, 2 + (v - 2) * 1.45) for u, v in FACE]
    r.out += f'<path d="{smooth(V)}" fill="#9cc6e0" fill-opacity=".2" stroke="#eaf6ff" stroke-width="7"/><path d="{smooth([hp(20,-62), hp(48,-64), hp(80,-50)], False)}" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round"/>' + band_(.945, 19)
    d += r.defs; b += r.put(X, Y, s)
    b += f'<path d="{" ".join(f"M{n(X-(150+i*66)*s*1.2)} {n(Y+9+i*3.6)}h7" for i in range(3))}" stroke="#3b4668" stroke-width="5" stroke-linecap="round"/>'
    panel('space', d, b, '.ship{animation:sh 12s ease-in-out infinite alternate}@keyframes sh{from{transform:translate(-6px,3px)}to{transform:translate(10px,-5px)}}', m)

# ---------------------------------------------------------------- the strand's way through the pictures. Seams meet at x = 1100 (wide) and x = 620 (phone).
WAY = dict(
    cell=[[(812, 330), (850, 352), (920, 380), (1010, 440), (1076, 540), (1100, 640), (1100, 700)]],
    creature=[[(1100, 0), (1112, 80), (1150, 220), (1134, 370), (1146, 490), (1096, 600), (1100, 660), (1100, 700)]],
    band=[[(1100, 0), (1100, 24), (1097, 50)], [(1056, 344), (1030, 474), (1046, 570), (1100, 660), (1100, 700)]],
    realm=[[(1100, 0), (1114, 80), (1166, 210), (1150, 340), (1092, 450), (1112, 530), (1062, 600), (1100, 660), (1100, 700)]],
    industry=[[(1100, 0), (1100, 50), (1066, 150), (1130, 260), (1090, 380), (1130, 520), (1096, 640), (1100, 700)]],
    space=[[(1100, 0), (1100, 40), (1126, 150), (1070, 270), (930, 306), (800, 302), (730, 336), (738, 408)]])
WAY_M = dict(
    cell=[[(444, 405), (500, 440), (560, 520), (610, 640), (620, 780), (620, 860)]],
    creature=[[(620, 0), (640, 50), (730, 140), (752, 290), (738, 440), (752, 590), (690, 740), (622, 820), (620, 860)]],
    band=[[(620, 0), (622, 30), (660, 70), (690, 100)], [(645, 438), (610, 586), (596, 690), (620, 800), (620, 860)]],
    realm=[[(620, 0), (640, 40), (720, 110), (744, 250), (752, 420), (748, 590), (670, 720), (620, 820), (620, 860)]],
    industry=[[(620, 0), (640, 50), (720, 150), (744, 300), (728, 460), (742, 620), (650, 770), (620, 860)]],
    space=[[(620, 0), (620, 40), (694, 170), (676, 320), (560, 398), (440, 402), (346, 424), (322, 496)]])
TINT = dict(cell='#63c9b4', creature=GRASS, band=EMBER, realm='#f0b45a', industry='#e08a4c', space=SKY)

if __name__ == '__main__':
    here = pathlib.Path(__file__).resolve().parent.parent
    for f in (cell, creature, band, realm, industry, space): f(); f(True)
    for k, v in OUT.items(): (here / 'img/arc' / f'{k}.svg').write_text(v); print(k, len(v))
    page = here / 'index.html'; t = page.read_text()
    for ways, cls in ((WAY, 'strand wide'), (WAY_M, 'strand tall')):
        for k, way in ways.items():
            s = ''.join(strand(w, TINT[k]) for w in way)
            t = re.sub(rf'(<svg class="{cls}" data-stage="{k}"[^>]*>).*?(</svg>)', lambda q: q[1] + s + q[2], t, flags=re.S)
    page.write_text(t)
