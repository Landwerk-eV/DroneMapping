"""Validate an ODM ground-control-point file (``gcp_list.txt``) before spending hours on processing."""
from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

from .images import Finding


def check_gcp_file(path: str | Path, images_dir: str | Path | None = None) -> tuple[list[Finding], dict]:
    path = Path(path)
    findings: list[Finding] = []
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return [Finding("ERROR", "EMPTY", "The file is empty.")], {}
    header, rows = lines[0], lines[1:]
    if not (header.upper().startswith("EPSG:") or header.startswith("+proj") or header.upper().startswith("WGS84 UTM")):
        findings.append(Finding("ERROR", "HEADER", f"First line must be the coordinate system (EPSG:xxxx, +proj=... or 'WGS84 UTM 32N'); got {header!r}."))

    obs: dict[str, list[str]] = defaultdict(list)
    n_bad = 0
    missing_images: set[str] = set()
    image_names = {p.name for p in Path(images_dir).iterdir()} if images_dir and Path(images_dir).is_dir() else None
    for i, ln in enumerate(rows, start=2):
        cols = ln.split()
        if len(cols) < 6:
            findings.append(Finding("ERROR", "COLUMNS", f"Line {i}: expected 'x y z im_x im_y image [label]', got {len(cols)} column(s)."))
            n_bad += 1
            continue
        try:
            x, y, z, px, py = (float(c) for c in cols[:5])
        except ValueError:
            findings.append(Finding("ERROR", "NUMBER", f"Line {i}: non-numeric coordinate or pixel value."))
            n_bad += 1
            continue
        if any(math.isnan(v) for v in (x, y, z)):
            findings.append(Finding("ERROR", "NAN", f"Line {i}: NaN coordinate. Use 0.0 for an unknown elevation."))
        image = cols[5]
        label = cols[6] if len(cols) > 6 else f"{x:.2f},{y:.2f}"
        obs[label].append(image)
        if image_names is not None and image not in image_names:
            missing_images.add(image)

    stats = {"n_gcps": len(obs), "n_observations": sum(len(v) for v in obs.values()), "n_malformed_lines": n_bad}
    if len(obs) < 5:
        findings.append(Finding("WARN", "FEW_GCPS", f"{len(obs)} GCP(s); ODM recommends at least 5."))
    few = sorted(k for k, v in obs.items() if len(set(v)) < 3)
    if few:
        findings.append(Finding("WARN", "FEW_OBS", f"GCP(s) marked in fewer than 3 images: {', '.join(few)}. Aim for 5+ images each."))
    if sum(len(v) for v in obs.values()) < 15 and not few and len(obs) >= 5:
        findings.append(Finding("WARN", "FEW_LINES", "Fewer than 15 observation lines; ODM expects 5 points x 3 images."))
    if missing_images:
        findings.append(Finding("ERROR", "MISSING_IMAGE", f"{len(missing_images)} image name(s) not found in {images_dir}: {', '.join(sorted(missing_images)[:5])}..."))
    if not any(f.level in ("WARN", "ERROR") for f in findings):
        findings.append(Finding("OK", "ALL_CLEAR", f"{len(obs)} GCPs with {stats['n_observations']} observations look fine."))
    return findings, stats
