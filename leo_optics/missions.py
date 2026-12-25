"""How close do my equations get to real satellites?

To find out, I collected published figures for five imagers that have flown in
space: Pleiades, EnMAP, EMIT, WorldView-3 and Sentinel-2. They are in
data/missions.json, with a link to the source of each one.

In compare(), I take a mission's published inputs, such as altitude, focal
length and pixel pitch, run them through my equations, and put my result next
to the published one.

I check GSD, IFOV, swath and sun-synchronous inclination. Not every mission has
all the figures I need, so I skip a check when something is missing.

To see the results, run: python -m leo_optics validate
"""
import json
import math
from pathlib import Path
from . import geometry, orbit

DATA = Path(__file__).parent / "data" / "missions.json"
def load_missions():
    with open(DATA, encoding="utf-8") as handle:
        return json.load(handle)

def compare():
    """Return (mission, quantity, computed, published, unit) rows for every
    quantity whose inputs and result are both published."""
    rows = []
    for m in load_missions():
        name, alt = m["name"], m.get("altitude_km")
        for band in m.get("bands", []):
            label = f"{name} {band['band']}"
            focal, pitch = m.get("focal_length_mm"), band.get("pixel_pitch_um")
            if focal and pitch and alt and band.get("gsd_m"):
                rows.append((label, "GSD at nadir", geometry.gsd_nadir(
                    alt * 1e3, pitch * 1e-6, focal * 1e-3), band["gsd_m"], "m"))
            if focal and pitch and band.get("ifov_urad"):
                rows.append((label, "IFOV", geometry.ifov(
                    pitch * 1e-6, focal * 1e-3) * 1e6, band["ifov_urad"], "urad"))
            tilt = band.get("off_nadir")
            if tilt:
                cross, along = geometry.gsd_off_nadir(
                    alt * 1e3, band["gsd_m"] / (alt * 1e3),
                    math.radians(tilt["angle_deg"]))
                rows.append((label, f"Mean GSD at {tilt['angle_deg']} deg",
                             math.sqrt(cross * along), tilt["gsd_m"], "m"))
        if alt and m.get("fov_deg") and m.get("swath_km"):
            rows.append((name, "Swath", geometry.swath(
                alt * 1e3, math.radians(m["fov_deg"])) / 1e3,
                m["swath_km"], "km"))
        if alt and m.get("inclination_deg"):
            rows.append((name, "Sun-sync inclination", math.degrees(
                orbit.sun_synchronous_inclination(alt * 1e3)),
                m["inclination_deg"], "deg"))
    return rows
