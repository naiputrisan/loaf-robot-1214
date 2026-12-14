"""Loaf Achieved: a flour-dusted robot's first sourdough.

Pure-stdlib raster painting (no Pillow in the sandbox): shapes are
blended into a 1024x1024 buffer and encoded as PNG with zlib.
Writes /output/entry.png, falling back to ./entry.png.
"""

import math
import os
import struct
import zlib

W = H = 1024
BUF = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            BUF[i:i + 3] = bytes(color)
        else:
            for c in range(3):
                BUF[i + c] = int(BUF[i + c] * (1 - alpha) + color[c] * alpha)


def lerp(a, b, t):
    return tuple(int(a[c] + (b[c] - a[c]) * t) for c in range(3))


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    r = int(max(rx, ry)) + 2
    cosr, sinr = math.cos(rot), math.sin(rot)
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * cosr + dy * sinr) / rx
            v = (-dx * sinr + dy * cosr) / ry
            d = u * u + v * v
            if d <= 1.0:
                edge = min(1.0, (1.0 - math.sqrt(d)) * min(rx, ry) / 2.0 + 0.5)
                blend(x, y, color, alpha * edge)


def rrect(x0, y0, x1, y1, rad, color, alpha=1.0):
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            qx = max(x0 + rad - x, x - (x1 - rad), 0)
            qy = max(y0 + rad - y, y - (y1 - rad), 0)
            if qx * qx + qy * qy <= rad * rad:
                blend(x, y, color, alpha)


