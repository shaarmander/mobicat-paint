"""Three originals for the oil studio. Each work has a hand-authored set of
motifs and a series of local decisions. There are no image inputs."""

import math
import random

import numpy as np

from .medium import use
from .oil import Mark

PALETTES = {
    "Nocturne": "10152c 235777 7ca1a0 dd6337 f5c354 fff2c5",
    "Citrus": "122b46 225585 3b7552 df4826 ff9d15 fff6d3",
    "After-Rain": "151d37 35537b 4892a1 e44128 ff9247 ffe198",
}


def blend(a, b, u):
    return bytes(round(x + (y - x) * u) for x, y in zip(bytes.fromhex(a), bytes.fromhex(b))).hex()


class Easel:
    def __init__(self, artist, seed, dx=0, dy=0, detail=True):
        self.artist = artist
        self.r = random.Random(seed)
        self.j = self.r.uniform
        self.dx = dx
        self.dy = dy
        self.detail = detail
        self.stage = "Ground"

    def __call__(
        self, c, *pts, tool=None, load=55, other=None, method="body", grain=1.0, pick=None, roll=0
    ):
        path = np.asarray(pts, float).reshape(-1, 3)
        path[:, 0] += self.dx
        path[:, 1] += self.dy
        w = path[:, 2].max()
        tool = tool or ("flat" if w > 137 else "filbert" if w > 21 else "round" if w > 9 else "liner")
        m = Mark(path.tolist(), c, tool, load, 0.9, grain, 0.14, other=other, group=self.stage, roll=roll)
        if self.artist is None:
            self.draft.append(m)
            return
        a, b, d = bytes.fromhex(c)
        family = (
            "white"
            if min(a, b, d) > 165
            else "black"
            if max(a, b, d) < 56
            else "blue"
            if d > a
            else "lake"
            if a > 1.8 * b
            else "earth"
        )
        m = use(m, family, method)
        if pick is not None:
            self.artist.consider(m, *pick)
        else:
            self.artist.apply(m)

    def oval(self, c, x, y, rx, ry, **kw):
        # Several sweeps around the turning form. The final rim hides
        # a broad centre stroke and leaves the direction of the paint.
        if max(rx, ry) < 34:
            if rx > ry:
                self(
                    c,
                    x - rx + ry * 0.52,
                    y,
                    ry * 0.85,
                    x,
                    y,
                    2 * ry,
                    x + rx - ry * 0.52,
                    y,
                    ry * 0.88,
                    **kw,
                )
            else:
                self(c, x, y - ry + rx * 0.48, rx, x, y, 2 * rx, x, y + ry - rx * 0.48, rx, **kw)
            return
        for a in [0, -0.49, 0.49, -0.805, 0.805]:
            keys = []
            for i in range(7):
                u = i / 3 - 1
                span = math.sqrt(1 - a * a)
                keys.extend(
                    [
                        x + rx * u * span * 0.95,
                        y + ry * a * math.sqrt(1 - (u * span * 0.95) ** 2),
                        max(2, ry * (0.64 if abs(a) < 0.7 else 0.40) * (0.37 + 0.63 * (1 - abs(u) ** 1.8))),
                    ]
                )
            self(c, *keys, **kw)

    def arc(self, c, x, y, rx, ry, start, end, w, **kw):
        keys = []
        for i, u in enumerate(np.linspace(start, end, max(4, math.ceil(abs(end - start) / 21)))):
            t = math.radians(u)
            keys.extend(
                [
                    x + rx * math.cos(t),
                    y + ry * math.sin(t),
                    w * (0.15 + 0.85 * abs(math.sin(math.pi * (u - start) / (end - start))) ** 0.53)
                    if i
                    else 0.65,
                ]
            )
        self(c, *keys, **kw)

    def field(self, colors):
        for i in range(11):
            y = i * 110 - 48
            d = self.j(-27, 27)
            s = i * (len(colors) - 1) / 10
            a = min(int(s), len(colors) - 2)
            c = blend(colors[a], colors[a + 1], s - a)
            self(
                c,
                -134,
                y,
                199,
                300,
                y + d,
                190,
                713,
                y + 13,
                181,
                1138,
                y - d,
                210,
                load=62,
                grain=0.71,
                other=blend(c, colors[a], 0.4),
            )


