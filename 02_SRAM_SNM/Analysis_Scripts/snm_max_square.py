#!/usr/bin/env python3
"""Calculate SNM geometry from two VTC polylines in common coordinates.

Rotate coordinates by 45 degrees:
    u=(x-y)/sqrt(2), v=(x+y)/sqrt(2).
For each lobe (u<0 and u>0), the vertical gap between the two transformed
curves is the diagonal of a square oriented at 45 degrees in the original
coordinate plane. Thus its side is abs(delta_v)/sqrt(2). The result is a
geometry estimate only: it cannot validate the circuit topology, the mode
bias, or the conversion of half-cell data into common coordinates.
"""
import numpy as np


def rotated_lobe_margins(x1, y1, x2, y2, n=4001):
    pairs = []
    for x, y in ((x1, y1), (x2, y2)):
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        mask = np.isfinite(x) & np.isfinite(y)
        x, y = x[mask], y[mask]
        if len(x) < 3:
            raise ValueError("Each VTC requires at least three finite points")
        u = (x - y) / np.sqrt(2.0)
        v = (x + y) / np.sqrt(2.0)
        order = np.argsort(u)
        u, v = u[order], v[order]
        uu, inverse = np.unique(u, return_inverse=True)
        vv = np.array([np.mean(v[inverse == i]) for i in range(len(uu))])
        if len(uu) < 3:
            raise ValueError("Insufficient unique rotated coordinates")
        pairs.append((uu, vv))

    lo = max(pairs[0][0].min(), pairs[1][0].min())
    hi = min(pairs[0][0].max(), pairs[1][0].max())
    if hi <= lo:
        raise ValueError("VTCs have no common rotated-coordinate interval")
    if not lo < 0 < hi or int(n) < 2:
        raise ValueError(
            "SNM requires both lobes: sweep both VTCs across x = y "
            "and use at least two grid points"
        )
    uq = np.linspace(lo, hi, int(n))
    v1 = np.interp(uq, pairs[0][0], pairs[0][1])
    v2 = np.interp(uq, pairs[1][0], pairs[1][1])
    side = np.abs(v1 - v2) / np.sqrt(2.0)

    def lobe(mask):
        if not np.any(mask):
            return {
                "snm_v": 0.0, "u_at_peak_v": None,
                "v1_at_peak_v": None, "v2_at_peak_v": None,
                "center_v": None,
            }
        indices = np.flatnonzero(mask)
        index = indices[int(np.argmax(side[mask]))]
        return {
            "snm_v": float(side[index]),
            "u_at_peak_v": float(uq[index]),
            "v1_at_peak_v": float(v1[index]),
            "v2_at_peak_v": float(v2[index]),
            "center_v": float((v1[index] + v2[index]) / 2.0),
        }

    left = lobe(uq < 0)
    right = lobe(uq > 0)
    return {
        "left_lobe": left,
        "right_lobe": right,
        "snm_v": min(left["snm_v"], right["snm_v"]),
        "method": "45-degree rotated VTC gap; square side = abs(delta_v)/sqrt(2)",
        "grid_points": int(n),
        "status": "GEOMETRY_ONLY_REQUIRES_VALIDATED_FULL_CELL_VTCS_AND_MODE_BIAS",
    }


def calculate_snm(x1, y1, x2, y2, grid_n=4001):
    return rotated_lobe_margins(x1, y1, x2, y2, n=grid_n)
