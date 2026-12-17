import math

ESC = "\033["
RESET = ESC + "0m"


def rgb(value):
    return ESC + "38;2;" + ";".join(map(str, value)) + "m"


def palette(code):
    color = bytes.fromhex(code)

    def mix(other, t):
        return rgb([round(a * (1 - t) + b * t) for a, b in zip(color, other)])

    return [
        mix((25, 27, 38), 0.82),
        mix((70, 78, 91), 0.7),
        mix((168, 176, 187), 0.74),
        mix((227, 232, 240), 0.82),
        rgb((249, 253, 255)),
        mix((8, 9, 23), 0.64),
        mix((10, 11, 26), 0.29),
        rgb(color),
        mix((255, 255, 255), 0.53),
    ]


def eye(w, h, x, y, opening, colors, pupil=1, shine=0, aspect=2, scale=1, light=0):
    for i in range(h):
        row = []
        prev = None
        for j in range(w):
            u = (2 * j + 1 - w) / (0.95 * w)
            v = (2 * i + 1 - h) / (0.95 * w / aspect)
            n = (71 * i + 31 * j + 13 * i * j) % 101 / 101
            arch = max(0, 1 - abs(u) ** 1.74)
            edge = min(
                v - arch * (0.09 - 0.60 * opening), arch * (0.09 + 0.38 * opening) - v
            )
            r = math.hypot(u - x, v - y) / (0.45 * scale)
            col, ch = 0, " .:  ."[int(6 * n)]
            if arch and opening < 0.12 and abs(v - 0.09 * arch) < 2.1 / w:
                col, ch = 7, "─"
            elif arch and edge >= 0:
                if r > 1:
                    b = min(1, edge * 6) * (0.75 + 0.25 * n)
                    col, ch = 2 + round(2 * b), "+*x%#@"[round(5 * b)]
                elif r > 0.335 * pupil:
                    b = min(1, (1 - r) * 1.25 + 0.27 * n + light * 0.25)
                    col, ch = 5 + round(3 * b), ".:+*%#"[round(5 * b)]
                    if math.hypot(u - x + 0.105 + shine, v - y + 0.12) < 1.7 / w:
                        col, ch = 4, "+"
                else:
                    ch = " "
            elif arch and abs(edge) < 1.8 / w:
                col, ch = 1, "-"
            if prev != col and ch != " ":
                row.append(colors[col])
                prev = col
            row.append(ch)
        yield "".join(row) + RESET