def night(p):
    j = p.j
    p.field(["101431", "174164", "3a808b", "182040"])
    p.stage = "Lunar light"
    if p.detail:
        for i in range(51):
            x = j(8, 990)
            y = j(11, 790)
            if math.hypot(x - 414, y - 409) < 325:
                continue
            p("59a8a4", x - 38, y + 13, 2, x, y, j(8, 34), x + 87, y - j(4, 35), 2, load=8, grain=1.4)
    p.oval("f2b74f", 409, 413, 318, 318, other="f7dc85", grain=0.56)
    p.arc("ffdd86", 409, 413, 305, 306, 113, 423, 27)
    if p.detail:
        for r in range(280, 15, -39):
            start = j(5, 230)
            p.arc(
                p.r.choice(["f6d783", "ffe497", "ecc170", "ffe8a3"]),
                410,
                412,
                r,
                r,
                start,
                start + 299,
                j(46, 88),
                load=29,
                grain=0.84,
            )
        for i in range(22):
            a = j(0, 6.28)
            r = j(157, 287)
            x = 408 + r * math.cos(a)
            y = 412 + r * math.sin(a)
            p("ffefac", x - 24, y, 1, x, y - 8, j(4, 28), x + 33, y - 13, 1, load=16)
        p.arc("fff3be", 409, 413, 317, 317, 154, 318, 9, method="impasto")
        for i in range(41):
            x = j(22, 970)
            y = j(22, 565)
            if math.hypot(x - 414, y - 409) < 340:
                continue
            k = j(2, 8)
            p("ffe5a3", x, y - k * 0.45, 1, x, y + k * 0.33, k, load=65)
        for x, y in [(789, 111), (929, 355), (97, 159), (834, 245), (53, 494)]:
            p("fff0be", x, y - 21, 0.4, x, y, 5, x + 1, y + 22, 0.6)
            p("ffd275", x - 12, y, 1, x, y - 1, 7, x + 12, y, 1)
    p.stage = "Silhouette"
    # The downstage shoulder and ears lean in different directions.
    p("13142a", 567, 690, 258, 624, 806, 458, 735, 1080, 668, other="161a32", grain=0.48)
    p("0f1226", 286, 350, 147, 276, 247, 98, 246, 147, 6, tool="filbert", grain=0.46)
    p("17162b", 248, 145, 4, 363, 222, 92, 446, 313, 143, grain=0.52)
    p("171428", 250, 151, 1, 309, 254, 112, 343, 395, 153, grain=0.4)
    p("121427", 612, 292, 135, 709, 199, 92, 774, 145, 6, grain=0.5)
    p("15172d", 780, 145, 4, 753, 284, 109, 726, 398, 152, grain=0.4)
    p("17172c", 765, 161, 6, 696, 271, 124, 653, 364, 108, grain=0.56)
    p.oval("13162b", 483, 485, 302, 244, other="18182e", grain=0.53)
    p(
        "121429",
        221,
        485,
        6,
        230,
        556,
        89,
        327,
        651,
        110,
        441,
        703,
        84,
        632,
        666,
        89,
        755,
        545,
        12,
        grain=0.63,
    )
    if not p.detail:
        return
    p("13162b", 297, 314, 1, 246, 383, 89, 222, 503, 73, 261, 588, 25, 321, 646, 4, grain=0.44)
    p("16182c", 713, 252, 3, 727, 376, 116, 727, 507, 134, 698, 599, 63, 632, 670, 2, grain=0.44)
    p("12152b", 782, 152, 1, 799, 300, 22, 796, 427, 31, 787, 513, 2)
    p("355375", 779, 159, 0.6, 801, 273, 5, 804, 399, 12, 787, 518, 0.3, load=39)
    p.stage = "Turn of the ears"
    p("884243", 267, 183, 2, 325, 247, 64, 381, 285, 2, other="bd6542")
    p("8d4649", 749, 193, 3, 700, 263, 72, 704, 339, 2, other="432340")
    for x, y, s in [(246, 149, 1), (775, 146, -1)]:
        p(
            "faaf4f",
            x - 2 * s,
            y + 145,
            0.8,
            x - 9 * s,
            y + 77,
            9,
            x,
            y,
            5,
            x + 70 * s,
            y + 40,
            0.5,
            load=84,
        )
        for i in range(21):
            t = j(0, 1)
            a = x + s * (18 + t * 47)
            b = y + 54 + 97 * t
            p(
                p.r.choice(["402240", "a85742", "eea354", "262241", "e7904e"]),
                a,
                b,
                1,
                a - s * j(13, 25),
                b - j(9, 39),
                j(3, 8),
                a - s * j(21, 35),
                b - j(34, 53),
                0.3,
                load=j(14, 62),
            )
    p.stage = "Soft midnight fur"
    p("283356", 290, 377, 2, 362, 303, 42, 501, 283, 47, 615, 304, 6, other="345375", load=32)
    p("223853", 539, 734, 2, 697, 736, 89, 839, 839, 92, 897, 1002, 1, load=39, other="214060")
    p("172743", 234, 482, 3, 265, 573, 64, 358, 650, 16, load=59)
    for i in range(95):
        a = j(0, math.tau)
        r = j(0.75, 1)
        x = 481 + 295 * r * math.cos(a)
        y = 486 + 220 * r * math.sin(a)
        if 374 < y < 547:
            continue
        dx = 42 * math.cos(a)
        dy = 28 * math.sin(a)
        p(
            p.r.choice(["233657", "0b1023", "233452", "131c34", "2e4e68"]),
            x - dx,
            y - dy,
            1,
            x,
            y,
            j(4, 26),
            x + dx * 0.62 + 8,
            y + dy * 0.6,
            1,
            load=j(12, 35),
        )
    for i in range(44):
        t = j(0, 1)
        x = 218 + 131 * t
        y = 572 + 133 * t
        p(
            p.r.choice(["e08c43", "fbbf61", "29365c"]),
            x + 5,
            y - 18,
            1,
            x - 14,
            y,
            j(1, 4),
            x - j(17, 37),
            y + j(3, 22),
            0.25,
            load=j(19, 61),
        )
    p("ffd472", 195, 503, 0.2, 194, 426, 6, 228, 344, 10, 238, 268, 0.5, load=78)
    p("f5a34f", 338, 281, 0.3, 412, 256, 5, 514, 250, 6, 596, 268, 0.1)
    p("3f6f8b", 786, 495, 1, 770, 558, 19, 728, 625, 8, 764, 588, 0.5)
    for s in (-1, 1):
        for i in range(32):
            y = j(394, 627)
            x = 494 + s * 301 * math.sqrt(1 - ((y - 470) / 249) ** 2)
            p(
                p.r.choice(["17213a", "213556", "1d2c4c", "1c2139"]),
                x - 34 * s,
                y + 31,
                0.3,
                x,
                y,
                j(6, 17),
                x + j(0, 26) * s,
                y - j(17, 32),
                0.2,
                load=43,
            )
    p.stage = "Amber eyes"
    for x, y, s in [(328, 445, -1), (566, 426, 1)]:

        def eye(c, *pts, s=s, x=x, y=y, **kw):
            path = np.array(pts, float).reshape(-1, 3)
            path[:, 0] = path[:, 0] * s + x
            path[:, 1] += y - 0.14 * s * (path[:, 0] - x)
            p(c, *path.ravel(), **kw)

        eye("080d1c", -79, 14, 6, -29, -6, 103, 39, -5, 108, 98, -30, 1)
        eye("d47d24", -70, 7, 2, -32, 1, 65, 26, -3, 85, 80, -22, 1, other="ffce48")
        eye("f5bd43", -66, 9, 1, -20, 14, 59, 30, 8, 66, 72, -16, 1, other="ffe271")
        for i in range(14):
            a = i / 13 * 2.53 + 0.28
            eye(
                "ffe18a",
                48 * math.cos(a),
                28 * math.sin(a),
                0.3,
                62 * math.cos(a),
                37 * math.sin(a),
                j(1, 5),
                load=45,
            )
        eye("090f1e", -10 * s, -42, 4, -10 * s, 0, 30, -12 * s, 39, 1, tool="filbert")
        eye("0e1326", -78, 11, 1, -28, -34, 14, 27, -41, 15, 93, -28, 1)
        eye("fbefa3", -54, 25, 1, -10, 44, 6, 38, 35, 8, 65, 8, 0.4)
        eye("77a1af", -30 * s, -21, 1, -14 * s, -25, 10, 15 * s, -16, 0.2)
        eye("fff9ce", -23 * s, -22, 3, -19 * s, -16, 15, -12 * s, -15, 1, method="impasto")
        eye("fff4ba", 18 * s, 12, 0.4, 20 * s, 15, 6, pick=("light", 0.93))
        eye("48627b", -75, -49, 1, -22, -80, 11, 45, -78, 1, load=26)
    p.stage = "Satin collar"
    p("611d31", 349, 694, 3, 481, 759, 47, 686, 720, 55, 767, 664, 2, other="9f332e")
    p("d54426", 372, 721, 3, 498, 755, 26, 664, 726, 29, 745, 687, 0.5)
    p("ff8b39", 419, 743, 2, 526, 761, 6, 635, 739, 1, method="impasto")
    p.oval("c27132", 474, 803, 33, 36)
    p.arc("ffcb56", 474, 803, 27, 29, 92, 344, 11)
    p("fff1a3", 450, 792, 1, 459, 784, 12, 478, 778, 2)
    p("392338", 450, 814, 3, 474, 813, 8, 499, 804, 3)
    p.stage = "Muzzle and whiskers"
    for x, y, s in [(372, 565, -1), (492, 555, 1)]:
        p("222842", x - s * 52, y, 4, x, y - 9, 69, x + s * 84, y - 23, 3, other="354663", load=27)
        for i in range(13):
            a = x + j(-37, 37)
            b = y + j(-10, 22)
            p("526681", a, b, 0.4, a + s * j(3, 11), b - 2, j(1, 4), load=31)
    p("b06b64", 390, 519, 1, 427, 523, 33, 464, 511, 1, other="81505c")
    p("d89577", 398, 516, 1, 422, 511, 6, 452, 510, 0.6)
    p("080e1b", 426, 534, 3, 429, 571, 6, 398, 597, 6, 360, 581, 0.2)
    p("070d19", 426, 568, 4, 458, 591, 7, 504, 571, 0.4)
    for x, y, s in [(347, 548, -1), (522, 536, 1)]:
        for i in range(8):
            h = y + i * 8
            p(
                p.r.choice(["fff0af", "a4b9bd", "dbb175"]),
                x,
                h,
                0.6,
                x + 84 * s,
                h - 14,
                2.7,
                x + s * 201,
                h - 36 + i * 10,
                1.7,
                x + s * j(255, 336),
                h - 68 + 16 * i,
                0.34,
                load=44,
                tool="liner",
                pick=("light", 0.48) if i % 3 == 2 else None,
            )
    p.stage = "Foreground"
    for x, y, s in [(38, 1044, 1), (1016, 894, -1), (160, 1037, 1)]:
        p("0f2532", x, y, 12, x + 44 * s, y - 150, 9, x + 98 * s, y - 319, 2)
        for i in range(10):
            h = y - i * 29
            u = x + s * i * 9
            d = (-1) ** i * s
            p(
                p.r.choice(["17656b", "184555", "11626b", "427f79"]),
                u,
                h,
                1,
                u + 60 * d,
                h - 59,
                j(18, 44),
                u + 114 * d,
                h - j(82, 155),
                0.4,
                other="112e44",
            )
            p("7eae88", u, h, 2, u + 57 * d, h - 58, 3, u + 97 * d, h - 96, 0.5, load=48)


