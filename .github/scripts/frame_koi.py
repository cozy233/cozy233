"""Frame a git-koi animation for the profile without changing its pixels or timing."""

from pathlib import Path
from struct import iter_unpack
import sys

from PIL import Image, ImageSequence


def frame_image(image, box):
    tile = image.crop(box)
    # Preserve each frame's exact colors, reserving palette index 0 for transparency.
    colors = sorted(color for _, color in tile.getcolors(256) if color[3])
    indices = {color: index for index, color in enumerate(colors, start=1)}
    pixels = bytes(indices.get(color, 0) for color in iter_unpack("4B", tile.tobytes()))
    indexed = Image.frombytes("P", tile.size, pixels)
    palette = [0, 0, 0] + [channel for color in colors for channel in color[:3]]
    indexed.putpalette(palette)
    return indexed.resize((tile.width * 2, tile.height * 2), Image.Resampling.NEAREST)


def frame_animation(source, destination):
    with Image.open(source) as animation:
        # One window for the entire loop keeps all motion relative to the pond.
        bounds = [frame.convert("RGBA").getchannel("A").getbbox()
                  for frame in ImageSequence.Iterator(animation)]
        bounds = [box for box in bounds if box is not None]
        if not bounds:
            raise ValueError("The animation has no visible fish.")
        left, top = min(b[0] for b in bounds), min(b[1] for b in bounds)
        right, bottom = max(b[2] for b in bounds), max(b[3] for b in bounds)
        width = max(192, right - left + 48)
        height = max(112, bottom - top + 48)
        x = (left + right - width) // 2
        y = (top + bottom - height) // 2
        box = (x, y, x + width, y + height)
        animation.seek(0)
        loop = animation.info["loop"]
        frames, delays = [], []
        for frame in ImageSequence.Iterator(animation):
            frames.append(frame_image(frame.convert("RGBA"), box))
            delays.append(frame.info["duration"])

    destination.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(destination, save_all=True, append_images=frames[1:],
                   duration=delays, loop=loop, transparency=0, disposal=2, optimize=False)


if __name__ == "__main__":
    frame_animation(Path(sys.argv[1]), Path(sys.argv[2]))
