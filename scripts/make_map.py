#!/usr/bin/env python3
"""Render an SVG map of Sri Lanka with every gauge location."""

from __future__ import annotations

import csv
import json
import math
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOUNDARY = ROOT / "assets" / "lka.geojson"
STATIONS = ROOT / "stations.csv"
OUTPUT = ROOT / "assets" / "gauge-map.svg"

WIDTH = 620
SIDE = 28
TOP = 46
BOTTOM = 30
DOT_RADIUS = 2.6


def load_rings(path: Path) -> list[list[tuple[float, float]]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    geometry = data["features"][0]["geometry"]
    polygons = (
        geometry["coordinates"]
        if geometry["type"] == "MultiPolygon"
        else [geometry["coordinates"]]
    )
    rings = []
    for polygon in polygons:
        for ring in polygon:
            rings.append([(float(point[0]), float(point[1])) for point in ring])
    return rings


def load_stations(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return [row for row in csv.DictReader(handle) if row.get("lat") and row.get("lng")]


def main() -> int:
    rings = load_rings(BOUNDARY)
    stations = load_stations(STATIONS)

    lons = [lon for ring in rings for lon, _ in ring] + [float(s["lng"]) for s in stations]
    lats = [lat for ring in rings for _, lat in ring] + [float(s["lat"]) for s in stations]
    min_lon, max_lon = min(lons), max(lons)
    min_lat, max_lat = min(lats), max(lats)

    cos_lat = math.cos(math.radians((min_lat + max_lat) / 2))
    span_x = (max_lon - min_lon) * cos_lat
    span_y = max_lat - min_lat

    scale = (WIDTH - 2 * SIDE) / span_x
    height = round(TOP + span_y * scale + BOTTOM)

    def project(lon: float, lat: float) -> tuple[float, float]:
        return (
            SIDE + (lon - min_lon) * cos_lat * scale,
            TOP + (max_lat - lat) * scale,
        )

    def ring_path(ring: list[tuple[float, float]]) -> str:
        points = [project(lon, lat) for lon, lat in ring]
        return "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in points) + " Z"

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img" '
        'aria-label="Map of Sri Lanka with rainfall gauge locations">',
        '<rect width="100%" height="100%" fill="#eaf2f9"/>',
        f'<text x="{SIDE}" y="24" font-family="Segoe UI, Arial, sans-serif" '
        'font-size="15" font-weight="600" fill="#2c3e50">'
        f"Sri Lanka rainfall gauges ({len(stations)})</text>",
        '<g fill="#dde6ee" stroke="#7f95a8" stroke-width="1.1" stroke-linejoin="round">',
    ]
    lines.extend(f'<path d="{ring_path(ring)}"/>' for ring in rings)
    lines.append("</g>")
    lines.append(
        '<g fill="#c0392b" fill-opacity="0.8" stroke="#ffffff" stroke-width="0.5">'
    )
    for station in sorted(stations, key=lambda row: row["id"]):
        x, y = project(float(station["lng"]), float(station["lat"]))
        label = f'{station["id"]} — {station["location"]} ({station["district_en"]})'
        lines.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{DOT_RADIUS}">'
            f"<title>{escape(label)}</title></circle>"
        )
    lines.append("</g>")
    lines.append(
        f'<text x="{SIDE}" y="{height - 10}" font-family="Segoe UI, Arial, sans-serif" '
        'font-size="11" fill="#6b7c8d">Outline: Natural Earth (public domain)</text>'
    )
    lines.append("</svg>")

    text = "\n".join(lines) + "\n"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists() and OUTPUT.read_text(encoding="utf-8") == text:
        print("map unchanged")
        return 0
    OUTPUT.write_text(text, encoding="utf-8", newline="")
    print(f"wrote {OUTPUT.relative_to(ROOT)} ({len(stations)} gauges, {height}px tall)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