def citrus(p):
    j = p.j
    p.field(["184254", "17646b", "24656a", "143e4b"])
    p.stage = "Linen"
    # A raking window casts its diagonal across the table.
    p(
        "589785",
        -108,
        514,
        140,
        284,
        275,
        267,
        757,
        17,
        242,
        1016,
        -106,
        140,
        load=37,
        other="8cad7a",
        grain=1.45,
    )
    p("72ac8b", -124, 670, 138, 418, 344, 152, 981, 95, 105, load=25, grain=1.51)
    p("124351", -25, 377, 10, 315, 171, 28, 732, -57, 2, method="scumble")
    p("164354", 173, -45, 17, 352, 276, 29, 561, 660, 3, load=32)
    if p.detail:
        for i in range(40):
            x = j(0, 996)
            y = j(0, 999)
            p(
                p.r.choice(["98b47e", "18656a", "276b6c"]),
                x,
                y,
                3,
                x + 75,
                y - 49,
                j(8, 57),
                x + 149,
                y - 96,
                2,
                method="scumble",
            )
    p("112c3d", 130, 787, 1, 400, 800, 211, 786, 776, 192, 1019, 678, 1, load=61)
    p.stage = "Porcelain"
    p.oval("102441", 502, 603, 436, 304, other="264662")
    p.oval("e6d9b6", 482, 555, 424, 288, other="fff2ca", grain=0.62)
    p.oval("acbdbc", 477, 552, 369, 226, other="e1d7b1", grain=0.75)
    for y, rx, ry, c, w in [
        (553, 404, 277, "fff2d3", 41),
        (558, 418, 284, "244980", 14),
        (556, 378, 246, "204381", 10),
        (555, 351, 229, "fbf0ca", 19),
    ]:
        p.arc(c, 483, y, rx, ry, 33, 399, w)
    if p.detail:
        for start in [159, 303, 355, 39]:
            p.arc("fff7cd", 482, 550, 420, 284, start, start + 94, j(4, 9), method="impasto")
        for i in range(42):
            t = math.tau * i / 42
            c = math.cos(t)
            s = math.sin(t)
            x = 482 + 395 * c
            y = 555 + 260 * s
            p("244579", x - c * 14, y - s * 11, 1, x + 4 * s, y - 4 * c, 13, x + c * 17, y + s * 11, 1)
            p("377099", x - 23 * s, y + 16 * c, 1, x - 19 * s, y + 14 * c, 6, load=66)
        for i in range(12):
            p.arc(
                "567585",
                481,
                560,
                334 - i * 6,
                201 - i * 6,
                10 + i * 11,
                100 + i * 11,
                j(4, 17),
                method="glaze",
            )
    p.stage = "Orchard"

    def leaf(x, y, dx, dy, w, c):
        p(
            c,
            x,
            y,
            1,
            x + dx * 0.43 + dy * 0.06,
            y + dy * 0.44 - dx * 0.04,
            w,
            x + dx * 0.81,
            y + dy * 0.8,
            w * 0.51,
            x + dx,
            y + dy,
            1,
            other="123d3d",
        )
        p(
            "9caa3d",
            x,
            y,
            1,
            x + dx * 0.48,
            y + dy * 0.42,
            w * 0.34,
            x + dx * 0.96,
            y + dy * 0.92,
            1,
            load=47,
            other="4d8038",
        )
        p("c4bd58", x, y, 1, x + dx * 0.44, y + dy * 0.41, 4, x + dx * 0.84, y + dy * 0.8, 0.4)

    p("674327", 208, 411, 11, 246, 239, 14, 397, 176, 13, 596, 137, 8, 883, 72, 2)
    for l in [
        (247, 279, -168, -104, 81),
        (284, 223, -7, -187, 87),
        (354, 190, 149, -140, 74),
        (483, 157, 73, 156, 89),
        (656, 128, 202, 77, 100),
        (655, 134, -103, -95, 53),
        (819, 90, 132, 80, 58),
        (783, 99, -45, -98, 54),
    ]:
        leaf(*l, p.r.choice(["46773a", "517f39", "244c32"]))

    def fruit(x, y, r):
        p(
            "2f394b",
            x - r * 0.76,
            y + r * 0.49,
            8,
            x + 0.25 * r,
            y + r * 0.52,
            r * 0.98,
            x + 1.1 * r,
            y + r * 0.55,
            r * 0.54,
            x + 1.36 * r,
            y + r * 0.43,
            2,
            other="415757",
        )
        p.oval("d03914", x, y, r, r * 0.945, other="ab3018", grain=0.68)
        p.arc("d64314", x, y, r * 0.91, r * 0.86, 206, 571, r * 0.24, other="cf4015")
        p.arc("b53618", x, y, r * 0.91, r * 0.89, 349, 547, r * 0.22)
        p.oval("f16611", x - r * 0.09, y - r * 0.1, r * 0.91, r * 0.79, other="ee7212")
        p.oval("ff9510", x - r * 0.21, y - r * 0.25, r * 0.71, r * 0.59, other="ffb519")
        if not p.detail:
            return
        for i in range(26):
            a = j(0, math.tau)
            k = j(0.28, 0.86)
            c = (
                p.r.choice(["ffb025", "ff9719", "ffcc40"])
                if math.sin(a) + math.cos(a) * 0.62 < -0.05
                else p.r.choice(["df4213", "f77212", "f48c18"])
            )
            p.arc(
                c,
                x - r * 0.045,
                y - r * 0.03,
                r * k,
                r * 0.92 * k,
                math.degrees(a) - 23,
                math.degrees(a) + 21,
                j(9, 45),
                load=j(12, 43),
                grain=1.4,
            )
        p.arc("ffcf47", x, y, r * 0.97, r * 0.924, 180, 302, 13, method="impasto")
        p.arc("ff7722", x, y, r * 0.94, r * 0.911, 17, 103, 8)
        for i in range(23):
            a = j(3.32, 4.62)
            k = j(0.37, 0.81)
            u = x + r * k * math.cos(a)
            v = y + r * k * math.sin(a)
            p(
                p.r.choice(["ffed95", "ffb91e", "ffdf61"]),
                u,
                v,
                1,
                u + 6,
                v - 5,
                j(3, 12),
                tool="knife",
                load=j(27, 91),
            )
        u = x - r * 0.14
        v = y - r * 0.65
        p("963512", u - 27, v - 6, 1, u, v, 20, u + 20, v - 4, 1)
        for a in range(5):
            p("5b6921", u, v, 8, u + 22 * math.cos(a * 1.257), v + 12 * math.sin(a * 1.257), 0.6)
        p("364527", u, v, 12, u + 2, v - 16, 9, u + 9, v - 28, 4)
        p("fdd14a", u - 2, v - 4, 2, u - 1, v - 22, 3)

    fruit(576, 391, 163)
    fruit(326, 529, 184)
    leaf(304, 391, -155, -103, 85, "22482b")
    leaf(294, 391, 137, -120, 94, "315b26")
    leaf(567, 268, 155, -17, 72, "26452b")
    p.stage = "Cut fruit"
    p("4f464b", 433, 696, 5, 673, 717, 112, 895, 658, 2)
    p.oval("de4e15", 641, 618, 186, 127, other="a72d16")
    p.arc("fa7b12", 636, 608, 170, 119, -32, 170, 41)
    p.oval("ffdd84", 630, 575, 182, 118)
    p.arc("fff0bd", 630, 574, 178, 114, 40, 409, 23)
    p.oval("ff9a21", 630, 575, 153, 95, other="f47716")
    if not p.detail:
        return
    for i in range(11):
        t = math.tau * i / 11
        for k in range(7):
            a = t + (k + 0.5) * math.tau / 77
            dx = 149 * math.cos(a)
            dy = 91 * math.sin(a)
            p(
                p.r.choice(["ffb916", "f16910", "ffd452", "ff8d0a"]),
                630 + dx * 0.12,
                575 + dy * 0.14,
                1,
                630 + dx * 0.66,
                575 + dy * 0.68,
                j(8, 21),
                630 + dx,
                575 + dy,
                2,
                load=52,
            )
        p(
            "ffedac",
            630,
            575,
            4,
            629 + 79 * math.cos(t + 0.04),
            574 + 44 * math.sin(t + 0.04),
            5,
            630 + 162 * math.cos(t),
            575 + 107 * math.sin(t),
            4,
        )
    p.oval("fff2bc", 630, 575, 24, 12)
    for i in range(19):
        a = j(0, math.tau)
        r = j(0.35, 0.94)
        x = 629 + 155 * r * math.cos(a)
        y = 575 + 94 * r * math.sin(a)
        p(
            "fff6b8",
            x,
            y,
            1,
            x + 8 * math.cos(a),
            y + 6 * math.sin(a),
            5,
            x + 19 * math.cos(a),
            y + 15 * math.sin(a),
            1,
            pick=("light", 0.91) if i % 2 == 0 else None,
            method="impasto",
        )
    p.stage = "Blossom"
    leaf(794, 815, 157, -51, 74, "436622")
    leaf(776, 830, -81, 134, 72, "365623")
    for x, y, r in [(770, 830, 50), (404, 150, 34), (231, 799, 32)]:
        for i in range(5):
            a = i * math.tau / 5 + 0.33
            p(
                "fff8d9",
                x,
                y,
                3,
                x + math.cos(a) * r * 0.64,
                y + math.sin(a) * r * 0.64,
                r * 0.76,
                x + math.cos(a) * r,
                y + math.sin(a) * r,
                4,
                other="eeddb4",
                method="impasto",
            )
        p.oval("f6a724", x, y, 12, 10)
        for i in range(7):
            a = j(-9, 10)
            b = j(-7, 7)
            p("fff2a0", x + a, y + b, 1, x + a + 4, y + b - 4, 6)


