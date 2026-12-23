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

OUT = {}
def panel(name, defs, body, motion=''):
    css = ('.blink{animation:b 7s infinite;transform-box:fill-box;transform-origin:center}@keyframes b{0%,95%,100%{transform:scaleY(1)}97.5%{transform:scaleY(.08)}}'
           '.twinkle{animation:t 6s ease-in-out infinite alternate}@keyframes t{from{opacity:.95}to{opacity:.35}}' + motion + '@media (prefers-reduced-motion:reduce){*{animation:none!important}}')
    OUT[name] = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice"><style>{css}</style><defs>{defs}</defs>{body}</svg>\n'
def rect(fill, y=0, h=H, op=1): return f'<rect y="{y}" width="{W}" height="{h}" fill="{fill}"' + (f' fill-opacity="{op}"' if op != 1 else '') + '/>'

# ================================================================ 1 cell
def cell():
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
    panel('cell', d, b, '.swim{animation:s 9s ease-in-out infinite alternate}@keyframes s{from{transform:translateY(-5px)}to{transform:translateY(6px)}}.rise{animation:r 11s ease-in-out infinite alternate}@keyframes r{to{transform:translateY(-26px)}}')

# ================================================================ 2 creature
def creature():
    d = grad('s', [(0, '#6ea6bf'), (.45, '#bcd6cf'), (.7, '#f1e7c4')]) + glow('g', '#fff3cf', .95) + grad('v1c', [(0, '#a79a80'), (1, '#7d8468')])
    pd, p = place('v1', '#e6d6ac', '#6d6f63', '#4b4f42', '#9fa990'); d += pd
    f = lambda x: 520 + 40 * math.sin(x / 330 + 2.2) + x * .012 + 74 * (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - 900) / 260)))
    b = rect('url(#s)') + '<circle cx="1390" cy="60" r="340" fill="url(#g)"/><circle cx="1390" cy="60" r="34" fill="#fffbe9"/>'
    b += ''.join(f'<path d="{smooth([(x-w,y),(x-w*.5,y-13),(x,y-19),(x+w*.6,y-11),(x+w,y),(x,y+5)])}" fill="#fff" fill-opacity="{o}"/>' for x, y, w, o in ((330, 70, 130, .5), (460, 86, 80, .4), (1010, 52, 100, .5), (1200, 118, 60, .4)))
    b += '<path d="M690 58q9 -9 17 0q8 -9 17 0M744 40q7 -7 13 0q6 -7 13 0M650 34q6 -6 11 0q5 -6 11 0" fill="none" stroke="#33402f" stroke-width="2.6" stroke-linecap="round"/>'
    b += p + canopy(414, '#7f9a5e', 5, 12, 24) + canopy(444, '#54793e', 6, 18, 34) + rect('#41662f', 540, 160) + canopy(478, '#35582a', 7, 22, 44)
    b += f'<path d="{hill(f)}" fill="{GRASS}"/><path d="{hill(lambda x: f(x) + 34 + 12*math.sin(x/90))}" fill="#69a83a"/><path d="{hill(lambda x: f(x) + 84 + 14*math.sin(x/120+1))}" fill="#3f7427"/>'
    b += blades(0, '#a8dc68', 11, 150, (12, 30), slope=lambda x: f(x) + 6) + blades(0, '#4d8a2e', 12, 170, (14, 38), slope=lambda x: f(x) + 44)
    # river from the pass
    b += '<path d="M1092 520C1150 540 1170 552 1150 572S1030 620 1120 720L1400 720C1240 650 1290 610 1290 584S1200 548 1112 520Z" fill="#cfe5dc"/><path d="M1190 560q30 8 40 22M1200 596q-50 16 -60 36M1220 620q-20 20 4 40" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" class="twinkle"/>'
    g = 604
    b += f'<path d="{smooth([(250,g-6),(420,g-20),(640,g-18),(800,g-8),(860,g+2),(700,g+14),(420,g+20),(240,g+12)])}" fill="#1f4417" fill-opacity=".75"/>'
    # the shell it came from
    b += f'<g transform="translate(1000 {g-6})"><path d="M-46 0C-50 -34 -36 -48 -30 -52L-22 -38L-10 -56L2 -36L16 -52L24 -34L38 -42C46 -22 44 -8 38 0Q0 12 -46 0Z" fill="{BONE}"/><path d="M-46 0C-50 -34 -36 -48 -30 -52L-26 -45C-32 -20 -20 0 6 6Q-20 8 -46 0Z" fill="#b7a884"/><path d="M-14 -22l6 5M8 -14l7 -3M22 -24l3 6" stroke="#3a2618" stroke-width="6" stroke-linecap="round"/></g>'
    q = beast('b', 636, g, 330, -.32, .12, 34, light='#f6dfae', dark='#b98a55', far=.35); d += q[0]; b += q[1]
    b += blades(0, '#2c5a1c', 13, 60, (20, 44), 330, 900, slope=lambda x: g + 18)
    b += f'<path d="{hill(lambda x: 664 + 14*math.sin(x/150+.6))}" fill="#12250d"/>' + blades(0, '#12250d', 14, 260, (26, 92), slope=lambda x: 676 + 14*math.sin(x/150+.6))
    panel('creature', d, b)

