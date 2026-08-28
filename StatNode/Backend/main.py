"""
StatNode - FastAPI backend
------------------------------
Stores soil readings, serves them to the dashboard and Telegram bot, and
runs Kriging spatial interpolation (see kriging.py for the actual math -
kept in a separate module so both /heatmap and /heatmap/image share one
validated implementation instead of each having their own copy).
"""

import io
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from kriging import run_kriging, nearest_probe_distance

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

app = FastAPI(title="StatNode API", version="0.2.0")


def get_connection():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise HTTPException(status_code=500, detail="DATABASE_URL not set in .env")
    return psycopg2.connect(database_url)


# ==================== Request / response shapes ====================

class NPK(BaseModel):
    n: float = Field(..., description="Nitrogen, ppm")
    p: float = Field(..., description="Phosphorus, ppm")
    k: float = Field(..., description="Potassium, ppm")


class ReadingIn(BaseModel):
    npk: NPK
    ph: float
    moisture: float
    temperature: Optional[float] = Field(None, description="Temperature, °C (only from 7-in-1 sensors)")
    ec: Optional[float] = Field(None, description="Electrical conductivity, µS/cm (only from 7-in-1 sensors)")
    soil_texture: Optional[str] = Field(None, description="Manual ribbon test result, e.g. 'sand', 'loam', 'clay'")
    penetrometer_psi: Optional[float] = Field(None, description="Manual penetrometer reading in PSI")
    lat: Optional[float] = None
    lng: Optional[float] = None
    telegram_user_id: Optional[int] = Field(None, description="If set, the reading is auto-located to this farmer's confirmed plot")
    timestamp: Optional[datetime] = None


class LinkIn(BaseModel):
    telegram_user_id: int
    plot_lat: float = Field(..., ge=-90, le=90)
    plot_lng: float = Field(..., ge=-180, le=180)
    field_area_ha: float = Field(1.0, gt=0, description="Farmer's field size in hectares")


# ==================== Health checks ====================

@app.get("/health")
def health():
    return {"status": "ok", "service": "StatNode API"}