def rain(p):
    # Lanterns after a shower. Keep the brightest values off the centerline.
    j = p.j
    p.field(["18233f", "546898", "efa190", "535c85", "142842"])
    p.stage = "Last light"
    p("ffb482", 250, 549, 3, 533, 530, 246, 783, 502, 13, other="fce2b0", load=42)
    for i in range(13):
        x = 267 + i * 36
        y = j(249, 513)
        p(
            p.r.choice(["58638b", "686386", "374972"]),
            x,
            y,
            53,
            x - 6,
            513,
            65,
            x,
            641,
            42,
            tool="flat",
            load=32,
        )
    p("424678", 550, 105, 2, 551, 183, 15, 551, 454, 62, tool="flat")
    for i in range(5):
        y = i * 41 + 226
        w = 24 + i * 3
        p("516084", 551 - w, y - 22, 1, 551, y + 4, 22, 551 + w, y - 22, 1, other="8c829c")
        p("eba78a", 551 + w, y - 20, 1, 551 + w - 8, y - 1, 6)
    p("ffd692", 551, 97, 1, 551, 110, 7)
    p.stage = "Eaves"
    for s in [-1, 1]:
        o = 500 + 500 * s

        def side(c, *pts, s=s, o=o, **kw):
            arr = np.asarray(pts, float).reshape(-1, 3)
            arr[:, 0] = o - s * arr[:, 0]
            p(c, *arr.ravel(), **kw)

        side(
            "13203b", -54, -80, 409, 69, 302, 418, 133, 574, 421, 111, 690, 314, tool="flat", other="222949"
        )
        for i in range(4):
            x = 345 - i * 103
            y = 283 - i * 142 + (35 if s == 1 else 0)
            c = ["394672", "28365a", "1b2441", "141e32"][i]
            side(c, x, y, 127, x + 13, 435, 136, x + 18, 644 + i * 24, 120, tool="flat")
            side("111932", x - 81, y - 78, 1, x + 19, y + 11, 46, x + 108, y + 42, 5)
            side("263759", x - 90, y - 99, 3, x + 17, y - 7, 26, x + 112, y + 34, 1)
            side("141831", x - 83, y - 78, 6, x - 69, 312, 23, x - 57, 682, 13)
            side("e17f5d", x + 73, y + 58, 1, x + 60, y + 143, 7, x + 62, 597, 1, load=30)
        side("16203b", -46, 231, 61, 177, 416, 74, 425, 569, 9)
        side("0f142a", -67, 466, 138, 133, 515, 96, 393, 607, 4)
        side("19243f", -51, 711, 74, 142, 695, 61, 394, 649, 7)
        if p.detail:
            for i in range(56):
                x = j(4, 387)
                y = j(354, 664)
                w = (1 - x / 520) * j(6, 25)
                side(
                    p.r.choice(["91404c", "263e61", "31517a", "714258", "ffa654"]),
                    x,
                    y,
                    w * 0.5,
                    x + 3,
                    y + j(11, 48),
                    w,
                    load=j(14, 48),
                    tool="flat",
                )
            for i in range(8):
                x = i * 48 + 14
                side("11162b", x, 442 + x * 0.33, 8, x + 7, 558 + x * 0.16, 12, x + 11, 711 - x * 0.19, 7)
                side("e78963", x + 9, 543 + x * 0.13, 2, x + 12, 594 + x * 0.09, 6, method="impasto")
            side("142343", 0, 479, 14, 124, 516, 9, 411, 607, 0.3)
            side("121d33", 0, 614, 19, 147, 624, 17, 421, 637, 0.3)
    p.stage = "Wet pavement"
    p("22426a", -116, 833, 98, 299, 759, 176, 521, 720, 153, 726, 767, 154, 1114, 813, 115, other="4c7895")
    for i in range(6):
        x = 85 + i * 156
        p(
            ["c63332", "ff7836", "47638e", "ffa967", "b44e58", "d74437"][i],
            470 + (x - 470) * 0.56,
            647,
            12,
            x,
            782,
            j(55, 87),
            x + (x - 510) * 0.35,
            1046,
            j(22, 150),
            tool="flat",
            method="scumble",
        )
    if p.detail:
        for i in range(189):
            y = j(664, 1048)
            t = (y - 648) / 350
            x = j(0, 1000)
            dx = j(19, 117) * (0.5 + t)
            if (abs(x - (228 - t * 153)) < 87 or abs(x - (739 + t * 170)) < 83) and p.r.random() < 0.71:
                c = p.r.choice(["ed5929", "e73928", "fd983c", "ffda82", "a13f47"])
            elif abs(x - 514) < 113 and p.r.random() < 0.72:
                c = p.r.choice(["ffcc91", "f6a677", "f07e50"])
            else:
                c = p.r.choice(["151a32", "143252", "164766", "58a9b0", "346592", "282843"])
            p(
                c,
                x - dx * 0.5,
                y,
                1,
                x,
                y + j(-4, 5),
                j(4, 23),
                x + dx * 0.47,
                y + 3,
                0.5,
                tool="knife" if i % 4 == 0 else "filbert",
                load=j(14, 69),
                grain=1.38,
            )
    if p.detail:
        for i in range(37):
            x, y = j(20, 983), j(701, 1000)
            if abs(x - 510) < 54:
                continue
            c = "ffac48" if abs(x - 500) > 240 else "6bc4c2"
            p(c, x - 38, y + 1, 0.5, x, y, j(3, 11), x + 49, y - 1, 0.5, tool="knife", load=73)
    p.stage = "Strings of lanterns"
    for y in [65, 91, 153]:
        p("131b30", 89, y - 48, 6, 360, y + 81, 4, 617, y + 133, 3, 920, y + 18, 4, load=51)

    def lantern(x, y, r):
        p("17162e", x - 6, y - r * 2, 3, x, y - r, 4)
        p.oval("98203a", x, y, r, 1.2 * r, other="e84628")
        p.oval("ff4b21", x, y, 0.82 * r, r)
        p.oval("ff9e32", x, y, 0.53 * r, 0.95 * r, load=70, other="ff7520")
        p("ffdc75", x - 5, y - r * 0.76, 1, x - 6, y, r * 0.45, x - 6, y + r * 0.78, 1, method="impasto")
        for side in [-1, 1]:
            p(
                "25192b",
                x - 0.57 * r,
                y + side * r,
                1,
                x,
                y + side * r,
                r * 0.33,
                x + r * 0.54,
                y + side * r,
                1,
            )
        if p.detail:
            for k in (-0.65, -0.27, 0.2, 0.63):
                p(
                    "d53825",
                    x - r * 0.85,
                    y + k * r,
                    1,
                    x,
                    y + k * r + r * 0.1,
                    3,
                    x + r * 0.89,
                    y + k * r,
                    1,
                    load=47,
                )
            p("f84d21", x, y + r, 3, x + 3, y + 1.51 * r, 5, x + 6, y + 1.65 * r, 0.2)
            p(
                "fff5a1",
                x - 0.25 * r,
                y - r * 0.38,
                1,
                x - r * 0.34,
                y - 1,
                r * 0.16,
                x - 0.39 * r,
                y + 0.53 * r,
                0.4,
                pick=("light", 0.86),
            )

    for s in [-1, 1]:
        for x, y, r in [
            (98, 507, 13),
            (141, 478, 19),
            (206, 424, 24),
            (273, 351, 35),
            (357, 258, 47),
            (466, 137, 64),
        ]:
            lantern(497 + x * s, y + (34 if s == 1 else 0), r * (1 if s < 0 else 0.86))
    p.stage = "Under the umbrella"

    def figure(x, y, r, c):
        p(
            "10152c",
            x - r * 0.3,
            y + r * 0.22,
            2,
            x,
            y + 0.64 * r,
            0.47 * r,
            x - r * 0.11,
            y + 1.28 * r,
            0.71 * r,
            x,
            y + 1.41 * r,
            0.16 * r,
        )
        p(
            "11172c",
            x - r * 0.17,
            y + 1.22 * r,
            0.2 * r,
            x - 0.23 * r,
            y + 1.91 * r,
            0.16 * r,
            x - 0.39 * r,
            y + 2.35 * r,
            0.12 * r,
        )
        p(
            "101529",
            x + r * 0.03,
            y + 1.12 * r,
            0.25 * r,
            x + r * 0.09,
            y + 1.84 * r,
            0.19 * r,
            x + r * 0.18,
            y + 2.15 * r,
            0.16 * r,
        )
        p(
            "13152a",
            x - 0.35 * r,
            y + 2.38 * r,
            1,
            x - r * 0.33,
            y + 2.36 * r,
            r * 0.12,
            x - 0.18 * r,
            y + 2.37 * r,
            1,
        )
        p.oval("141329", x, y + r * 0.19, r * 0.24, r * 0.26)
        p(
            "121427",
            x - r,
            y + 0.2 * r,
            2,
            x - 0.48 * r,
            y + 0.03 * r,
            0.42 * r,
            x + r * 0.29,
            y,
            0.46 * r,
            x + r,
            y + 0.1 * r,
            2,
        )
        p(
            c,
            x - r,
            y + 0.15 * r,
            1,
            x - 0.62 * r,
            y - 0.19 * r,
            0.32 * r,
            x,
            y - 0.31 * r,
            0.53 * r,
            x + r * 0.58,
            y - 0.25 * r,
            0.39 * r,
            x + r,
            y + r * 0.09,
            2,
            other="a73934",
        )
        p(
            c,
            x - 0.98 * r,
            y + 0.13 * r,
            1,
            x - r * 0.44,
            y - 0.05 * r,
            0.28 * r,
            x + r * 0.25,
            y - 0.07 * r,
            0.31 * r,
            x + 0.98 * r,
            y + 0.09 * r,
            0.4,
        )
        p(
            "ffb768",
            x - r,
            y + 0.14 * r,
            0.4,
            x - r * 0.68,
            y - 0.28 * r,
            5,
            x - r * 0.24,
            y - 0.52 * r,
            7,
            x + r * 0.42,
            y - 0.49 * r,
            1,
        )
        p(
            "ff874a",
            x - r * 0.05,
            y - 0.53 * r,
            1,
            x - r * 0.43,
            y - 0.34 * r,
            5,
            x - r * 0.61,
            y + 0.049 * r,
            2,
        )
        p("121728", x, y - 0.55 * r, 3, x - 3, y - 0.66 * r, 4)
        p(
            "b75546",
            x + 0.19 * r,
            y + r * 0.22,
            1,
            x + r * 0.24,
            y + r * 0.5,
            8,
            x + 0.27 * r,
            y + r * 0.93,
            0.4,
        )

    figure(421, 615, 36, "324263")
    figure(691, 602, 44, "433860")
    figure(550, 567, 115, "f33324")
    if not p.detail:
        return
    p("13182e", 508, 840, 4, 562, 880, 38, 526, 1005, 8, method="scumble")
    p("255575", 531, 612, 2, 521, 651, 15, 502, 714, 3)
    p("efa359", 535, 614, 1, 516, 638, 5, 510, 679, 0.5, method="impasto")
    for i in range(35):
        x = j(39, 978)
        y = j(801, 1013)
        p(
            p.r.choice(["ffa24b", "ffee99", "51a4ba"]),
            x,
            y,
            1,
            x + 19,
            y,
            4,
            x + j(28, 71),
            y + 1,
            0.3,
            method="impasto",
            pick=("light", 0.74) if i % 6 == 0 else None,
        )
    for i in range(49):
        x = j(2, 975)
        y = j(1, 790)
        p("adcfe7", x, y, 0.2, x - 5, y + 19, 1.4, x - 19, y + 69, 0.2, load=13)