# ================================================================ 3 band
def band():
    d = grad('s', [(0, '#0b1020'), (.5, '#231b30'), (.8, '#4a2530')]) + glow('g', '#ff8a4a', .95) + glow('m', '#cfd8ff', .4) + grad('v1c', [(0, '#2b2536'), (1, '#40232a')])
    pd, p = place('v1', '#6f5a6e', '#1a1624', '#0e0c16', '#241d2e'); d += pd
    b = rect('url(#s)') + stars(8, 130, 330) + '<circle cx="1390" cy="84" r="190" fill="url(#m)"/><circle cx="1390" cy="84" r="33" fill="#efe8d8"/><circle cx="1378" cy="76" r="30" fill="#231b30" fill-opacity=".25"/>' + p
    b += canopy(430, '#1d1420', 5, 16, 32) + canopy(456, '#160f17', 6, 22, 42)
    b += f'<path d="{hill(lambda x: 500 + 10*math.sin(x/200))}" fill="#3a1c1a"/><ellipse cx="1100" cy="560" rx="620" ry="250" fill="url(#g)"/>'
    # rib huts: the bones of something big, hides stretched over them, the mark painted on
    def hut(x, y, s, hide, lit, mark):
        o = f'<g transform="translate({x} {y}) scale({s})"><path d="M-150 0C-140 -120 -70 -190 0 -196C70 -190 140 -120 150 0Z" fill="{hide}"/><path d="M20 -196C70 -190 140 -120 150 0L92 0C92 -90 60 -160 20 -196Z" fill="{lit}"/>'
        o += ''.join(f'<path d="M{a} 6C{a*.94:.0f} -110 {a*.5:.0f} -190 {a*.06-8:.0f} -226" fill="none" stroke="{BONE}" stroke-opacity="{q}" stroke-width="9" stroke-linecap="round"/>' for a, q in ((-150, .4), (-92, .5), (-34, .55), (92, .85), (150, .9)))
        o += '<path d="M10 0C10 -60 30 -92 48 -94C70 -90 82 -50 82 0Z" fill="#120a0c"/>' + (signature(-46, -92, 30, 1, .1, INK, EMBER) if mark else '')
        return o + '</g>'
    b += hut(520, 512, .72, '#4b2a26', '#7a3c2c', False) + hut(236, 540, 1.16, '#5a2f28', '#a9512f', True) + hut(1400, 530, .95, '#4b2a26', '#6d382c', False)
    b += f'<path d="{hill(lambda x: 530 + 12*math.sin(x/240+1))}" fill="#4d231c"/><ellipse cx="1100" cy="578" rx="330" ry="44" fill="#ff9a55" fill-opacity=".45"/>'
    warm = dict(light='#e9a566', dark='#5c2e22', deep='#2a1512', spots='#2a1512', rim='#ffd9a0')
    for u, x, g, s, nk in ():
        q = beast(u, x, g, s, nk, far=.6, spines=4, sign=False, **warm); d += q[0]; b += q[1]
    # those across the fire, facing back
    for u, x, g, s, nk in (('r', -1310, 560, 116, -.75), ('t', -1452, 592, 158, .05), ('q', -1262, 618, 84, .2)):
        q = beast(u, 0, g, s, nk, far=.6, spines=4, sign=False, **warm); d += q[0]; b += f'<g transform="translate({-x} 0) scale(-1 1)">{q[1]}</g>'
    # fire
    b += '<g class="fire"><path d="M1040 590C1010 530 1052 500 1058 456C1082 480 1086 500 1084 516C1104 480 1096 430 1118 396C1120 446 1160 470 1152 516C1164 506 1168 494 1168 484C1192 530 1176 570 1158 590Z" fill="#e5482f"/><path d="M1058 590C1046 552 1072 536 1076 506C1092 524 1094 536 1094 546C1108 520 1106 490 1118 466C1122 500 1144 520 1138 548C1144 544 1148 538 1150 532C1156 558 1150 578 1140 590Z" fill="#f79a4b"/><path d="M1078 590C1074 566 1092 558 1096 536C1104 552 1112 540 1114 524C1126 550 1134 570 1122 590Z" fill="#fff0c4"/></g>'
    b += '<path d="M1022 588L1176 604M1030 606L1180 586M1060 612L1150 578" stroke="#1d0d0b" stroke-width="15" stroke-linecap="round"/><g fill="#5b3a34">' + ''.join(f'<ellipse cx="{x}" cy="{y}" rx="17" ry="11"/>' for x, y in ((1004, 604), (1036, 618), (1074, 625), (1116, 625), (1156, 618), (1194, 604))) + '</g>'
    b += '<path class="twinkle" d="M1090 380h0M1132 350h0M1078 316h0M1146 300h0M1122 262h0M1160 410h0M1050 420h0" stroke="#ffb066" stroke-width="5.5" stroke-linecap="round"/>'
    # the chief: same body, now with a mantle of feathers and a staff
    def regalia(c):
        o = ''
        for i, q in enumerate(range(37, 62, 3)):
            a, e = c['dn'][q], c['dn'][q + 1]; dx, dy = e[0] - a[0], e[1] - a[1]; l = math.hypot(dx, dy); nx, ny = -dy / l, dx / l
            if ny < 0: nx, ny = -nx, -ny
            tx, ty = a[0] - nx * a[2] * .9, a[1] - ny * a[2] * .9; ex, ey = tx + nx * a[2] * 1.7 + 26, ty + ny * a[2] * 1.7 + 14
            o += f'<path d="M{n(tx-9)} {n(ty)}Q{n((tx+ex)/2-20)} {n((ty+ey)/2)} {n(ex)} {n(ey)}Q{n((tx+ex)/2+22)} {n((ty+ey)/2-8)} {n(tx+11)} {n(ty)}Z" fill="{(EMBER, "#8c2a20", BONE)[i % 3]}"/>'
        hp = c['hp']
        for i, (u, v, L) in enumerate(((-6, -34, 70), (8, -42, 92), (24, -48, 78))):   # crest
            x, y = hp(u, v); ex, ey = hp(u - L * .85, v - L); mx, my = hp(u - L * .15, v - L * .75)
            o += f'<path d="M{n(x)} {n(y)}Q{n(mx)} {n(my)} {n(ex)} {n(ey)}Q{n(mx+16)} {n(my+16)} {n(x+9)} {n(y+4)}Z" fill="{(EMBER, BONE, EMBER)[i]}"/>'
        a, e = hp(36, -30), hp(66, 16); return o + f'<path d="M{n(a[0])} {n(a[1])}L{n(e[0])} {n(e[1])}" stroke="{EMBER}" stroke-width="8" stroke-linecap="round" stroke-dasharray="1 15"/>'
    g = 622
    b += f'<path d="{smooth([(330,g-4),(520,g-16),(800,g-10),(900,g),(760,g+14),(500,g+18),(330,g+12)])}" fill="#1a0b0a" fill-opacity=".8"/>'
    q = beast('b', 650, g, 270, .3, -.1, -14, light='#f2b878', dark='#6a3526', deep='#2a1512', spots='#2a1512', rim='#ffe2b0', far=.5, spines=5, wear=regalia); d += q[0]; b += q[1]
    b += f'<g><path d="M954 {g+4}L966 208" stroke="#2a1512" stroke-width="10" stroke-linecap="round"/><path d="M957 {g}L969 208" stroke="#d98650" stroke-width="3"/><path d="M966 202C940 190 936 154 962 136C954 166 978 166 972 136C1000 154 994 190 966 202Z" fill="{BONE}"/><path d="M964 214L1052 222Q1046 262 1056 300L1034 292L1022 312L1004 294L986 308L963 300Z" fill="#c98a5a"/><path d="M1030 220L1052 222Q1046 262 1056 300L1034 292Z" fill="#f0b878"/>' + signature(1008, 256, 18, 1, .06, None, "#7a1f16") + '</g>'
    b += f'<path d="{hill(lambda x: 654 + 12*math.sin(x/170))}" fill="#120808"/>' + blades(0, '#120808', 15, 200, (16, 60), slope=lambda x: 664 + 12*math.sin(x/170))
    panel('band', d, b, '.fire{animation:f 3.4s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:50% 100%}@keyframes f{from{transform:scale(1)}to{transform:scale(.97,1.05)}}')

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
def realm():
    gold = '#f0b45a'
    d = grad('s', [(0, '#7a6a86'), (.35, '#d99a76'), (.62, '#f9d694')]) + glow('g', '#fff0bd', .95) + grad('v1c', [(0, '#b98a66'), (1, '#8d6a52')])
    pd, p = place('v1', '#f2cd90', '#6e4f4a', '#4d3533', '#c49a78'); d += pd
    b = rect('url(#s)') + '<circle cx="1330" cy="120" r="420" fill="url(#g)"/><circle cx="1330" cy="120" r="44" fill="#fff8dd"/>'
    b += ''.join(f'<path d="{smooth([(x-w,y),(x-w*.4,y-9),(x+w*.5,y-7),(x+w,y),(x,y+4)])}" fill="#ffe9c0" fill-opacity=".6"/>' for x, y, w in ((300, 74, 170), (560, 50, 110), (1010, 96, 90))) + p
    # the city grown on both walls; a bridge closes the pass
    b += houses(-10, 330, lambda x: 300 + x * .12, 2, '#a9775a', '#f0c78c', '#6b3f38', '#5a3230', .8) + houses(20, 420, lambda x: 368 + x * .06, 3, '#9a6a52', '#eebf82', '#74433a', '#5a3230', .95)
    b += houses(1180, 1610, lambda x: 330 - (x - 1180) * .05, 4, '#a9775a', '#f3cc94', '#6b3f38', '#5a3230', .8)
    b += '<path d="M940 318Q1080 296 1190 318L1190 334L940 334Z" fill="#6e4a40"/><path d="M940 318Q1080 296 1190 318" stroke="#f3cc94" stroke-width="4" fill="none"/><path d="M956 334q24 -2 26 70M1012 334q-24 -2 -26 70M1012 334q26 -4 30 76M1106 334q-28 -4 -32 76M1106 334q24 -2 26 70M1172 334q-24 -2 -26 70" stroke="#6e4a40" stroke-width="7" fill="none"/>'
    for x, y, w, h in ((1236, 440, 27, 190), (1300, 446, 32, 260), (1374, 450, 36, 310), (1450, 450, 32, 250), (1516, 446, 26, 180)): b += spine_tower(x, y, w, h, '#8a5f52', '#f3cc94', '#4a2c2c', '#5a3230')
    b += canopy(438, '#8c7a4a', 5, 12, 24, x1=1180) + houses(1140, 1620, 456, 9, '#8d5f4d', '#eebf82', '#5d3633', '#ffe0a0')
    # terraced fields: stripes as pattern
    r = random.Random(6)
    for i, y in enumerate((456, 486, 520, 560)):
        f = lambda x, y=y, i=i: y + 14 * math.sin(x / 260 + i * 1.3) - (x > 0) * x * .012
        b += f'<path d="{hill(f)}" fill="{("#c9a24e", "#a98f3f", "#d9ae54", "#8f7a3a")[i]}"/>'
        st = ''.join(f'M{x} {n(f(x)+4)}l{n((x-900)*.035*(1+i*.4))} {22+i*7}' for x in range(-20, 1640, 17 + i * 5)); b += f'<path d="{st}" stroke="#5f4a2a" stroke-opacity=".45" stroke-width="{2.4+i*.5}"/>'
        b += f'<path d="{smooth([(x, f(x)) for x in range(-40, 1700, 80)], False)}" fill="none" stroke="#ffe6ae" stroke-width="3" stroke-opacity=".7"/>'
    b += '<path d="M1078 452C1120 480 1030 500 1086 528S1200 570 1160 610L1270 610C1290 560 1140 530 1128 504S1140 474 1098 452Z" fill="#ffeec2"/>'
    # terrace with parapet
    b += f'<path d="M-10 604H1010V720H-10Z" fill="#5a3a35"/><path d="M-10 604H1010V618H-10Z" fill="#e2b47c"/><path d="M1010 604l70 26V720H1010Z" fill="#c08a5e"/><path d="' + ''.join(f'M{x} {y}h{w}' for x, y, w in ((60, 640, 90), (190, 658, 130), (420, 640, 110), (610, 660, 90), (760, 640, 130), (900, 664, 70))) + '" stroke="#3d2523" stroke-width="3"/>'
    # banners with the mark
    def banner(x, y, h, c):
        return f'<g><path d="M{x} {y}V{y-h}" stroke="#3a211f" stroke-width="8" stroke-linecap="round"/><circle cx="{x}" cy="{y-h-6}" r="8" fill="{gold}"/><path d="M{x} {y-h+8}h-104q-10 60 4 128l48 -22l46 26q10 -66 6 -132Z" fill="{c}"/><path d="M{x} {y-h+8}h-30q-6 62 2 116l22 12q10 -66 6 -128Z" fill="#c2563a"/>' + signature(x - 50, y - h + 62, 19, 1, 0, None, gold) + '</g>'
    b += banner(410, 604, 330, '#8e2f2a')
    # the ruler: mantle, collar, circlet
    def regalia(c):
        dn, hp = c['dn'], c['hp']; o = ''
        def up(q, v):
            a, e = dn[q], dn[q + 1]; dx, dy = e[0] - a[0], e[1] - a[1]; l = math.hypot(dx, dy); nx, ny = dy / l, -dx / l
            if -nx * .4 - ny < 0: nx, ny = -nx, -ny
            return a[0] + nx * a[2] * v, a[1] + ny * a[2] * v
        top = [up(q, 1.05) for q in range(25, 66, 4)]; hem = [(up(q, -1)[0] + 10, up(q, -1)[1] + 26 + 9 * math.sin(q * 1.1)) for q in range(62, 24, -4)]
        m = smooth(top + hem); o += f'<clipPath id="bM"><path d="{m}"/></clipPath><path d="{m}" fill="#8e2f2a"/><g clip-path="url(#bM)"><path d="{m}" fill="#c2563a" transform="translate(-14 -58)"/>'
        o += ''.join(f'<path d="M{n(up(q,.7)[0])} {n(up(q,.7)[1])}Q{n(up(q,0)[0]+20)} {n(up(q,0)[1])} {n(up(q,-1)[0]+16)} {n(up(q,-1)[1]+40)}" fill="none" stroke="#6b2120" stroke-width="6" stroke-linecap="round"/>' for q in (30, 48, 56, 62))
        o += f'<path d="{m}" fill="none" stroke="{gold}" stroke-width="16"/></g>' + signature(566, 258, 38, -1, .1, None, gold)
        for q in (62, 66, 70): a, e = up(q, -1.1), up(q, 1.05); o += f'<path d="M{n(a[0])} {n(a[1])}Q{n((a[0]+e[0])/2-14)} {n((a[1]+e[1])/2+12)} {n(e[0])} {n(e[1])}" fill="none" stroke="{gold}" stroke-width="10" stroke-linecap="round"/>'
        crown = [hp(u, v) for u, v in ((-10, -34), (-22, -74), (2, -56), (12, -92), (26, -62), (48, -88), (50, -45))]
        return o + f'<path d="{pts(crown)}" fill="{gold}"/><path d="{pts(crown[3:])}" fill="#ffe3a0"/>'
    b += f'<ellipse cx="640" cy="607" rx="250" ry="10" fill="#3a211f" fill-opacity=".7"/>'
    q = beast('b', 690, 604, 282, .16, 0, -22, light='#f8d9a0', dark='#9a6340', deep='#4a2a20', rim='#fff3cf', far=.4, sign=False, wear=regalia); d += q[0]; b += q[1]
    # the people below
    for row, (col, base, off) in enumerate((('#5a3029', 606, 0), ('#2a1716', 642, 36))):
        for i in range(8):
            x = 1096 + i * 72 + off; y = base + (0, 12, -7, 9, 3, -9, 11, -2)[i]; s = .36
            if i in (1, 5) and not row: b += f'<path d="M{x+44} 720V{y-64}" stroke="#2a1716" stroke-width="4.5"/><path d="M{x+44} {y-64}l32 11l-32 12Z" fill="{gold}"/>'
            neck = smooth(tube([(x + 1, y + 4, 10), (x + 10, y + 26, 10), (x + 20, y + 62, 15), (x + 34, y + 130, 30)]))
            b += f'<path d="{neck}" fill="{col}"/><path d="{smooth([(x - u * s, y + v * s) for u, v in HEAD])}" fill="{col}"/><path d="M{x-46} {y-15}Q{x-20} {y-15} {x} {y-17}Q{x+20} {y-2} {x+30} {y+42}" fill="none" stroke="#f0b878" stroke-width="3" stroke-linecap="round"/><circle cx="{n(x-20)}" cy="{n(y-6)}" r="3" fill="{gold}"/>'
    b += f'<path d="{hill(lambda x: 676 + 8*math.sin(x/160) + (x > 980) * 30)}" fill="#1f1110"/>'
    panel('realm', d, b)

