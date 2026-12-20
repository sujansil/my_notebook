# Original reference from https://github.com/sujansil/HandWritten_Digit_Recognizer/blob/main/draw_digit.py
"""Draw a digit and classify it with the trained pure-Python network.

Place this file beside neural_network.py, model_io.py and
model_full_best.json. Run: python3 draw_digit.py
"""
import math
from pathlib import Path

SIZE = 112
SCALE = 3
BRUSH = 4.5


def prepare_digit(ink, size=SIZE):
    """Convert a square binary ink raster into 784 grayscale features."""
    if len(ink) != size * size:
        raise ValueError("Incorrect raster dimensions")

    points = [(i % size, i // size) for i, p in enumerate(ink) if p > 0]
    if not points:
        return None

    # Crop to the bounding box of the pen strokes.
    left = min(x for x, y in points)
    right = max(x for x, y in points)
    top = min(y for x, y in points)
    bottom = max(y for x, y in points)
    width = right - left + 1
    height = bottom - top + 1

    # Fit the crop inside 20 by 20 pixels, preserving its aspect ratio.
    scale = 20 / max(width, height)
    w = max(1, round(width * scale))
    h = max(1, round(height * scale))
    digit = [[0.0] * w for _ in range(h)]

    # Area resampling: each output pixel is the weighted average
    # of the input pixels whose areas overlap its source rectangle.
    for r in range(h):
        y0, y1 = r * height / h, (r + 1) * height / h
        for c in range(w):
            x0, x1 = c * width / w, (c + 1) * width / w
            total = 0.0
            for sy in range(math.floor(y0), min(height, math.ceil(y1))):
                wy = min(y1, sy + 1) - max(y0, sy)
                for sx in range(math.floor(x0), min(width, math.ceil(x1))):
                    wx = min(x1, sx + 1) - max(x0, sx)
                    total += ink[(top + sy) * size + left + sx] * wx * wy
            digit[r][c] = min(1.0, max(0.0, total / ((x1 - x0) * (y1 - y0))))

    # Centre the ink's intensity-weighted centre of mass near (13.5, 13.5).
    mass = sum(sum(row) for row in digit)
    cx = sum(c * digit[r][c] for r in range(h) for c in range(w)) / mass
    cy = sum(r * digit[r][c] for r in range(h) for c in range(w)) / mass
    ox = max(0, min(28 - w, round(13.5 - cx)))
    oy = max(0, min(28 - h, round(13.5 - cy)))

    # Paste into a black 28-by-28 image in row-major (flattened) order.
    result = [0.0] * (28 * 28)
    for r in range(h):
        for c in range(w):
            result[(oy + r) * 28 + ox + c] = digit[r][c]
    return result


def main():
    import tkinter as tk
    from model_io import load_model
    from neural_network import forward

    model_path = Path(__file__).with_name("model_full_best.json")
    W1, b1, W2, b2 = load_model(model_path)

    root = tk.Tk()
    root.title("Handwritten digit recognizer")
    root.resizable(False, False)

    ink = bytearray(SIZE * SIZE)
    last = None

    panel = tk.Frame(root, padx=16, pady=16)
    panel.pack()
    tk.Label(panel, text="Draw a digit (0–9)").grid(row=0, column=0)
    tk.Label(panel, text="Model input (28 × 28)").grid(row=0, column=1)

    canvas = tk.Canvas(panel, width=SIZE * SCALE, height=SIZE * SCALE,
                       bg="black", highlightthickness=0)
    canvas.grid(row=1, column=0, rowspan=3, padx=(0, 16))
    preview = tk.Canvas(panel, width=224, height=224, bg="black",
                        highlightthickness=0)
    preview.grid(row=1, column=1)

    result = tk.StringVar(value="Draw a digit, then press Predict.")
    tk.Label(panel, textvariable=result, font=("TkDefaultFont", 12),
             wraplength=224).grid(row=2, column=1)

    def stamp(x, y):
        # Each displayed white square is also recorded in our raster.
        for r in range(max(0, math.floor(y - BRUSH)),
                       min(SIZE, math.ceil(y + BRUSH) + 1)):
            for c in range(max(0, math.floor(x - BRUSH)),
                           min(SIZE, math.ceil(x + BRUSH) + 1)):
                if (c - x) ** 2 + (r - y) ** 2 <= BRUSH ** 2:
                    i = r * SIZE + c
                    if not ink[i]:
                        ink[i] = 1
                        canvas.create_rectangle(c * SCALE, r * SCALE,
                                                (c + 1) * SCALE, (r + 1) * SCALE,
                                                fill="white", outline="")

    def draw(event):
        nonlocal last
        x = max(0, min(SIZE - 1, event.x / SCALE))
        y = max(0, min(SIZE - 1, event.y / SCALE))
        if last is None:
            stamp(x, y)
        else:
            dx, dy = x - last[0], y - last[1]
            steps = max(1, math.ceil(math.hypot(dx, dy)))
            for i in range(1, steps + 1):
                stamp(last[0] + dx * i / steps, last[1] + dy * i / steps)
        last = (x, y)

    def start(event):
        nonlocal last
        last = None
        draw(event)

    def end(event):
        nonlocal last
        last = None

    def clear():
        nonlocal last
        ink[:] = bytearray(SIZE * SIZE)
        last = None
        canvas.delete("all")
        preview.delete("all")
        result.set("Draw a digit, then press Predict.")

    def predict():
        x = prepare_digit(ink)
        if x is None:
            result.set("Please draw a digit first.")
            return
        preview.delete("all")
        for i, p in enumerate(x):
            r, c = divmod(i, 28)
            v = round(p * 255)
            color = f"#{v:02x}{v:02x}{v:02x}"
            preview.create_rectangle(c * 8, r * 8, (c + 1) * 8, (r + 1) * 8,
                                     fill=color, outline="")
        _, _, _, probs = forward(x, W1, b1, W2, b2)
        predicted = probs.index(max(probs))
        result.set(f"Prediction: {predicted}\nProbability: {max(probs):.2%}")

    canvas.bind("<Button-1>", start)
    canvas.bind("<B1-Motion>", draw)
    canvas.bind("<ButtonRelease-1>", end)

    controls = tk.Frame(panel)
    controls.grid(row=3, column=0, columnspan=2, pady=(12, 0))
    tk.Button(controls, text="Clear", command=clear, width=12).pack(side="left", padx=4)
    tk.Button(controls, text="Predict", command=predict, width=12).pack(side="left", padx=4)
    root.bind("<Escape>", lambda e: clear())
    root.bind("<Return>", lambda e: predict())

    root.mainloop()


if __name__ == "__main__":
    main()

