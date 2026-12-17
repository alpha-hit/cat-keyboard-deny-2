"""Deny Everything: The Cat on the Keyboard — one-frame picture entry.

Candidate concepts drafted for this entry:
1. "It Was the Mouse!" — a huge innocent tabby sits squarely on the
   keyboard, one paw still mashing a glowing red ENTER key, the other
   paw pointing accusingly at the computer mouse beside it, while the
   screen shows keyboard-mash gibberish addressed to the boss and a big
   SENT stamp. Chosen: the pointing paw plus the mouse is a visual pun
   that needs no caption, the face/paw/keyboard/screen all read at
   thumbnail size, and "sent to boss" raises the stakes of the gag.
2. "Paws Up" — both front paws raised in surrender over the keys.
   Rejected: it drops the required paw-planted-on-the-keys beat and
   reads as a generic cute cat rather than a caught culprit denying it.
3. "Tiny Lawyer" — the cat in a necktie holding a NOT GUILTY sign.
   Rejected: the joke needs reading a sign, the tie/sign clutter the
   close-up, and it is a stock gag the judge has seen many times.

The picture is drawn with the standard library only (a small scanline
rasteriser, supersampled 2x and box-downscaled), so it runs anywhere
python3 does. Output: /output/entry.png, 1024x1024.
"""

import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
SW, SH = W * S, H * S

# palette
INK = (38, 44, 66)         # outlines
WALL_TOP = (24, 38, 74)
WALL_BOT = (18, 74, 92)
SCREEN = (214, 244, 255)
SCREEN_EDGE = (150, 214, 240)
MONITOR = (44, 52, 78)
DESK = (146, 92, 58)
DESK_FRONT = (110, 66, 40)
KB_BASE = (52, 60, 92)
KB_TOP = (74, 84, 124)
KEY = (238, 240, 248)
KEY_ALT = (196, 208, 236)
ENTER = (232, 58, 62)
ENTER_GLOW = (255, 190, 70)
ORANGE = (246, 150, 52)
ORANGE_DARK = (214, 108, 30)
STRIPE = (176, 82, 26)
CREAM = (255, 238, 214)
PINK = (248, 150, 164)
NOSE = (226, 92, 112)
WHITE = (255, 255, 255)
PUPIL = (30, 28, 40)
RED = (216, 40, 52)
TEAL_TEXT = (20, 70, 96)
MOUSE_BODY = (104, 92, 168)
MOUSE_DARK = (74, 62, 128)
YELLOW = (255, 206, 64)
SWEAT = (110, 200, 250)


class Canvas:
    def __init__(self):
        self.rows = [bytearray(SW * 3) for _ in range(SH)]

    def span(self, y, x1, x2, color):
        if y < 0 or y >= SH:
            return
        x1 = max(0, int(x1))
        x2 = min(SW - 1, int(x2))
        if x2 < x1:
            return
        row = self.rows[y]
        row[x1 * 3:(x2 + 1) * 3] = bytes(color) * (x2 - x1 + 1)

    def rect(self, x1, y1, x2, y2, color):
        for y in range(int(y1 * S), int(y2 * S)):
            self.span(y, x1 * S, x2 * S - 1, color)

    def rrect(self, x1, y1, x2, y2, r, color):
        for yy in range(int(y1 * S), int(y2 * S)):
            y = yy / S
            dy = 0.0
            if y < y1 + r:
                dy = (y1 + r) - y
            elif y > y2 - r:
                dy = y - (y2 - r)
            inset = 0.0
            if dy > 0:
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            self.span(yy, (x1 + inset) * S, (x2 - inset) * S - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            y = yy / S
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, (cx - dx) * S, (cx + dx) * S - 1, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
            y = yy / S
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i] * S, xs[i + 1] * S - 1, color)

    def line(self, p1, p2, width, color):
        dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        steps = max(2, int(dist / 3))
        for i in range(steps + 1):
            t = i / steps
            x = p1[0] + (p2[0] - p1[0]) * t
            y = p1[1] + (p2[1] - p1[1]) * t
            self.ellipse(x, y, width / 2, width / 2, color)

    def polyline(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, width, color)

    def arc(self, cx, cy, rx, ry, a1, a2, width, color):
        steps = max(8, int(abs(a2 - a1) * 40))
        prev = None
        for i in range(steps + 1):
            a = a1 + (a2 - a1) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev, p, width, color)
            prev = p


