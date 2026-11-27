"""Compare whole-frame reading and reuse of exactly unchanged card regions."""

import hashlib
import json
import struct
import subprocess
import time
import zlib

WIDTH, HEIGHT = 100, 135


def png(width, rgb):
    """Encode RGB rows with the PNG 'none' filter."""

    def chunk(kind, data):
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    stride = width * 3
    scanlines = b"".join(
        b"\x00" + rgb[i : i + stride] for i in range(0, len(rgb), stride)
    )
    header = struct.pack(">2I5B", width, HEIGHT, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(scanlines))
        + chunk(b"IEND", b"")
    )


def render_frame(cards):
    stride = WIDTH * 3
    return b"".join(
        card[y * stride : (y + 1) * stride] for y in range(HEIGHT) for card in cards
    )


def scan_changes(url, pixels, count, previous, request_image, corner_code):
    state = []
    width = count * WIDTH
    prompt = "Identify this playing card. Answer with just the rank and suit in words."
    for slot in range(count):
        crop = b"".join(
            pixels[
                (y * width + slot * WIDTH) * 3 : (y * width + (slot + 1) * WIDTH) * 3
            ]
            for y in range(HEIGHT)
        )
        digest = hashlib.sha256(crop).hexdigest()
        if (
            slot < len(previous)
            and previous[slot]["card"]
            and previous[slot]["digest"] == digest
        ):
            state.append(dict(previous[slot], reused=True))
            continue
        answer, elapsed, _ = request_image(url, png(WIDTH, crop), prompt)
        state.append(
            dict(
                digest=digest,
                answer=answer,
                card=corner_code(answer),
                seconds=round(elapsed, 3),
                reused=False,
            )
        )
    return state


def load_pixels(fixtures, labels):
    pixels = {}
    for name in labels:
        pixels[name] = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-threads",
                "1",
                "-i",
                str(fixtures / (name + ".png")),
                "-frames:v",
                "1",
                "-threads",
                "1",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ]
        )
        if len(pixels[name]) != WIDTH * HEIGHT * 3:
            raise ValueError(f"Unexpected pixel dimensions for {name}")
    return pixels


def compare_frames(url, fixtures, labels, request_image, corner_code):
    pixels = load_pixels(fixtures, labels)
    for sequence, names, replacement in [
        ("A", ["corner1", "corner2", "corner3", "corner4"], "extra4"),
        ("B", ["extra1", "extra2", "extra3", "extra4"], "corner1"),
    ]:
        previous = []
        frames = [names[:n] for n in range(1, 5)]
        changed = names.copy()
        changed[0 if sequence == "A" else 3] = replacement
        frames.append(changed)
        for index, frame in enumerate(frames):
            count = len(frame)
            image = render_frame([pixels[name] for name in frame])
            expected = [labels[name] for name in frame]
            prompt = (
                "Transcribe the image exactly."
                if count > 1
                else "Identify this playing card. Answer with just the rank and suit in words."
            )
            answer, elapsed, _ = request_image(
                url, png(count * WIDTH, image), prompt, count if count > 1 else 0
            )
            whole = answer.split() if count > 1 else [corner_code(answer)]
            start = time.monotonic()
            previous = scan_changes(
                url, image, count, previous, request_image, corner_code
            )
            seconds = time.monotonic() - start
            result = dict(
                sequence=sequence,
                frame=index + 1,
                count=count,
                expected=expected,
                whole_answer=answer,
                whole_seconds=round(elapsed, 3),
                whole_correct=whole == expected,
                split_seconds=round(seconds, 3),
                split_correct=[s["card"] for s in previous] == expected,
                calls=sum(not s["reused"] for s in previous),
                slots=previous,
            )
            if index == 3:
                start = time.monotonic()
                fresh = scan_changes(url, image, count, [], request_image, corner_code)
                result["fresh_split_seconds"] = round(time.monotonic() - start, 3)
                result["fresh_split_correct"] = [s["card"] for s in fresh] == expected
                result["fresh_split_answers"] = [s["answer"] for s in fresh]
            print(json.dumps(result, ensure_ascii=False), flush=True)


def compare_grid(url, fixtures, labels, request_image):
    for frame in [
        ("corner1", "corner2", "corner3", "corner4"),
        ("extra4", "corner2", "corner3", "corner4"),
        ("extra1", "extra2", "extra3", "extra4"),
        ("extra1", "extra2", "extra3", "corner1"),
    ]:
        args = ["ffmpeg", "-v", "error", "-filter_complex_threads", "1"]
        for name in frame:
            args += ["-threads", "1", "-i", str(fixtures / (name + ".png"))]
        filters = ";".join(
            f"[{i}:v]scale=80:108,pad=112:112:16:2:white,drawbox=x=0:y=0:w=iw:h=ih:color=gray:t=1[c{i}]"
            for i in range(4)
        )
        filters += ";[c0][c1][c2][c3]xstack=inputs=4:layout=0_0|112_0|0_112|112_112"
        image = subprocess.check_output(
            args
            + [
                "-filter_complex",
                filters,
                "-frames:v",
                "1",
                "-threads",
                "1",
                "-c:v",
                "png",
                "-f",
                "image2pipe",
                "-",
            ]
        )
        answer, elapsed, _ = request_image(
            url,
            image,
            "Read the four cards across the top row, then across the bottom row. Transcribe the ranks and suits.",
            4,
        )
        expected = [labels[n] for n in frame]
        print(
            json.dumps(
                dict(
                    frame=frame,
                    expected=expected,
                    answer=answer,
                    seconds=round(elapsed, 3),
                    correct=answer.split() == expected,
                ),
                ensure_ascii=False,
            ),
            flush=True,
        )