@app.get("/health/db")
def health_db():
    try:
        conn = get_connection()
        conn.close()
        return {"status": "ok", "database": "reachable"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database unreachable: {str(e)}")


# ==================== Core readings ====================

@app.post("/reading")
def create_reading(reading: ReadingIn):
    """
    Stores a new sensor reading. If telegram_user_id is given, the
    reading is automatically located to that farmer's confirmed plot
    (from farmer_links) rather than requiring the probe to send its own
    GPS - useful since the probe firmware itself has no GPS module.
    """
    timestamp = reading.timestamp or datetime.now(timezone.utc)

    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        target_lat, target_lng = reading.lat, reading.lng

        if reading.telegram_user_id:
            cur.execute(
                "SELECT plot_lat, plot_lng FROM farmer_links WHERE telegram_user_id = %s;",
                (reading.telegram_user_id,),
            )
            link_row = cur.fetchone()
            if link_row:
                target_lat = float(link_row["plot_lat"])
                target_lng = float(link_row["plot_lng"])

        if target_lat is None or target_lng is None:
            raise HTTPException(
                status_code=400,
                detail="No location available - provide lat/lng directly, or a telegram_user_id with a confirmed plot.",
            )

        cur.execute(
            """
            INSERT INTO readings (n, p, k, ph, moisture, temperature, ec, soil_texture, penetrometer_psi, geom, recorded_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s)
            RETURNING id;
            """,
            (
                reading.npk.n, reading.npk.p, reading.npk.k,
                reading.ph, reading.moisture,
                reading.temperature, reading.ec,
                reading.soil_texture, reading.penetrometer_psi,
                target_lng, target_lat,
                timestamp,
            ),
        )
        new_id = cur.fetchone()["id"]
        conn.commit()
        cur.close()
        conn.close()
        return {"status": "ok", "id": new_id, "lat": target_lat, "lng": target_lng}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/readings")
def get_readings():
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT id, n, p, k, ph, moisture, temperature, ec,
                   soil_texture, penetrometer_psi, recorded_at,
                   ST_X(geom) AS lng, ST_Y(geom) AS lat
            FROM readings
            ORDER BY recorded_at DESC;
            """
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()

        features = [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [row["lng"], row["lat"]]},
                "properties": {
                    "id": row["id"],
                    "n": row["n"], "p": row["p"], "k": row["k"],
                    "ph": row["ph"], "moisture": row["moisture"],
                    "temperature": row["temperature"], "ec": row["ec"],
                    "soil_texture": row["soil_texture"],
                    "penetrometer_psi": row["penetrometer_psi"],
                    "recorded_at": row["recorded_at"].isoformat() if row["recorded_at"] else None,
                },
            }
            for row in rows
        ]
        return {"type": "FeatureCollection", "features": features}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/readings/nearest")
def nearest_reading(lat: float, lng: float):
    """Finds the reading closest to a given location - used to fetch a
    specific farmer's own plot data, instead of just the newest reading
    system-wide.
    """
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            SELECT id, n, p, k, ph, moisture, temperature, ec,
                   soil_texture, penetrometer_psi, recorded_at,
                   ST_X(geom) AS lng, ST_Y(geom) AS lat,
                   ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distance_m
            FROM readings
            ORDER BY geom <-> ST_SetSRID(ST_MakePoint(%s, %s), 4326), recorded_at DESC, id DESC
            LIMIT 1;
            """,
            (lng, lat, lng, lat),
        )
        row = cur.fetchone()
        cur.close()
        conn.close()

        if row is None:
            raise HTTPException(status_code=404, detail="No readings exist yet")

        return {
            "id": row["id"], "n": row["n"], "p": row["p"], "k": row["k"],
            "ph": row["ph"], "moisture": row["moisture"],
            "temperature": row["temperature"], "ec": row["ec"],
            "soil_texture": row["soil_texture"], "penetrometer_psi": row["penetrometer_psi"],
            "recorded_at": row["recorded_at"].isoformat() if row["recorded_at"] else None,
            "lat": row["lat"], "lng": row["lng"],
            "distance_m": round(row["distance_m"], 1),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Nearest-reading lookup failed: {str(e)}")


# ==================== Spatial interpolation ====================

def _load_readings_df(min_data_points: int = 4) -> pd.DataFrame:
    """Shared data-loading step for both heatmap endpoints below."""
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            "SELECT n, p, k, ph, moisture, temperature, ec, ST_X(geom) AS lng, ST_Y(geom) AS lat FROM readings;"
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if len(rows) < min_data_points:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least {min_data_points} readings to interpolate, only found {len(rows)}.",
        )

    df = pd.DataFrame(rows).rename(columns={"n": "N", "p": "P", "k": "K"})
    return df


@app.get("/heatmap")
def get_heatmap(
    grid_size: int = 20,
    clip: bool = False,
    max_dist: float = 0.0005,
    min_lat: Optional[float] = None,
    max_lat: Optional[float] = None,
    min_lng: Optional[float] = None,
    max_lng: Optional[float] = None,
):
    """
    Returns a Kriging-interpolated grid as GeoJSON, one nutrient layer
    at a time, each point carrying both a predicted value and a
    confidence score (0.0-1.0).

    clip=true hides grid points too far from any real probe, rather than
    showing an extrapolated guess with no nearby supporting data.
    min/max_lat/lng let a caller request a specific viewport instead of
    the full data extent (used by the dashboard's map-panning feature).
    """
    df = _load_readings_df(min_data_points=4)

    bounds = None
    if None not in (min_lat, max_lat, min_lng, max_lng):
        pad = max_dist if clip else 0
        bounds = (min_lng - pad, max_lng + pad, min_lat - pad, max_lat + pad)

    fields_to_map = ["N", "P", "K", "ph", "moisture"]
    for optional_field in ["temperature", "ec"]:
        if optional_field in df.columns and df[optional_field].notna().sum() >= 4:
            fields_to_map.append(optional_field)

    geojson_output = {"type": "FeatureCollection", "features": []}

    for nutrient in fields_to_map:
        field_df = df.dropna(subset=[nutrient])
        if field_df.empty:
            continue

        try:
            result = run_kriging(field_df, nutrient, grid_size=grid_size, bounds=bounds)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Kriging failed for {nutrient}: {str(e)}")

        for i, lat in enumerate(result.grid_lat):
            for j, lng in enumerate(result.grid_lng):
                if clip and nearest_probe_distance(field_df, lng, lat) > max_dist:
                    continue

                geojson_output["features"].append({
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [float(lng), float(lat)]},
                    "properties": {
                        "nutrient": nutrient,
                        "value": round(float(result.values[i][j]), 2),
                        "confidence": round(float(result.confidence[i][j]), 3),
                    },
                })

    return geojson_output


