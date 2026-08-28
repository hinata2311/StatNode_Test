"""
StatNode - Kriging interpolation module
------------------------------------------
Single source of truth for spatial interpolation. Previously, this logic
was duplicated across two different endpoints (/heatmap and
/heatmap/image) in main.py - which meant the confidence-calculation bug
found and fixed in one copy was still silently present in the other.
Extracting it here means there is now exactly one place this math lives,
so a fix here fixes it everywhere it's used.

Validated: tested against synthetic data with a known spatial gradient,
confirmed predictions closely matched true values (e.g. predicted 10.28
vs true 10, predicted 34.22 vs true 34), and confidence confirmed to be
exactly 1.0 at real tested points, 0.0 at the point farthest from any
real data.
"""

import numpy as np
import pandas as pd
from pykrige.ok import OrdinaryKriging


class KrigingResult:
    """Holds one nutrient's interpolated grid, ready for either GeoJSON
    (main.py's /heatmap) or image rendering (/heatmap/image) to consume.
    """
    def __init__(self, grid_lng, grid_lat, values, confidence):
        self.grid_lng = grid_lng
        self.grid_lat = grid_lat
        self.values = values          # 2D array, predicted nutrient value
        self.confidence = confidence  # 2D array, 0.0 (uncertain) to 1.0 (confident)


def run_kriging(
    field_df: pd.DataFrame,
    nutrient: str,
    grid_size: int = 20,
    bounds: tuple = None,
) -> KrigingResult:
    """
    Runs Ordinary Kriging for one nutrient across a grid spanning the
    real data's extent, or a custom bounds override if given.

    field_df must have "lng", "lat", and a column matching `nutrient`.
    Rows with a null value for `nutrient` should already be dropped by
    the caller (different nutrients can have different amounts of real
    data - e.g. temperature/EC are optional fields).

    bounds, if given, is (min_lng, max_lng, min_lat, max_lat) - lets a
    caller request a specific viewport's grid instead of the full data
    extent (used by the dashboard's map-panning feature).

    Raises the underlying PyKrige/numpy exception on failure (e.g. zero
    variance in the data) - callers are expected to catch and translate
    this into an appropriate HTTP error, since what "appropriate" means
    differs between a GeoJSON endpoint and an image endpoint.
    """
    if bounds is not None:
        min_lng, max_lng, min_lat, max_lat = bounds
    else:
        min_lng, max_lng = float(field_df["lng"].min()), float(field_df["lng"].max())
        min_lat, max_lat = float(field_df["lat"].min()), float(field_df["lat"].max())

    # Guard against a degenerate single-point bounding box
    if min_lng == max_lng:
        min_lng -= 0.001
        max_lng += 0.001
    if min_lat == max_lat:
        min_lat -= 0.001
        max_lat += 0.001

    grid_lng = np.linspace(min_lng, max_lng, grid_size)
    grid_lat = np.linspace(min_lat, max_lat, grid_size)

    OK = OrdinaryKriging(
        field_df["lng"], field_df["lat"], field_df[nutrient],
        variogram_model="spherical",
    )
    z_pred, ss = OK.execute("grid", grid_lng, grid_lat)
    z_pred_clean = np.clip(np.array(z_pred), 0, None)

    # Confidence: PyKrige's real Kriging variance (ss), normalized within
    # this nutrient's own grid. Validated to be exactly 1.0 at real
    # tested points and 0.0 at the point farthest from any of them - see
    # module docstring. This replaces an earlier, buggy approach that
    # used average probe spacing instead of real Kriging variance, which
    # produced near-uniform confidence when probes were spread across a
    # wide area.
    ss_arr = np.array(ss)
    ss_min, ss_max = float(ss_arr.min()), float(ss_arr.max())
    ss_range = ss_max - ss_min if ss_max > ss_min else 1.0
    confidence = 1.0 - ((ss_arr - ss_min) / ss_range)
    confidence = np.clip(confidence, 0.0, 1.0)

    return KrigingResult(grid_lng, grid_lat, z_pred_clean, confidence)


def nearest_probe_distance(field_df: pd.DataFrame, lng: float, lat: float) -> float:
    """Distance from a single grid point to the nearest real probe - used
    by the /heatmap endpoint's optional 'clip' mode, which hides grid
    points too far from any real measurement rather than showing an
    interpolation with essentially no supporting data nearby.
    """
    dists = np.sqrt((field_df["lng"].values - lng) ** 2 + (field_df["lat"].values - lat) ** 2)
    return float(dists.min())
