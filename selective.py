"""Retry at most one card using observable signals on standard two-color decks."""

import json
import time

from growing import WIDTH, load_pixels, png, render_frame


def ink_color(rgb):
    red = dark = 0
    for r, g, b in zip(rgb[::3], rgb[1::3], rgb[2::3]):
        if r > g + 45 and r > b + 45:
            red += 1
        elif max(r, g, b) < 125:
            dark += 1
    if red > 2 * dark:
        return "red"
    if dark > 2 * red:
        return "black"
    return None


def suspect_slots(cards, colors):
    conflicts = []
    duplicates = []
    for index, (card, color) in enumerate(zip(cards, colors)):
        suit_color = "red" if card[-1] in "♥♦" else "black"
        if color and suit_color != color:
            conflicts.append(index)
        elif card in cards[:index]:
            duplicates.append(index)
    return conflicts + duplicates


def compare_rescan(url, fixtures, labels, request_image, corner_code):
    pixels = load_pixels(fixtures, labels)
    for names, changed_slot, replacement in [
        (["corner1", "corner2", "corner3", "corner4"], 0, "extra4"),
        (["extra1", "extra2", "extra3", "extra4"], 3, "corner1"),
    ]:
        changed = names.copy()
        changed[changed_slot] = replacement
        for frame in [names[:2], names[:3], names, changed]:
            slots = [pixels[name] for name in frame]
            start = time.monotonic()
            reply, primary_seconds, _ = request_image(
                url,
                png(len(frame) * WIDTH, render_frame(slots)),
                "Transcribe the image exactly.",
                len(frame),
            )
            initial = reply.split()
            if len(initial) != len(slots):
                raise ValueError(f"Unexpected grammar output {reply!r}")
            colors = [ink_color(slot) for slot in slots]
            flagged = suspect_slots(initial, colors)
            final = initial.copy()
            retry = None
            if flagged:
                index = flagged[0]
                retry, _, _ = request_image(
                    url,
                    png(WIDTH, slots[index]),
                    "Identify this playing card. Answer with just the rank and suit in words.",
                )
                card = corner_code(retry)
                if card:
                    final[index] = card
            elapsed = time.monotonic() - start
            expected = [labels[name] for name in frame]
            print(
                json.dumps(
                    dict(
                        frame=frame,
                        expected=expected,
                        initial=initial,
                        colors=colors,
                        flagged_slots=flagged,
                        retry=retry,
                        final=final,
                        initial_exact=initial == expected,
                        final_exact=final == expected,
                        primary_seconds=round(primary_seconds, 3),
                        seconds=round(elapsed, 3),
                    ),
                    ensure_ascii=False,
                ),
                flush=True,
            )
