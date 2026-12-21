"""Generate the First Strike display LUT with Python's standard library."""

import argparse
import math
from pathlib import Path


def smooth(low, high, value):
    t = max(0, min(1, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def lobe(hue, center, width):
    d = abs(hue - center)
    return math.exp(-0.5 * (min(d, 360 - d) / width) ** 2)


def transform(r, g, b, amount):
    # Bias the enamel and warm bands. Leave neutral steel and bright windows alone.
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    hi, lo = max(r, g, b), min(r, g, b)
    c = hi - lo
    if c == 0:
        return r, g, b
    if hi == r:
        h = (g - b) / c
    elif hi == g:
        h = 2 + (b - r) / c
    else:
        h = 4 + (r - g) / c
    h = (h * 60) % 360
    chroma = smooth(0.007, 0.055, c)
    mids = smooth(0.024, 0.175, y) * (1 - smooth(0.71, 0.985, y))
    band = 0.199 + 0.088 * lobe(h, 34, 22) + 0.52 * lobe(h, 154, 29)
    boost = amount * mids * chroma * band * (1 - 0.68 * smooth(0.19, 0.68, c))
    boost *= 1 - smooth(0.90, 0.982, hi)
    room = min(lo / max(1e-9, y - lo), (1 - hi) / max(1e-9, hi - y))
    boost = 0 if room < 0.00001 else room * math.tanh(boost / room)
    return tuple(x + boost * (x - y) for x in (r, g, b))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--amount", type=float, default=1.0, help="0 gives an identity cube")
    p.add_argument("--size", type=int, choices=[17, 33, 65], default=65)
    p.add_argument("--replace", action="store_true")
    args = p.parse_args()
    if not 0 <= args.amount <= 4:
        p.error("Choose an amount from 0 to 4")
    args.out.parent.mkdir(exist_ok=True, parents=True)
    grid = [i / (args.size - 1) for i in range(args.size)]
    with args.out.open(
        "w" if args.replace else "x", encoding="ascii", newline="\r\n"
    ) as f:
        f.write('TITLE "Yield First Strike - Vivid"\n')
        f.write(f"LUT_3D_SIZE {args.size}\n")
        for b in grid:
            for g in grid:
                for r in grid:
                    color = transform(r, g, b, args.amount)
                    f.write("{:.7f} {:.7f} {:.7f}\n".format(*color))


if __name__ == "__main__":
    main()
