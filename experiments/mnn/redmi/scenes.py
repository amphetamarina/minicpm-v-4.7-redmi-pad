"""Extend the original eight scenes with eight pinned photographic fixtures."""

from pathlib import Path
import sys
import subprocess
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scenes as original  # noqa: E402

CV = "https://raw.githubusercontent.com/opencv/opencv/4.10.0/samples/data/"
EXTRA = {
    "street": "https://raw.githubusercontent.com/opencv/opencv_extra/4.10.0/testdata/dnn/street.png",
    "cat": original.SKIMAGE + "chelsea.png",
    "coins": original.SKIMAGE + "coins.png",
    "moon": original.SKIMAGE + "moon.png",
    "sign": CV + "imageTextR.png",
    "basketball": CV + "basketball1.png",
    "box": CV + "box_in_scene.png",
    "football": CV + "messi5.jpg",
    "fruit": CV + "fruits.jpg",
}

if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    sources = {**original.SOURCES, **EXTRA}
    for name, url in sources.items():
        with urlopen(url, timeout=45) as stream:
            original.convert(target, name, stream.read())
    original.convert(
        target,
        "rocket",
        (Path(__file__).resolve().parents[3] / "fixtures/rocket.jpg").read_bytes(),
    )
    # A repeatable low-exposure version of a street with small traffic lights and a pedestrian.
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            str(target / "street.png"),
            "-vf",
            "lutrgb=r=val*0.22:g=val*0.22:b=val*0.22",
            "-threads",
            "1",
            "-frames:v",
            "1",
            "-y",
            str(target / "street-dark.png"),
        ],
        check=True,
    )