# 5x7 bitmap font, rows top to bottom, 5 bits each
FONT = {
    'A': (14, 17, 17, 31, 17, 17, 17), 'B': (30, 17, 17, 30, 17, 17, 30),
    'C': (14, 17, 16, 16, 16, 17, 14), 'D': (28, 18, 17, 17, 17, 18, 28),
    'E': (31, 16, 16, 30, 16, 16, 31), 'F': (31, 16, 16, 30, 16, 16, 16),
    'G': (14, 17, 16, 23, 17, 17, 15), 'H': (17, 17, 17, 31, 17, 17, 17),
    'I': (14, 4, 4, 4, 4, 4, 14), 'J': (7, 2, 2, 2, 2, 18, 12),
    'K': (17, 18, 20, 24, 20, 18, 17), 'L': (16, 16, 16, 16, 16, 16, 31),
    'M': (17, 27, 21, 21, 17, 17, 17), 'N': (17, 25, 21, 19, 17, 17, 17),
    'O': (14, 17, 17, 17, 17, 17, 14), 'P': (30, 17, 17, 30, 16, 16, 16),
    'Q': (14, 17, 17, 17, 21, 18, 13), 'R': (30, 17, 17, 30, 20, 18, 17),
    'S': (15, 16, 16, 14, 1, 1, 30), 'T': (31, 4, 4, 4, 4, 4, 4),
    'U': (17, 17, 17, 17, 17, 17, 14), 'V': (17, 17, 17, 17, 17, 10, 4),
    'W': (17, 17, 17, 21, 21, 21, 10), 'X': (17, 10, 4, 4, 4, 10, 17),
    'Y': (17, 17, 10, 4, 4, 4, 4), 'Z': (31, 1, 2, 4, 8, 16, 31),
    ';': (0, 4, 4, 0, 4, 4, 8), '!': (4, 4, 4, 4, 4, 0, 4),
    ':': (0, 4, 4, 0, 4, 4, 0), '.': (0, 0, 0, 0, 0, 0, 4),
    "'": (4, 4, 8, 0, 0, 0, 0), '-': (0, 0, 0, 31, 0, 0, 0),
    '?': (14, 17, 1, 6, 4, 0, 4), ' ': (0, 0, 0, 0, 0, 0, 0),
}


def text(c, x, y, s, scale, color):
    """Draw s with its top-left at (x, y); scale = size of one font pixel."""
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for row_i, bits in enumerate(glyph):
            for col in range(5):
                if bits & (16 >> col):
                    c.rect(cx + col * scale, y + row_i * scale,
                           cx + (col + 1) * scale, y + (row_i + 1) * scale,
                           color)
        cx += 6 * scale
    return cx - x


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def outlined_ellipse(c, cx, cy, rx, ry, fill, outline=INK, ow=7):
    c.ellipse(cx, cy, rx + ow, ry + ow, outline)
    c.ellipse(cx, cy, rx, ry, fill)