# ================================================================ 5 industry
def industry():
    cu, lamp = '#e08a4c', '#ffd27a'
    d = grad('s', [(0, '#2b3a40'), (.5, '#7f7f6c'), (.75, '#d8a870')]) + glow('g', '#ffd9a0', .8) + glow('l', '#ffc266', .7) + grad('v1c', [(0, '#4e5450'), (1, '#4a4038')])
    pd, p = place('v1', '#9c8f76', '#33383a', '#1f2426', '#6b6d62'); d += pd
    b = rect('url(#s)') + rect('#2a2621', 474, 226) + '<circle cx="1390" cy="190" r="360" fill="url(#g)"/><circle cx="1390" cy="190" r="38" fill="#ffe9c4"/>'
    smoke = ''
    for x, y, s in ((1244, 196, .8), (1322, 130, 1), (1396, 96, 1.1), (1474, 140, .95)):
        smoke += smooth([(x-9, y), (x-26*s, y-34), (x-70*s, y-56), (x-120*s, y-52), (x-190*s, y-84), (x-300*s, y-88), (x-210*s, y-112), (x-120*s, y-104), (x-60*s, y-92), (x-4, y-66), (x+18, y-30), (x+9, y)])
    b += p
    # terraces cut into the walls, lit windows in rows
    r = random.Random(5); e = ''
    for y in range(190, 430, 26):
        for x in list(range(20, 960, 15)) + list(range(1180, 1600, 15)):
            if r.random() < .34: e += f'M{x+r.randint(-2,2)} {y + (x % 7)}v6'
    b += f'<path d="{e}" stroke="{lamp}" stroke-width="4.5" stroke-opacity=".85"/><path d="{smoke}" fill="#d9cdb4" fill-opacity=".5" class="smoke"/>'
    b += '<path d="M600 470V250H640V210H700V470ZM720 470V290H800V470ZM812 470V230H850V180H862V230H880V470Z" fill="#3a3b38"/><path d="M676 470V210H700V470ZM776 470V290H800V470ZM866 470V230H880V470Z" fill="#c99a6a"/>'
    # viaduct and train across the pass
    b += '<path d="M430 372H1230V390H430Z" fill="#2a2c2b"/><path d="M430 372H1230" stroke="#e6b27c" stroke-width="4"/><path d="' + ''.join(f'M{x} 390V480M{x} 440Q{x+38} 384 {x+76} 440' for x in range(470, 1220, 76)) + '" stroke="#2a2c2b" stroke-width="10" fill="none"/>'
    b += '<g class="train"><path d="' + ''.join(f'M{x} 370V342H{x+62}V370Z' for x in range(620, 960, 68)) + 'M960 370V346H1000L1036 362V370Z" fill="#8c3b26"/><path d="' + ''.join(f'M{x+10} 352h42' for x in range(620, 960, 68)) + f'M968 354h26" stroke="{lamp}" stroke-width="7" stroke-dasharray="8 6"/></g>'
    # five stacks, banded like the spines
    for x, h, w in ((1244, 290, 26), (1322, 356, 30), (1396, 392, 34), (1474, 346, 30), (1544, 280, 25)):
        at = lambda t, s: (x + s * w * (1 - t * .55), 486 - h * t)
        b += f'<path d="{pts([at(0,-1), at(1,-1), at(1,1), at(0,1)])}" fill="#57483f"/><path d="{pts([at(0,.2), at(1,.2), at(1,1), at(0,1)])}" fill="{cu}"/>' + ''.join(f'<path d="{pts([at(t,-1), at(t+.12,-1), at(t+.12,1), at(t,1)])}" fill="{c}"/>' for t, c in ((.5, BONE), (.62, INK), (.74, BONE), (.86, INK)))
    b += '<path d="M1130 500V420L1170 396V420L1210 396V420L1250 396V420L1290 396V420L1330 396V420L1370 396V420L1410 396V420L1450 396V420L1490 396V420L1530 396V420L1620 420V500Z" fill="#262726"/><path d="' + ''.join(f'M{x} 446v26' for x in range(1150, 1610, 24)) + f'" stroke="{lamp}" stroke-width="11" class="twinkle"/>'
    b += rect('#2c2b27', 474, 80) + '<path d="M-20 474H1620" stroke="#c99a6a" stroke-width="3"/>' + houses(-10, 1040, 520, 12, '#22231f', '#7a5a40', '#171815', lamp, 1.1)
    # river with the light in it
    b += '<path d="M1040 540H1620V620H980Z" fill="#8d7657"/><path d="M1120 556h200M1240 572h250M1080 584h140M1330 590h200M1180 602h260" stroke="#ffe0a8" stroke-width="4" stroke-linecap="round" stroke-opacity=".75" class="twinkle"/>'
    # a crane carries the mark
    b += f'<path d="M250 610V120M286 610V120" stroke="#1c1d1b" stroke-width="9"/><path d="' + ''.join(f'M250 {y}L286 {y+36}M286 {y}L250 {y+36}' for y in range(130, 590, 36)) + '" stroke="#1c1d1b" stroke-width="4"/><path d="M150 124H620L286 78L268 60L150 124" fill="none" stroke="#1c1d1b" stroke-width="8" stroke-linejoin="round"/><path d="M150 112h64v36h-64Z" fill="#1c1d1b"/><path d="M290 122H620" stroke="#e08a4c" stroke-width="3"/><path d="M560 126V196" stroke="#1c1d1b" stroke-width="4"/>'
    b += f'<g class="load"><path d="M560 192L494 226H626Z" fill="none" stroke="#1c1d1b" stroke-width="4"/><path d="M482 226H638V286H482Z" fill="#8c3b26"/><path d="M600 226H638V286H600Z" fill="{cu}"/>' + signature(556, 258, 23, 1, 0, None, BONE) + '</g>'
    # gantry
    b += '<path d="M-10 612H1180V634H-10Z" fill="#b87444"/><path d="M-10 612H1180V618H-10Z" fill="#ffd9a4"/><path d="' + ''.join(f'M{x} 634l45 60l45 -60' for x in range(-10, 1160, 90)) + 'M-10 694H1180" stroke="#241c18" stroke-width="10" fill="none"/><path d="' + ''.join(f'M{x} 624h0' for x in range(10, 1180, 45)) + '" stroke="#3a2618" stroke-width="7" stroke-linecap="round"/>'
    b += '<path d="M600 614q60 -8 150 0" stroke="#241c18" stroke-width="5"/>'
    def gear(c):
        dn, hp = c['dn'], c['hp']; o = ''
        for q in (30, 42, 62):
            a = dn[q]; o += f'<path d="M{n(a[0]+4)} {n(a[1]-a[2]*1.02)}Q{n(a[0]+20)} {n(a[1])} {n(a[0]+6)} {n(a[1]+a[2]*1.02)}" fill="none" stroke="#2b1c16" stroke-width="15"/><path d="M{n(a[0]+1)} {n(a[1]-a[2]*.95)}Q{n(a[0]+15)} {n(a[1]-10)} {n(a[0]+8)} {n(a[1]+a[2]*.4)}" fill="none" stroke="{cu}" stroke-width="4"/>'
        # pack: a boiler with a gauge
        o += f'<g><rect x="424" y="120" width="112" height="72" rx="30" fill="#5c3a2b"/><rect x="424" y="120" width="112" height="34" rx="17" fill="{cu}"/><path d="M452 122v68M508 122v68" stroke="#2b1c16" stroke-width="7"/><circle cx="480" cy="156" r="17" fill="{BONE}" stroke="#2b1c16" stroke-width="5"/><path d="M480 156l8 -9" stroke="{EMBER}" stroke-width="4" stroke-linecap="round"/><path d="M430 142Q388 132 372 196" fill="none" stroke="#2b1c16" stroke-width="9"/></g>'
        dome = smooth([hp(u, v) for u, v in ((-30, -20), (-20, -58), (12, -80), (46, -72), (66, -44), (40, -46), (4, -36))]); br = [hp(u, v) for u, v in ((-34, -14), (84, -38), (82, -47), (-34, -26))]
        o += f'<path d="{dome}" fill="{cu}"/><path d="{pts(br)}" fill="#7a3f22"/>'; x, y = hp(40, -62); return o + f'<circle cx="{n(x)}" cy="{n(y)}" r="60" fill="url(#l)"/><circle cx="{n(x)}" cy="{n(y)}" r="12" fill="#fff3cf" stroke="#5c3a2b" stroke-width="5"/>'
    q = beast('b', 684, 612, 288, .22, .1, 26, light='#f3cf9a', dark='#85593c', deep='#3a241a', rim='#ffeccb', far=.45, spines=0, wear=gear); d += q[0]; b += q[1]
    b += f'<path d="M-10 688H1620V720H-10Z" fill="#12110f"/>'
    # foreground wheel
    def wheel(x, y, R, k):
        o = 'M'; ps = []
        for i in range(k):
            for a, q in ((.0, R), (.32, R), (.42, R * 1.13), (.86, R * 1.13)): t = (i + a) / k * math.tau; ps.append((x + q * math.cos(t), y + q * math.sin(t)))
        return f'<path d="{pts(ps)}" fill="#151412"/><circle cx="{x}" cy="{y}" r="{R*.72:.0f}" fill="none" stroke="#3a2f27" stroke-width="7"/><path d="' + ''.join(f'M{x} {y}L{n(x+R*.7*math.cos(i*math.tau/5))} {n(y+R*.7*math.sin(i*math.tau/5))}' for i in range(5)) + '" stroke="#3a2f27" stroke-width="12"/>'
    b += wheel(1420, 730, 130, 18) + wheel(1590, 640, 74, 12)
    panel('industry', d, b, '.train{animation:tr 16s ease-in-out infinite alternate}@keyframes tr{from{transform:translateX(-70px)}to{transform:translateX(90px)}}.load{animation:lo 7s ease-in-out infinite alternate}@keyframes lo{to{transform:translateY(8px)}}')

