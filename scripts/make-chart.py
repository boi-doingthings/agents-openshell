#!/usr/bin/env python3
"""Regenerate the synthetic workshop chart. Requires Pillow and DejaVu Sans."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    chart = Image.new("RGB", (760, 420), "white")
    draw = ImageDraw.Draw(chart)
    title = ImageFont.truetype("DejaVuSans.ttf", 32)
    label = ImageFont.truetype("DejaVuSans.ttf", 24)
    draw.text((36, 25), "Cooling lab · sensor temperatures", font=title, fill="#112335")
    for index, (sensor, value) in enumerate((("A", 33), ("B", 47), ("C", 39))):
        y = 105 + 96 * index
        draw.text((36, y + 15), f"Sensor {sensor}", font=label, fill="#112335")
        end = 180 + 9 * value
        draw.rounded_rectangle((180, y, end, y + 56), radius=10, fill="#176779")
        draw.text((end + 15, y + 15), f"{value} °C", font=label, fill="#112335")
    chart.save(Path(__file__).resolve().parents[1] / "assets" / "cooling-lab.png")


if __name__ == "__main__":
    main()
