"""Tiny PNG reader (stdlib only) for checking tile seams in preview screenshots.

python3 tools/pngcheck.py IMAGE.png X0 X1 Y0 Y1
Prints, for each row y in [Y0, Y1), the x positions in [X0, X1) whose colour differs from the
pixel to their left by more than a threshold: the vertical borders on that row.
"""
import struct
import sys
import zlib


def read_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, w = 8, b"", 0
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", chunk[:10])
            bpp = {2: 3, 6: 4}[ctype]
        elif kind == b"IDAT":
            idat += chunk
        pos += 12 + n
    raw = zlib.decompress(idat)
    stride = w * bpp
    rows, prev = [], bytearray(stride)
    for y in range(h):
        f = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line))
        prev = line
    return w, h, bpp, rows


if __name__ == "__main__":
    path, x0, x1, y0, y1 = sys.argv[1], *map(int, sys.argv[2:6])
    w, h, bpp, rows = read_png(path)
    last = None
    for y in range(y0, min(y1, h)):
        r = rows[y]
        px = [r[x * bpp:x * bpp + 3] for x in range(w)]
        edges = [x for x in range(max(x0, 1), min(x1, w)) if sum(abs(px[x][k] - px[x - 1][k]) for k in range(3)) > 40]
        if edges != last:
            print(y, edges)
            last = edges
