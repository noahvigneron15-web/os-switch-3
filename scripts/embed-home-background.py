#!/usr/bin/env python3
"""Convert the compact RGB565 wallpaper asset into a C++ header for Epsilon."""

import argparse
import struct
from pathlib import Path

HEADER = struct.Struct("<4sHHHH")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("asset", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    data = args.asset.read_bytes()
    if len(data) < HEADER.size:
        raise SystemExit("Fond animé invalide : en-tête incomplet.")
    magic, width, height, frame_rate, frame_count = HEADER.unpack_from(data)
    expected_size = HEADER.size + width * height * frame_count * 2
    if magic != b"SWBG" or len(data) != expected_size:
        raise SystemExit("Fond animé invalide : format ou taille incorrecte.")
    if min(width, height, frame_rate, frame_count) <= 0:
        raise SystemExit("Fond animé invalide : dimensions ou cadence nulles.")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    pixels = memoryview(data)[HEADER.size:]
    with args.output.open("w", encoding="ascii", newline="\n") as out:
        out.write(
            "#pragma once\n#include <stdint.h>\n\n"
            "namespace Home {\nnamespace Background {\n"
            f"constexpr int k_frameWidth = {width};\n"
            f"constexpr int k_frameHeight = {height};\n"
            f"constexpr int k_frameRate = {frame_rate};\n"
            f"constexpr int k_frameCount = {frame_count};\n"
            "constexpr uint16_t k_frames[k_frameCount]"
            "[k_frameWidth * k_frameHeight] = {\n"
        )
        pixel_count = width * height
        values_per_line = 16
        for frame in range(frame_count):
            out.write("  {\n")
            frame_offset = frame * pixel_count * 2
            for start in range(0, pixel_count, values_per_line):
                count = min(values_per_line, pixel_count - start)
                values = struct.unpack_from(
                    f"<{count}H", pixels, frame_offset + start * 2
                )
                out.write(
                    "    " + ", ".join(f"0x{value:04X}" for value in values)
                    + ",\n"
                )
            out.write("  },\n")
        out.write("};\n}  // namespace Background\n}  // namespace Home\n")


if __name__ == "__main__":
    main()