@app.get("/heatmap/image")
def get_heatmap_image(nutrient: str = "N", grid_size: int = 35):
    """Renders the same Kriging interpolation as a PNG, for direct
    download or sending via Telegram. Note: unlike /heatmap, this static
    image cannot show confidence as a per-pixel fade - only the nutrient
    value is visualized here.
    """
    df = _load_readings_df(min_data_points=4)

    if nutrient not in df.columns:
        raise HTTPException(status_code=400, detail=f"Invalid nutrient: {nutrient}")

    field_df = df.dropna(subset=[nutrient])

    try:
        result = run_kriging(field_df, nutrient, grid_size=grid_size)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Kriging failed: {str(e)}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6, 5), dpi=150)
    cmap = "RdYlGn" if nutrient in ["N", "P", "K"] else "Blues"
    contour = ax.contourf(result.grid_lng, result.grid_lat, result.values, levels=15, cmap=cmap, alpha=0.85)
    ax.scatter(field_df["lng"], field_df["lat"], c="black", marker="o", s=30, label="Probe Points")
    plt.colorbar(contour, ax=ax, label=f"{nutrient} Level")
    ax.set_title(f"StatNode: {nutrient} Spatial Map", fontsize=11, fontweight="bold")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.legend(loc="upper right", fontsize=8)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")


# ==================== Farmer-plot linking ====================

@app.post("/link")
def link_farmer(link: LinkIn):
    """Permanently links a Telegram user to a confirmed plot location."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO farmer_links (telegram_user_id, plot_lat, plot_lng, field_area_ha)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (telegram_user_id)
            DO UPDATE SET plot_lat = EXCLUDED.plot_lat, plot_lng = EXCLUDED.plot_lng,
                          field_area_ha = EXCLUDED.field_area_ha, linked_at = now();
            """,
            (link.telegram_user_id, link.plot_lat, link.plot_lng, link.field_area_ha),
        )
        conn.commit()
        cur.close()
        conn.close()
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Linking failed: {str(e)}")


@app.get("/link/{telegram_user_id}")
def get_link(telegram_user_id: int):
    """Checks whether a Telegram user already has a confirmed plot.
    Returns 404 if they've never linked.
    """
    try:
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            "SELECT plot_lat, plot_lng, field_area_ha FROM farmer_links WHERE telegram_user_id = %s;",
            (telegram_user_id,),
        )
        row = cur.fetchone()
        cur.close()
        conn.close()

        if row is None:
            raise HTTPException(status_code=404, detail="No plot linked for this user yet")
        return {
            "plot_lat": row["plot_lat"],
            "plot_lng": row["plot_lng"],
            "field_area_ha": row["field_area_ha"],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lookup failed: {str(e)}")


@app.get("/recommendations/{telegram_user_id}")
def get_recommendation_data(telegram_user_id: int):
    """Convenience endpoint for the bot: combines the farmer's linked
    plot lookup and nearest-reading lookup into one call, returning raw
    soil values. Does NOT compute the actual recommendation text itself -
    that logic lives in Shared/recommendation_engine.py, used by both
    the bot and the dashboard, kept in exactly one place rather than
    duplicated across them.
    """
    link = get_link(telegram_user_id)
    reading = nearest_reading(lat=link["plot_lat"], lng=link["plot_lng"])

    return {
        "n_ppm": reading["n"],
        "p_ppm": reading["p"],
        "k_ppm": reading["k"],
        "ph_val": reading["ph"],
        "moisture_val": reading["moisture"],
        "field_area_ha": link["field_area_ha"],
        "distance_m": reading["distance_m"],
        "temperature": reading["temperature"],
        "ec": reading["ec"],
    }


@app.get("/")
def root():
    return {"message": "StatNode API is running. Try /health"}
