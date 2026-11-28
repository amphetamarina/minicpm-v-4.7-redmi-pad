"""Prepare fixed 448-pixel uploads from public photo fixtures for caption review."""

import argparse
from pathlib import Path
import subprocess
from urllib.request import urlopen

SKIMAGE = (
    "https://raw.githubusercontent.com/scikit-image/scikit-image/v0.25.2/skimage/data/"
)
SOURCES = {
    "astronaut": SKIMAGE + "astronaut.png",
    "coffee": SKIMAGE + "coffee.png",
    "camera": SKIMAGE + "camera.png",
    "motorcycle": SKIMAGE + "motorcycle_left.png",
    "page": SKIMAGE + "page.png",
    "galaxies": SKIMAGE + "hubble_deep_field.jpg",
    "hopper": "https://raw.githubusercontent.com/matplotlib/matplotlib/v3.9.2/lib/matplotlib/mpl-data/sample_data/grace_hopper.jpg",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    directory.mkdir(exist_ok=True, parents=True)
    for name, url in SOURCES.items():
        with urlopen(url, timeout=30) as image:
            convert(directory, name, image.read())
    rocket = Path(__file__).resolve().parents[2] / "fixtures" / "rocket.jpg"
    convert(directory, "rocket", rocket.read_bytes())


def convert(directory, name, data):
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            "pipe:0",
            "-filter_threads",
            "1",
            "-vf",
            "scale=448:-2",
            "-frames:v",
            "1",
            "-threads",
            "1",
            "-y",
            directory / (name + ".png"),
        ],
        input=data,
        check=True,
    )


if __name__ == "__main__":
    main()
