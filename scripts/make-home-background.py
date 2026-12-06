#!/usr/bin/env python3
"""Create assets/home_background.rgb565 from an image or a video."""

import argparse
import struct
import subprocess
import tempfile
from pathlib import Path


def image_frames(source, width, height, frame_count):
    try:
        from PIL import Image
    except ImportError:
        raise SystemExit("Pillow est requis : python3 -m pip install pillow")

    if source.suffix.lower() in (".mp4", ".mov", ".avi", ".mkv", ".webm", ".gif"):
        raise ValueError("Utilise ffmpeg pour convertir les vidéos.")

    image = Image.open(source).convert("RGB")
    image = image.resize((width, height), Image.Resampling.LANCZOS)
    frame = bytes(image.getdata()) if hasattr(image, "getdata") else b""
    if not frame:
        raise SystemExit("Impossible de lire l'image.")
    return [image.tobytes()]


def video_frames(source, width, height, frame_count, frame_rate):
    with tempfile.TemporaryDirectory() as tmp:
        pattern = str(Path(tmp) / "frame-%03d.png")
        command = [
            "ffmpeg", "-y", "-i", str(source),
            "-vf", f"fps={frame_rate},scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}",
            "-frames:v", str(frame_count), pattern,
        ]
        result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if result.returncode != 0:
            raise SystemExit("ffmpeg n'a pas pu lire la vidéo.")

        try:
            from PIL import Image
        except ImportError:
            raise SystemExit("Pillow est requis : python3 -m pip install pillow")

        files = sorted(Path(tmp).glob("frame-*.png"))
        if not files:
            raise SystemExit("Aucune image extraite de la vidéo.")
        frames = []
        for path in files[:frame_count]:
            with Image.open(path) as image:
                frames.append(image.convert("RGB").resize((width, height), Image.Resampling.LANCZOS).tobytes())
        if len(frames) < frame_count:
            frames += [frames[-1]] * (frame_count - len(frames))
        return frames


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("-o", "--output", type=Path,
                        default=Path(__file__).resolve().parent.parent / "assets" / "home_background.rgb565")
    parser.add_argument("--width", type=int, default=160)
    parser.add_argument("--height", type=int, default=120)
    parser.add_argument("--fps", type=int, default=12)
    parser.add_argument("--frames", type=int, default=24)
    args = parser.parse_args()

    suffix = args.source.suffix.lower()
    if suffix in (".mp4", ".mov", ".avi", ".mkv", ".webm", ".gif"):
        frames = video_frames(args.source, args.width, args.height, args.frames, args.fps)
    else:
        frames = image_frames(args.source, args.width, args.height, args.frames)
        frames = [frames[0]] * args.frames

    args.output.parent.mkdir(parents=True, exist_ok=True)
    header = struct.pack("<4sHHHH", b"SWBG", args.width, args.height,
                          args.fps, args.frames)
    with args.output.open("wb") as out:
        out.write(header)
        for rgb in frames:
            for offset in range(0, len(rgb), 3):
                red, green, blue = rgb[offset:offset + 3]
                pixel = ((red >> 3) << 11) | ((green >> 2) << 5) | (blue >> 3)
                out.write(struct.pack("<H", pixel))
    print(args.output)


if __name__ == "__main__":
    main()
