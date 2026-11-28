"""Find upright card faces on a darker table and rectify their printed indices."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def detect(image):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    paper = cv2.inRange(hsv, (0, 0, 138), (179, 78, 255))
    contours, _ = cv2.findContours(paper, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    found = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < 0.016 * paper.size or area > 0.34 * paper.size:
            continue
        quad = cv2.approxPolyDP(contour, 0.025 * cv2.arcLength(contour, True), True)
        if len(quad) != 4 or not cv2.isContourConvex(quad):
            continue
        points = quad.reshape(4, 2)
        # Pick the highest edge by midpoint, then order its endpoints left to right.
        top = np.argmin(points[:, 1] + np.roll(points[:, 1], -1))
        points = np.roll(points, -int(top), axis=0)
        if points[0, 0] > points[1, 0]:
            points = points[[1, 0, 3, 2]]
        target = np.float32([[0, 0], [239, 0], [239, 335], [0, 335]])
        warp = cv2.getPerspectiveTransform(points.astype(np.float32), target)
        card = cv2.warpPerspective(image, warp, (240, 336))
        # Generous inset accommodates rounded contour vertices and wide tens.
        crop = card[:92, :49]
        found.append((points, crop))
    return sorted(found, key=lambda pair: float(pair[0][:, 0].mean()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    for path in args.photos:
        image = cv2.imread(str(path))
        if image is None:
            parser.error(f"Cannot read {path}")
        found = detect(image)
        dest = args.out / path.stem
        dest.mkdir(parents=True, exist_ok=True)
        for i, (points, crop) in enumerate(found, 1):
            cv2.imwrite(str(dest / f"corner-{i}.png"), crop)
            cv2.polylines(image, [points], True, (0, 180, 255), 4)
        cv2.imwrite(str(dest / "overlay.jpg"), image)
        print(
            json.dumps(
                dict(
                    photo=path.name,
                    count=len(found),
                    vertices=[p.tolist() for p, _ in found],
                )
            )
        )


if __name__ == "__main__":
    main()