def poly(points, color, alpha=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(int(min(ys)), int(max(ys)) + 1):
        for x in range(int(min(xs)), int(max(xs)) + 1):
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                blend(x, y, color, alpha)


def line(p1, p2, width, color, alpha=1.0):
    # one pass over the bounding box, distance to the segment
    rad = width / 2
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length2 = dx * dx + dy * dy or 1.0
    for y in range(int(min(p1[1], p2[1]) - rad - 1), int(max(p1[1], p2[1]) + rad + 2)):
        for x in range(int(min(p1[0], p2[0]) - rad - 1), int(max(p1[0], p2[0]) + rad + 2)):
            t = max(0.0, min(1.0, ((x - p1[0]) * dx + (y - p1[1]) * dy) / length2))
            px, py = p1[0] + dx * t, p1[1] + dy * t
            dist = math.hypot(x - px, y - py)
            if dist <= rad:
                blend(x, y, color, alpha * min(1.0, rad - dist + 0.5))


def arc(cx, cy, rad, start, end, width, color, alpha=1.0):
    steps = 90
    prev = None
    for s in range(steps + 1):
        a = start + (end - start) * s / steps
        p = (cx + rad * math.cos(a), cy + rad * math.sin(a))
        if prev:
            line(prev, p, width, color, alpha)
        prev = p


def sparkle(cx, cy, size, color):
    poly([(cx, cy - size), (cx + size * 0.22, cy - size * 0.22),
          (cx + size, cy), (cx + size * 0.22, cy + size * 0.22),
          (cx, cy + size), (cx - size * 0.22, cy + size * 0.22),
          (cx - size, cy), (cx - size * 0.22, cy - size * 0.22)], color, 0.9)


INK = (74, 44, 32)
CREAM = (255, 243, 220)
TEAL = (46, 139, 140)
TEAL_D = (31, 102, 108)
ORANGE = (238, 128, 64)
FLOUR = (255, 252, 245)


def paint_background():
    for y in range(H):
        color = lerp((252, 224, 178), (238, 166, 112), y / H)
        BUF[y * W * 3:(y + 1) * W * 3] = bytes(color) * W
    # arched window glow behind the hero
    ellipse(512, 430, 405, 405, (255, 238, 196), 0.55)
    ellipse(512, 430, 355, 355, (255, 246, 214), 0.55)
    # faint wall tiles
    for gx in range(64, W, 128):
        line((gx, 0), (gx, 820), 3, (255, 255, 255), 0.16)
    for gy in range(64, 820, 128):
        line((0, gy), (W, gy), 3, (255, 255, 255), 0.16)
    # shelf with jars, kept to the edges so the centre stays clear
    rrect(38, 300, 205, 322, 10, (150, 92, 58))
    for jx, jc in ((70, (214, 96, 74)), (125, (96, 160, 140)), (175, (238, 178, 84))):
        rrect(jx - 24, 238, jx + 24, 302, 12, jc)
        rrect(jx - 27, 226, jx + 27, 244, 8, (120, 74, 48))
    rrect(825, 300, 990, 322, 10, (150, 92, 58))
    ellipse(880, 262, 42, 42, (196, 84, 70))
    ellipse(880, 262, 30, 30, (232, 150, 120))
    rrect(936, 240, 978, 302, 10, (84, 132, 150))
    # wooden counter
    poly([(0, 838), (W, 838), (W, H), (0, H)], (166, 102, 62))
    poly([(0, 838), (W, 838), (W, 872), (0, 872)], (196, 130, 80))
    for gy in (910, 958):
        line((0, gy), (W, gy), 4, (140, 84, 50), 0.6)
    ellipse(512, 902, 330, 42, (90, 50, 30), 0.28)


def paint_loaf_and_board():
    # the sagging, lopsided loaf: big left dome, drooping right end
    ellipse(520, 248, 318, 140, INK, 1.0, -0.10)
    ellipse(762, 312, 158, 112, INK, 1.0, 0.35)
    ellipse(520, 242, 306, 130, (196, 116, 52), 1.0, -0.10)
    ellipse(762, 306, 146, 102, (190, 108, 48), 1.0, 0.35)
    ellipse(505, 218, 282, 108, (224, 150, 76), 1.0, -0.10)
    ellipse(748, 286, 128, 84, (218, 142, 70), 1.0, 0.35)
    ellipse(470, 190, 215, 72, (242, 184, 106), 0.95, -0.10)
    # a drip of dough sliding off the low end
    ellipse(868, 372, 34, 58, (218, 142, 70))
    ellipse(868, 428, 22, 30, (224, 150, 76))
    # scoring slashes, leaning with the loaf
    for sx, sy in ((360, 200), (505, 172), (648, 188)):
        line((sx - 42, sy + 22), (sx + 42, sy - 22), 19, (255, 226, 178))
    line((732, 322), (806, 284), 15, (255, 226, 178))
    # flour dusting on the crust
    for fx, fy, fr in ((330, 150, 42), (610, 128, 52), (800, 240, 36), (455, 132, 30)):
        ellipse(fx, fy, fr, fr * 0.45, FLOUR, 0.75, -0.15)
    # tilted board, low on the sagging side
    poly([(218, 352), (838, 404), (826, 442), (230, 392)], INK)
    poly([(226, 350), (830, 400), (820, 434), (238, 386)], (186, 128, 76))
    line((250, 366), (806, 414), 5, (150, 98, 56), 0.7)


def paint_arms():
    # arms hoisting the board; the right one strains lower
    line((372, 690), (300, 520), 58, INK)
    line((372, 690), (300, 520), 46, TEAL)
    line((300, 520), (322, 392), 58, INK)
    line((300, 520), (322, 392), 46, TEAL)
    line((652, 690), (742, 545), 58, INK)
    line((652, 690), (742, 545), 46, TEAL)
    line((742, 545), (726, 438), 58, INK)
    line((742, 545), (726, 438), 46, TEAL)
    for jx, jy in ((300, 520), (742, 545)):
        ellipse(jx, jy, 34, 34, ORANGE)
        ellipse(jx, jy, 15, 15, (255, 196, 120))
    # mitten hands gripping under the board
    for hx, hy in ((322, 392), (726, 438)):
        ellipse(hx, hy, 42, 34, INK)
        ellipse(hx, hy, 35, 28, (255, 214, 170))
        ellipse(hx - 10, hy - 8, 16, 10, FLOUR, 0.85)


def paint_robot():
    # stubby legs and boots on the counter
    line((452, 828), (446, 888), 44, TEAL_D)
    line((572, 828), (580, 888), 44, TEAL_D)
    ellipse(438, 900, 58, 26, INK)
    ellipse(438, 894, 54, 23, ORANGE)
    ellipse(588, 900, 58, 26, INK)
    ellipse(588, 894, 54, 23, ORANGE)
    # round body
    ellipse(512, 726, 196, 168, INK)
    ellipse(512, 720, 186, 159, TEAL)
    ellipse(452, 650, 105, 82, (86, 178, 172), 0.8, -0.5)
    # apron, dusted and proud
    poly([(420, 632), (604, 632), (648, 842), (376, 842)], INK)
    poly([(428, 640), (596, 640), (636, 834), (388, 834)], CREAM)
    line((428, 640), (512, 592), 14, CREAM)
    line((596, 640), (512, 592), 14, CREAM)
    rrect(462, 742, 562, 818, 16, (250, 226, 196))
    line((462, 742), (562, 742), 6, (222, 190, 150))
    # heart patch + flour handprint on the apron
    ellipse(512, 692, 20, 20, (224, 84, 92))
    ellipse(540, 692, 20, 20, (224, 84, 92))
    poly([(494, 700), (558, 700), (526, 738)], (224, 84, 92))
    ellipse(430, 792, 30, 24, FLOUR, 0.9)
    for fx in (408, 426, 444, 460):
        ellipse(fx, 762, 8, 16, FLOUR, 0.9)
    ellipse(596, 716, 38, 26, FLOUR, 0.65, 0.4)
    # ear caps and antenna with a wheat sprig
    ellipse(322, 512, 34, 52, INK)
    ellipse(322, 512, 27, 45, ORANGE)
    ellipse(702, 512, 34, 52, INK)
    ellipse(702, 512, 27, 45, ORANGE)
    line((512, 402), (512, 356), 12, TEAL_D)
    ellipse(512, 344, 20, 20, ORANGE)
    ellipse(505, 337, 7, 7, (255, 214, 150))
    # head
    rrect(330, 398, 694, 642, 108, INK)
    rrect(340, 408, 684, 632, 100, (255, 238, 214))
    ellipse(430, 452, 110, 42, (255, 252, 240), 0.9, -0.25)
    # face screen
    rrect(378, 448, 646, 600, 76, (38, 58, 66))
    rrect(390, 458, 634, 590, 68, (48, 74, 82))
    # left eye: big and glowing; right eye: squinting with pride
    ellipse(462, 516, 40, 48, (255, 196, 84))
    ellipse(462, 516, 30, 38, (255, 220, 130))
    ellipse(450, 498, 11, 14, (255, 255, 255))
    arc(572, 528, 34, math.pi * 1.12, math.pi * 1.88, 15, (255, 214, 110))
    # rosy cheeks and a small triumphant smile
    ellipse(424, 560, 30, 17, (246, 140, 128), 0.85)
    ellipse(606, 560, 30, 17, (246, 140, 128), 0.85)
    arc(516, 538, 30, math.pi * 0.15, math.pi * 0.85, 11, (255, 226, 178))
    # flour splat across one corner of the face
    for fx, fy, fr in ((648, 452, 34), (618, 432, 24), (664, 492, 20), (392, 612, 26)):
        ellipse(fx, fy, fr, fr * 0.7, FLOUR, 0.95)


def paint_flour_and_props():
    # flour cloud puffs from the lost fight with the bag
    for fx, fy, fr in ((238, 640, 52), (196, 596, 38), (792, 636, 56),
                       (838, 588, 38), (272, 430, 34), (768, 452, 30)):
        ellipse(fx, fy, fr, fr * 0.72, FLOUR, 0.88)
    # tipped flour bag, left
    poly([(96, 838), (150, 716), (248, 736), (238, 838)], INK)
    poly([(106, 832), (156, 728), (238, 746), (230, 832)], (244, 226, 196))
    ellipse(196, 742, 46, 20, FLOUR)
    ellipse(282, 848, 88, 20, FLOUR, 0.95)
    arc(172, 792, 26, math.pi * 0.1, math.pi * 0.9, 8, (196, 150, 96))
    # rolling pin, right
    line((792, 842), (934, 800), 44, INK)
    line((792, 842), (934, 800), 34, (222, 170, 112))
    line((764, 850), (800, 840), 20, (150, 98, 56))
    line((928, 802), (962, 792), 20, (150, 98, 56))
    ellipse(862, 822, 42, 14, FLOUR, 0.8, -0.3)
    # falling flour motes and celebration sparkles
    for fx, fy in ((300, 250), (720, 180), (180, 470), (860, 470),
                   (390, 90), (640, 80), (120, 180), (910, 150)):
        ellipse(fx, fy, 7, 7, FLOUR, 0.9)
    for sx, sy, ss in ((168, 380, 30), (866, 356, 34), (512, 62, 26),
                       (262, 110, 22), (776, 96, 22)):
        sparkle(sx, sy, ss, (255, 196, 84))


def encode_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += BUF[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    paint_background()
    paint_arms()
    paint_robot()
    paint_loaf_and_board()
    paint_flour_and_props()
    png = encode_png()
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert struct.unpack(">II", png[16:24]) == (1024, 1024), "must be 1024x1024"
    assert len(png) <= 1024 * 1024, f"PNG {len(png)} bytes exceeds 1 MiB"
    out = "/output/entry.png" if os.path.isdir("/output") else "./entry.png"
    with open(out, "wb") as f:
        f.write(png)
    print(f"wrote {out}: 1024x1024 PNG, {len(png)} bytes")


if __name__ == "__main__":
    main()