# ================================================================ 6 space
def space():
    d = grad('s', [(0, '#05070d'), (.6, '#0d1626'), (1, '#1a2a40')]) + glow('g', '#dff0ff', .9) + glow('n', '#4f7fae', .5) + grad('pl', [(0, '#e8f3e6'), (.25, '#8fbf9a'), (.6, '#2f6a78'), (1, '#0b1a2a')], .85, .1, .2, .9) + grad('v1c', [(0, '#7f8ba0'), (1, '#39455c')])
    b = rect('url(#s)') + '<ellipse cx="520" cy="150" rx="760" ry="210" fill="url(#n)" transform="rotate(-14 520 150)"/>' + stars(21, 420, 640) + '<circle cx="1500" cy="40" r="260" fill="url(#g)"/><circle cx="1500" cy="40" r="20" fill="#fff"/>'
    # the home world, with the valley's pass still visible as a notch of river
    d += '<clipPath id="p"><circle cx="1290" cy="330" r="172"/></clipPath>'
    b += '<circle cx="1290" cy="330" r="186" fill="#9cc6e0" fill-opacity=".16"/><g clip-path="url(#p)"><circle cx="1290" cy="330" r="172" fill="url(#pl)"/>'
    b += f'<path d="{smooth([(1190,210),(1260,196),(1330,220),(1350,270),(1300,300),(1310,350),(1250,380),(1200,340),(1160,290)])}{smooth([(1370,330),(1430,320),(1470,380),(1420,440),(1370,420)])}{smooth([(1190,420),(1260,430),(1290,480),(1220,500),(1170,470)])}" fill="#7da35a" fill-opacity=".9"/><path d="M1120 262q90 -24 170 4t190 -8M1130 392q80 22 160 0t180 14M1180 236q60 10 110 0" stroke="#fff" stroke-opacity=".6" stroke-width="9" fill="none" stroke-linecap="round"/><path d="M1100 140H1480V520H1100ZM1150 268a196 196 0 1 0 392 0a196 196 0 1 0 -392 0Z" fill="#050a14" fill-opacity=".6" fill-rule="evenodd"/></g>'
    # five suns in the lineage's own arrangement
    c = [(760 + a * 84, 92 + q * 84) for a, q in SIGN]; b += f'<path d="{pts(c, False)}" fill="none" stroke="{SKY}" stroke-opacity=".5" stroke-width="1.8" stroke-dasharray="3 7"/>' + ''.join(f'<circle cx="{n(x)}" cy="{n(y)}" r="17" fill="{DAWN}" fill-opacity=".2"/><circle cx="{n(x)}" cy="{n(y)}" r="6.5" fill="{DAWN}"/>' for x, y in c)
    # the ship: the first cell's body, built
    s = [(560, 262), (536, 300), (450, 326), (330, 326), (240, 300), (214, 262), (250, 226), (340, 200), (450, 200), (530, 224)]; sp = smooth(s); d += f'<clipPath id="h"><path d="{sp}"/></clipPath>'
    b += '<g class="ship"><path d="M206 246L-40 262L206 278Z" fill="#9cc6e0" fill-opacity=".4"/><path d="M206 252L90 262L206 272Z" fill="#fff"/><path d="M240 226L196 236V288L240 298Z" fill="#39455c"/><path d="M240 226L196 236V254L240 250Z" fill="#aeb9c6"/><path d="M330 316L262 372L300 372L410 322Z" fill="#39455c"/><path d="M330 316L262 372L276 372L356 318Z" fill="#aeb9c6"/>'
    for i, x in enumerate((290, 338, 388, 438, 484)):
        h = (40, 54, 60, 50, 34)[i]; b += f'<path d="M{x-13} 214L{x-24} {206-h}L{x+13} 212Z" fill="{BONE}"/><path d="M{x-16} {212-h*.35:.0f}L{x-19} {212-h*.6:.0f}L{x-5} {212-h*.6:.0f}L{x+2} {212-h*.35:.0f}Z" fill="{INK}"/>'
    b += f'<g clip-path="url(#h)"><path d="{sp}" fill="#5f6d84"/><path d="{sp}" fill="#d9dfe4" transform="translate(6 -36)"/><path d="M280 180V340M420 180V340M500 180V340M200 288H580" stroke="#39455c" stroke-width="2.4" stroke-opacity=".6"/></g>' + signature(384, 254, 38, 1, 0, '#26324a', DAWN) + f'<g class="blink"><circle cx="516" cy="254" r="22" fill="{INK}"/><circle cx="516" cy="254" r="16" fill="{DAWN}"/><ellipse cx="518" cy="254" rx="4" ry="13" fill="{INK}"/><circle cx="522" cy="247" r="3.6" fill="#fff"/></g></g>'
    # a new world: two cliffs, a pass, a needle, again
    pd, p = place('v1', '#dfe6ec', '#3d4860', '#1d2638', '#4a5872', 8); d += pd; b += f'<g transform="translate(0 366) scale(1 .42)">{p}</g>'
    f = lambda x: 560 + 14 * math.sin(x / 210) ; b += f'<path d="{hill(f)}" fill="#6d7a92"/><path d="{hill(lambda x: f(x) + 30 + 6*math.sin(x/70))}" fill="#4b5873"/>'
    b += ''.join(f'<g transform="translate({x} {y})"><ellipse rx="{w}" ry="{w*.2:.0f}" fill="#2b3650"/><path d="M{-w} 0A{w} {w*.2:.0f} 0 0 0 {w} 0" fill="none" stroke="#c9d4de" stroke-width="4"/></g>' for x, y, w in ((1240, 604, 90), (1450, 584, 50), (180, 600, 70), (960, 640, 40)))
    b += '<path d="M430 634h0M392 642h0M350 632h0M306 641h0M262 631h0M216 640h0M170 629h0M122 637h0M72 627h0M20 634h0" stroke="#2b3650" stroke-width="13" stroke-linecap="round"/>'
    g = 640; b += f'<path d="{smooth([(300,g-2),(520,g-14),(760,g-8),(850,g+2),(700,g+12),(420,g+14)])}" fill="#1a2338" fill-opacity=".8"/>'
    def suit(c):
        dn, hp = c['dn'], c['hp']; o = ''
        o += f'<g><rect x="420" y="112" width="130" height="78" rx="24" fill="#5f6d84"/><rect x="420" y="112" width="130" height="38" rx="19" fill="#f4f1e6"/><path d="M456 114v74M512 114v74" stroke="#39455c" stroke-width="5"/><circle cx="536" cy="128" r="8" fill="{EMBER}" class="twinkle"/><path d="M426 150Q350 128 306 150" fill="none" stroke="#39455c" stroke-width="10"/></g>'
        o += ''.join(f'<path d="M{x-w} {y}L{x+w} {y+q}" stroke="#e8a75f" stroke-width="15" stroke-linecap="round"/>' for x, y, w, q in ((422, 418, 20, 4), (374, 556, 12, 4), (546, 446, 22, 4), (604, 552, 14, 2)))
        a = dn[76]; o += f'<path d="M{n(a[0]-34)} {n(a[1]+16)}L{n(a[0]+34)} {n(a[1]-26)}" stroke="#e8a75f" stroke-width="20" stroke-linecap="round"/>'
        x, y = hp(48, -8); return o + f'<circle cx="{n(x)}" cy="{n(y)}" r="98" fill="#9cc6e0" fill-opacity=".13" stroke="#dff0ff" stroke-width="5"/><path d="M{n(x-78)} {n(y-28)}A84 84 0 0 1 {n(x-12)} {n(y-82)}" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round"/><path d="M{n(x+62)} {n(y+58)}A86 86 0 0 1 {n(x+6)} {n(y+84)}" fill="none" stroke="#9cc6e0" stroke-width="6" stroke-linecap="round" stroke-opacity=".7"/>'
    q = beast('b', 650, g, 272, .34, .14, 0, light='#f3efe2', dark='#7886a0', deep='#2a3550', rim='#ffffff', spots='#2e3a56', far=.42, spines=5, wear=suit); d += q[0]; b += q[1]
    b += f'<path d="{hill(lambda x: 672 + 9*math.sin(x/130))}" fill="#0b1120"/>'
    panel('space', d, b, '.ship{animation:sh 12s ease-in-out infinite alternate}@keyframes sh{from{transform:translate(-6px,3px)}to{transform:translate(10px,-5px)}}')