def draw():
    c = Canvas()

    # --- room wall: vertical gradient ---
    for yy in range(SH):
        t = yy / SH
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.span(yy, 0, SW - 1, col)

    # --- monitor ---
    c.rrect(48, 38, 976, 648, 34, INK)
    c.rrect(58, 48, 966, 638, 28, MONITOR)
    c.rrect(86, 76, 938, 610, 18, SCREEN)
    # screen glow bands
    c.rrect(86, 470, 938, 610, 18, SCREEN_EDGE)
    c.rrect(86, 76, 938, 150, 18, (232, 250, 255))

    # mail header + gibberish the cat typed
    text(c, 112, 92, "TO: BOSS", 5, RED)
    text(c, 104, 138, "ASDFGHJKL;", 10, TEAL_TEXT)
    text(c, 104, 232, "QWERTYUIOP!!!", 9, (44, 110, 140))
    text(c, 104, 318, "ZXCVBNM????", 8, (90, 150, 175))
    # blinking cursor block after the gibberish
    c.rect(700, 318, 736, 374, TEAL_TEXT)

    # big red SENT stamp, top-right, overlapping the monitor corner
    c.ellipse(878, 156, 112, 112, WHITE)
    c.ellipse(878, 156, 103, 103, RED)
    c.ellipse(878, 156, 90, 90, WHITE)
    c.ellipse(878, 156, 84, 84, RED)
    tw = text_w("SENT!", 5)
    text(c, 878 - tw / 2, 156 - 18, "SENT!", 5, WHITE)
    # paper plane flying off the stamp
    c.polygon([(952, 232), (1002, 196), (978, 262), (964, 240)], WHITE)
    c.polygon([(964, 240), (978, 262), (958, 268)], KEY_ALT)

    # --- desk ---
    c.polygon([(0, 648), (1024, 648), (1024, 1024), (0, 1024)], DESK)
    c.polygon([(0, 648), (1024, 648), (1024, 686), (0, 686)], (170, 112, 70))
    c.rect(0, 978, 1024, 1024, DESK_FRONT)
    # monitor stand
    c.polygon([(462, 638), (562, 638), (596, 700), (428, 700)], MONITOR)

    # --- mouse pad + computer mouse (the accused) ---
    c.rrect(14, 742, 236, 986, 26, (34, 44, 70))
    c.rrect(24, 752, 226, 976, 22, (46, 58, 92))
    # cord curling from the mouse toward the keyboard
    cord = [(132, 850), (176, 812), (220, 818), (242, 852), (266, 872)]
    c.polyline(cord, 9, INK)
    c.polyline(cord, 5, (120, 130, 160))
    # mouse body, low on the pad so the accusing toe points at it
    # without touching it
    outlined_ellipse(c, 118, 912, 62, 68, MOUSE_BODY, ow=6)
    c.ellipse(118, 884, 48, 40, (128, 114, 196))
    # split line + scroll wheel
    c.line((118, 848), (118, 906), 6, MOUSE_DARK)
    c.rrect(108, 856, 128, 892, 9, INK)
    c.rrect(112, 860, 124, 888, 6, YELLOW)
    # a guilty little sweat drop on the mouse, too
    c.polygon([(204, 838), (220, 870), (188, 870)], SWEAT)
    c.ellipse(204, 872, 16, 12, SWEAT)

    # --- keyboard, in perspective, shifted right of the mouse pad ---
    kb = [(238, 668), (952, 668), (1012, 984), (178, 984)]
    c.polygon([(x, y + 16) for x, y in kb], INK)
    c.polygon(kb, KB_BASE)
    top = [(258, 684), (932, 684), (984, 960), (208, 960)]
    c.polygon(top, KB_TOP)

    def kb_point(u, v):
        """u across 0..1, v down 0..1 on the keyboard top face."""
        lx = top[3][0] + (top[0][0] - top[3][0]) * (1 - v)
        rx = top[2][0] + (top[1][0] - top[2][0]) * (1 - v)
        y = top[0][1] + (top[3][1] - top[0][1]) * v
        return (lx + (rx - lx) * u, y)

    rows_v = [(0.03, 0.24), (0.27, 0.48), (0.51, 0.72), (0.75, 0.97)]
    for ri, (v1, v2) in enumerate(rows_v):
        cols = 11
        for ci in range(cols):
            u1 = 0.015 + ci * (0.97 / cols)
            u2 = u1 + 0.97 / cols - 0.012
            quad = [kb_point(u1, v1), kb_point(u2, v1),
                    kb_point(u2, v2), kb_point(u1, v2)]
            col = KEY if (ri + ci) % 3 else KEY_ALT
            if ri == 0 and ci in (0, 10):
                col = (150, 170, 220)
            c.polygon(quad, col)
    # space bar
    quad = [kb_point(0.30, 0.75), kb_point(0.66, 0.75),
            kb_point(0.66, 0.97), kb_point(0.30, 0.97)]
    c.polygon(quad, KEY)
    # the big glowing ENTER key under the planted paw (right, row 3)
    enter = [kb_point(0.735, 0.50), kb_point(0.985, 0.50),
             kb_point(0.985, 0.74), kb_point(0.735, 0.74)]
    glow = [kb_point(0.72, 0.47), kb_point(0.995, 0.47),
            kb_point(0.995, 0.77), kb_point(0.72, 0.77)]
    c.polygon(glow, ENTER_GLOW)
    c.polygon(enter, ENTER)
    # label sits on the right half of the key, clear of the mashing paw
    ey = sum(p[1] for p in enter) / 4
    text(c, 862, ey + 2, "ENTER", 3, WHITE)

    # --- the cat ---
    # tail curling around the right side onto the keys
    # routed low, under the ENTER label, so the label stays readable
    tail = [(672, 742), (716, 806), (884, 942), (838, 972), (692, 962)]
    c.polyline(tail, 60, INK)
    c.polyline(tail, 46, ORANGE)
    for p in [(800, 878), (872, 936), (830, 962)]:
        c.ellipse(p[0], p[1], 24, 24, STRIPE)
    c.ellipse(686, 960, 28, 24, CREAM)

    # body sitting squarely on the keyboard, high enough that the
    # rows of keys stay visible around and below it
    outlined_ellipse(c, 512, 648, 222, 192, ORANGE, ow=8)
    # haunches spread over the keys
    outlined_ellipse(c, 340, 782, 116, 88, ORANGE, ow=7)
    outlined_ellipse(c, 684, 782, 116, 88, ORANGE_DARK, ow=7)
    # cream belly
    c.ellipse(512, 700, 128, 132, CREAM)
    # body stripes
    for (x1, y1, x2, y2) in [(330, 586, 382, 618), (694, 586, 642, 618),
                             (314, 668, 366, 686), (710, 668, 658, 686)]:
        c.line((x1, y1), (x2, y2), 16, STRIPE)
    # feet planted on the keys, toe beans toward the viewer
    for fx in (362, 642):
        outlined_ellipse(c, fx, 884, 76, 42, CREAM, ow=6)
        for tx in (-36, 0, 36):
            c.line((fx + tx, 858), (fx + tx, 884), 7, ORANGE_DARK)

    # pointing arm (viewer left): accusing the mouse, paw held clear
    # of it so the point reads as a point, not a touch
    c.line((358, 600), (222, 728), 92, INK)
    c.line((358, 600), (222, 728), 76, ORANGE)
    c.line((306, 640), (268, 678), 15, STRIPE)
    outlined_ellipse(c, 208, 742, 56, 48, CREAM, ow=6)
    # one accusing toe stretched toward the mouse
    c.line((182, 772), (146, 820), 34, INK)
    c.line((182, 772), (146, 820), 24, CREAM)
    c.ellipse(144, 824, 15, 15, PINK)
    for tx in (-26, 8):
        c.line((208 + tx, 708), (208 + tx, 738), 7, ORANGE_DARK)

    # planted arm (viewer right): paw mashing the left half of ENTER,
    # so the key's label stays readable beside it
    c.line((668, 602), (762, 776), 96, INK)
    c.line((668, 602), (762, 776), 80, ORANGE)
    c.line((714, 662), (738, 714), 15, STRIPE)
    # impact starburst where the paw lands
    for ang in (-2.6, -2.0, -1.2, -0.5, 0.1, 0.7):
        x1 = 772 + 80 * math.cos(ang)
        y1 = 812 + 60 * math.sin(ang)
        x2 = 772 + 120 * math.cos(ang)
        y2 = 812 + 90 * math.sin(ang)
        c.line((x1, y1), (x2, y2), 13, YELLOW)
    outlined_ellipse(c, 772, 812, 76, 54, CREAM, ow=7)
    for tx in (-40, -4, 32):
        c.line((772 + tx, 774), (772 + tx, 810), 8, ORANGE_DARK)
    c.ellipse(772, 842, 28, 15, PINK)
    # two keycaps popped clean off by the mash
    c.polygon([(918, 700), (968, 686), (978, 730), (928, 744)], KEY)
    text(c, 936, 698, "!", 5, RED)
    c.polygon([(706, 700), (748, 688), (754, 724), (712, 736)], KEY_ALT)
    text(c, 722, 696, ";", 5, TEAL_TEXT)

    # ears, tall and wide of the head so they read as ears
    c.polygon([(278, 356), (296, 148), (472, 262)], INK)
    c.polygon([(294, 342), (310, 176), (456, 264)], ORANGE)
    c.polygon([(552, 262), (730, 150), (748, 358)], INK)
    c.polygon([(568, 264), (716, 178), (732, 344)], ORANGE)

    # head — huge, close-up, carrying the gag
    outlined_ellipse(c, 512, 404, 242, 210, ORANGE, ow=8)
    # inner ears, drawn over the head silhouette near the tips
    c.polygon([(314, 284), (324, 200), (394, 254)], PINK)
    c.polygon([(712, 284), (702, 200), (632, 254)], PINK)
    # forehead stripes
    for (x1, y1, x2, y2) in [(512, 202, 512, 266), (444, 216, 460, 276),
                             (580, 216, 564, 276)]:
        c.line((x1, y1), (x2, y2), 19, STRIPE)
    # side stripes
    for (x1, y1, x2, y2) in [(288, 392, 352, 408), (736, 392, 672, 408)]:
        c.line((x1, y1), (x2, y2), 16, STRIPE)

    # cream muzzle
    c.ellipse(512, 522, 152, 94, CREAM)
    # blush
    c.ellipse(350, 508, 40, 24, PINK)
    c.ellipse(674, 508, 40, 24, PINK)

    # huge innocent eyes, pupils slid sideways toward the mouse
    for ex_c in (416, 608):
        outlined_ellipse(c, ex_c, 408, 64, 82, WHITE, ow=6)
        c.ellipse(ex_c - 26, 434, 30, 42, PUPIL)
        c.ellipse(ex_c - 36, 414, 11, 15, WHITE)
        c.ellipse(ex_c - 14, 454, 6, 8, WHITE)
    # raised, pleading eyebrows
    c.arc(416, 328, 62, 34, math.pi * 1.12, math.pi * 1.88, 13, STRIPE)
    c.arc(608, 328, 62, 34, math.pi * 1.12, math.pi * 1.88, 13, STRIPE)

    # nose + small caught "o" mouth
    c.polygon([(484, 496), (540, 496), (512, 528)], NOSE)
    c.line((512, 528), (512, 544), 7, INK)
    outlined_ellipse(c, 512, 572, 21, 27, (120, 44, 54), ow=5)
    c.ellipse(512, 586, 13, 10, PINK)
    # whiskers
    for (x1, y1, x2, y2) in [(392, 512, 258, 484), (392, 540, 262, 548),
                             (632, 512, 766, 484), (632, 540, 762, 548)]:
        c.line((x1, y1), (x2, y2), 6, WHITE)

    # sweat drop flying off the denial
    c.polygon([(792, 300), (822, 362), (762, 362)], SWEAT)
    c.ellipse(792, 364, 30, 22, SWEAT)
    c.ellipse(782, 358, 8, 12, WHITE)

    return c


def downscale(c):
    """Box-downscale the supersampled canvas to 1024x1024 RGB rows."""
    out = []
    for y in range(H):
        r0 = c.rows[2 * y]
        r1 = c.rows[2 * y + 1]
        row = bytearray(W * 3)
        for x in range(W):
            i = 6 * x
            j = 3 * x
            row[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2
            row[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2
            row[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2
        out.append(bytes(row))
    return out


def write_png(path, rows):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = "/output" if os.path.isdir("/output") else "."
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downscale(draw()))
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