# ---------------------------------------------------------------- the strand's way through the six pictures (x is 1100 at every seam)
WAY = dict(
    cell=[(812, 330), (850, 352), (920, 380), (1010, 440), (1076, 540), (1100, 640), (1100, 700)],
    creature=[(1100, 0), (1100, 60), (1080, 160), (1118, 270), (1086, 390), (1130, 500), (1090, 600), (1100, 660), (1100, 700)],
    band=[(1100, 0), (1100, 50), (1140, 150), (1082, 260), (1122, 350), (1108, 440)],
    realm=[(1100, 0), (1100, 60), (1070, 170), (1110, 290), (1080, 420), (1120, 500), (1150, 590), (1100, 660), (1100, 700)],
    industry=[(1100, 0), (1100, 50), (1060, 150), (1120, 260), (1080, 380), (1130, 520), (1096, 640), (1100, 700)],
    space=[(1100, 0), (1100, 40), (1074, 120), (990, 176), (880, 172), (790, 168), (722, 218), (668, 308)])
TINT = dict(cell='#63c9b4', creature=GRASS, band=EMBER, realm='#f0b45a', industry='#e08a4c', space=SKY)

if __name__ == '__main__':
    here = pathlib.Path(__file__).resolve().parent.parent
    for f in (cell, creature, band, realm, industry, space): f()
    for k, v in OUT.items(): (here / 'img/arc' / f'{k}.svg').write_text(v); print(k, len(v))
    page = here / 'index.html'; t = page.read_text()
    for k, way in WAY.items():
        s = strand(way, TINT[k])
        if k == 'band': s += strand([(1100, 632), (1100, 660), (1100, 700)], TINT[k])
        t = re.sub(rf'(<svg class="strand" data-stage="{k}"[^>]*>).*?(</svg>)', lambda m: m[1] + s + m[2], t, flags=re.S)
    page.write_text(t)
