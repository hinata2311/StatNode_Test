import io
import os
import sys
import warnings
warnings.filterwarnings('ignore')
import requests
import numpy as np
import pandas as pd
import streamlit as st
import folium
from folium.plugins import HeatMap
from streamlit_folium import st_folium
import plotly.graph_objects as go
from scipy.interpolate import griddata
from pykrige.ok import OrdinaryKriging
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

# Shared fertilizer recommendation engine - the SAME module TelegramBot
# uses, so the dashboard and the bot can never give a farmer two
# different bag counts for the same soil reading. Previously the
# dashboard had its own separate, less rigorous calculation (no
# elemental/oxide conversion, no DAP-nitrogen netting) which produced
# up to 4x different results from the bot for identical input.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from Shared.recommendation_engine import calculate_fertilizer_bags, get_farmer_recommendation

# Import Login Authentication Module
from login import render_login_page, render_logout_button

# # app.py on Computer C
# API_URL = "http://172.20.10.3 "

# ---------------------------------------------------------
# Page Configuration & Metadata
# ---------------------------------------------------------
st.set_page_config(
    page_title="StatNode Soil GIS & Health Dashboard",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------------------------------------
# Enforce Login Authentication Guard
# ---------------------------------------------------------
if not render_login_page():
    st.stop()

# Render Logout Control in Sidebar
render_logout_button()

# ---------------------------------------------------------
# Custom CSS Design System (Aesthetics & Premium Polish)
# ---------------------------------------------------------
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    
    /* Header Gradient & Banner */
    .header-container {
        background: linear-gradient(135deg, #064e3b 0%, #047857 50%, #059669 100%);
        padding: 1.8rem 2.2rem;
        border-radius: 18px;
        color: white;
        box-shadow: 0 10px 25px -5px rgba(5, 150, 105, 0.3);
        margin-bottom: 1.6rem;
    }
    .header-title {
        font-size: 2.2rem;
        font-weight: 700;
        margin: 0 0 0.4rem 0;
        display: flex;
        align-items: center;
        gap: 0.6rem;
    }
    .header-subtitle {
        font-size: 1.05rem;
        color: #a7f3d0;
        margin: 0;
        font-weight: 400;
    }
    
    /* Metric Cards System */
    .metric-card {
        background: rgba(255, 255, 255, 0.95);
        border: 1px solid #e2e8f0;
        border-top: 4px solid #10b981;
        border-radius: 14px;
        padding: 1.2rem 1.4rem;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.04);
        transition: all 0.25s ease-in-out;
    }
    .metric-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 22px rgba(0, 0, 0, 0.08);
    }
    .metric-label {
        font-size: 0.82rem;
        font-weight: 600;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.3rem;
    }
    .metric-value {
        font-size: 1.65rem;
        font-weight: 700;
        color: #0f172a;
    }
    .metric-subtext {
        font-size: 0.8rem;
        color: #059669;
        font-weight: 500;
        margin-top: 0.25rem;
    }
    
    /* Status Badges */
    .badge {
        display: inline-block;
        padding: 0.25rem 0.65rem;
        border-radius: 9999px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .badge-live { background-color: #d1fae5; color: #065f46; border: 1px solid #a7f3d0; }
    .badge-sim { background-color: #fef3c7; color: #92400e; border: 1px solid #fde68a; }
    .badge-low { background-color: #fee2e2; color: #991b1b; }
    .badge-med { background-color: #fef3c7; color: #92400e; }
    .badge-opt { background-color: #d1fae5; color: #065f46; }
    
    /* Section Cards & Box Containers */
    .section-box {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.02);
    }
    
    /* Streamlit Tabs Polish */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: #f1f5f9;
        padding: 6px;
        border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 44px;
        border-radius: 8px;
        padding: 0px 18px;
        font-weight: 600;
        color: #475569;
    }
    .stTabs [aria-selected="true"] {
        background-color: #ffffff !important;
        color: #047857 !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    }
    
    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #f8fafc;
        border-right: 1px solid #e2e8f0;
    }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Dual-Language Dictionary (English & Khmer - ខ្មែរ)
# ---------------------------------------------------------
lang = st.sidebar.radio("🌐 Language / ជ្រើសរើសភាសា", ["English", "ខ្មែរ"])

text = {
    "English": {
        "title": "🌱 StatNode Soil Health & GIS Dashboard",
        "subtitle": "Real-Time Spatial Intelligence, 3D Kriging AI & Rule-Based Priority Guidance",
        "filters": "⚙️ Controls & Configuration",
        "select_plots": "Select Plots to Analyze",
        "map_header": "📍 2D Spatial GIS & Interpolated Soil Map",
        "map_caption": "Color indicates nutrient status (🔴 Deficient | 🟡 Moderate | 🟢 Optimal). Circle opacity reflects Kriging confidence.",
        "stack_header": "🧊 3D Multi-Layer Spatial Intelligence Pipeline",
        "stack_caption": "Layer 1: Ground Probes | Layer 2: Kriging Continuous AI Surface | Layer 3: Rule-Based Priority Tier (from your own N/P/K/pH thresholds, not an external agronomic source)",
        "nutrient_select": "Select Soil Metric / Nutrient",
        "table_header": "📊 Soil Sample Readings Database",
        "legend": "🔴 Low/Deficient  🟡 Medium/Moderate  🟢 Optimal",
        "stats_header": "📈 Key Agronomic Metrics & Status",
        "cardi_header": "🌾 CARDI Variable-Rate Fertilizer Recommendations",
        "cardi_caption": "Calculated based on Cambodian Agricultural Research and Development Institute agronomic targets.",
        "crop_select": "Select Target Crop",
        "field_size": "Total Field Area (Hectares)",
        "download_csv": "📥 Export Soil Data (CSV)",
        "backend_url": "Backend API Endpoint",
        "map_style": "Base Map Layer",
        "viz_mode": "3D Renderer Engine",
        "phys_header": "🧱 Soil Physical Structure & Compaction Analysis",
        "tab_gis": "🗺️ 2D & 3D Spatial GIS Pipeline",
        "tab_cardi": "🌾 CARDI Fertilizer Calculator",
        "tab_data": "📊 Readings & Soil Structure",
        "tab_loocv": "🧪 Model Validation (LOOCV)",
        "tab_diag": "📡 Hardware Sensor Diagnostics",
    },
    "ខ្មែរ": {
        "title": "🌱 StatNode - ផ្ទាំងគ្រប់គ្រងសុខភាពដីភូមិ & ផែនទី GIS",
        "subtitle": "ទិដ្ឋភាពទូទៅនៃសុខភាពដី បញ្ញាសិប្បនិម្មិត Kriging 3D និងអនុសាសន៍ជី CARDI សម្រាប់សហគមន៍កសិកម្ម",
        "filters": "⚙️ ការកំណត់ & តម្រង",
        "select_plots": "ជ្រើសរើសដីធ្លីដែលចង់មើល",
        "map_header": "📍 ផែនទី GIS 2D និងលទ្ធផល Kriging",
        "map_caption": "ពណ៌បង្ហាញពីកម្រិត (🔴 ខ្វះជីជាតិ | 🟡 មធ្យម | 🟢 ល្អសមស្រប)។ ភាពស្រអាប់បង្ហាញពីភាពជឿជាក់។",
        "stack_header": "🧊 ផែនទីលំហរបញ្ញាសិប្បនិម្មិត 3D (3-Layer GIS Pipeline)",
        "stack_caption": "ស្រទាប់ទី១៖ ចំណុចដោតវាស់ | ស្រទាប់ទី២៖ បញ្ញាសិប្បនិម្មិត Kriging Surface | ស្រទាប់ទី៣៖ ចំណាត់ថ្នាក់អាទិភាព (ផ្អែកលើក្បួនច្បាប់ផ្ទាល់ខ្លួន មិនមែនប្រភពខាងក្រៅ)",
        "nutrient_select": "ជ្រើសរើសប្រភេទជីជាតិ / កម្រិតដី",
        "table_header": "📊 ទិន្នន័យគំរូដីលម្អិត",
        "legend": "🔴 ខ្វះជីជាតិ / ជូរខ្លាំង  🟡 មធ្យម  🟢 ល្អសមស្រប",
        "stats_header": "📈 សង្ខេបស្ថិតិ និងសូចនាករដី",
        "cardi_header": "🌾 អនុសាសន៍ជីបំប៉នតាមស្តង់ដារ CARDI",
        "cardi_caption": "គណនាតាមស្តង់ដារវិទ្យាស្ថានស្រាវជ្រាវ និងអភិវឌ្ឍន៍កសិកម្មកម្ពុជា (CARDI) សម្រាប់ដំណាំកសិកម្ម។",
        "crop_select": "ជ្រើសរើសប្រភេទដំណាំ",
        "field_size": "ទំហំផ្ទៃដីសរុប (ហិកតា)",
        "download_csv": "📥 ទាញយកទិន្នន័យជា CSV",
        "backend_url": "អាសយដ្ឋាន API Backend",
        "map_style": "ប្រភេទផែនទីបាត",
        "viz_mode": "ម៉ាស៊ីនបង្ហាញរូបភាព 3D",
        "phys_header": "🧱 វិភាគរចនាសម្ព័ន្ធដី និងកម្រិតណែនដី (Penetrometer PSI)",
        "tab_gis": "🗺️ ផែនទី GIS 2D & 3D",
        "tab_cardi": "🌾 អនុសាសន៍ជី CARDI",
        "tab_data": "📊 ទិន្នន័យ & រចនាសម្ព័ន្ធដី",
        "tab_loocv": "🧪 ការផ្ទៀងផ្ទាត់ម៉ូឌែល (LOOCV)",
        "tab_diag": "📡 ការធ្វើរោគវិនិច្ឆ័យសែនស័រ",
    }
}
t = text[lang]

# ---------------------------------------------------------
# Sidebar Controls & API Configuration
# ---------------------------------------------------------
st.sidebar.markdown(f"### {t['filters']}")
API_URL = st.sidebar.text_input(t["backend_url"], value="http://127.0.0.1:8000")

with st.sidebar.expander("⚙️ Visualization Engine Settings", expanded=True):
    viz_engine = st.radio(t["viz_mode"], ["Plotly 3D (Interactive)", "Matplotlib 3D (Static)"])
    map_tile_style = st.selectbox(t["map_style"], ["CartoDB positron", "OpenStreetMap", "CartoDB dark_matter"])

# ---------------------------------------------------------
# Agronomic Evaluator & Helpers (CARDI Standards)
# ---------------------------------------------------------
def evaluate_metric(nutrient: str, val: float) -> str:
    if pd.isna(val) or val is None:
        return "none"
    nutrient = str(nutrient).upper()
    if nutrient in ["N", "NITROGEN"]:
        return "low" if val < 25 else ("medium" if val <= 40 else "optimal")
    elif nutrient in ["P", "PHOSPHORUS"]:
        return "low" if val < 7 else ("medium" if val <= 15 else "optimal")
    elif nutrient in ["K", "POTASSIUM"]:
        return "low" if val < 25 else ("medium" if val <= 45 else "optimal")
    elif nutrient in ["PH", "SOIL_PH"]:
        return "low" if val < 5.5 else ("optimal" if val <= 7.2 else "medium")
    elif nutrient in ["MOISTURE", "WATER"]:
        return "low" if val < 30 else ("optimal" if val <= 70 else "medium")
    return "optimal"

def get_nutrient_color(nutrient: str, val: float) -> str:
    status = evaluate_metric(nutrient, val)
    if status == "low": return "#ef4444"      # Crimson Red
    if status == "medium": return "#f59e0b"   # Amber Orange
    return "#10b981"                          # Emerald Green

def run_loocv(df: pd.DataFrame, nutrient_col: str = "nitrogen"):
    col_map = {"N": "nitrogen", "P": "phosphorus", "K": "potassium", "ph": "ph", "moisture": "moisture"}
    target_col = col_map.get(str(nutrient_col).upper(), str(nutrient_col).lower())
    if target_col not in df.columns:
        target_col = "nitrogen" if "nitrogen" in df.columns else df.columns[0]
        
    valid_df = df.dropna(subset=['lon', 'lat', target_col])
    if len(valid_df) < 3:
        return None, None
        
    coords = valid_df[['lon', 'lat']].values
    values = valid_df[target_col].values.astype(float)
    n_points = len(valid_df)
    
    y_true = []
    y_pred = []
    
    for i in range(n_points):
        train_coords = np.delete(coords, i, axis=0)
        train_vals = np.delete(values, i)
        test_coord = coords[i]
        actual_val = values[i]
        
        pred_val = None
        try:
            ok = OrdinaryKriging(
                train_coords[:, 0], train_coords[:, 1], train_vals,
                variogram_model="spherical", verbose=False, enable_plotting=False
            )
            z_pred, _ = ok.execute("points", [test_coord[0]], [test_coord[1]])
            pred_val = float(np.ravel(z_pred)[0])
        except Exception:
            pass
            
        if pred_val is None or np.isnan(pred_val) or np.isinf(pred_val):
            try:
                res = griddata(train_coords, train_vals, test_coord, method='nearest')
                pred_val = float(np.ravel(res)[0])
            except Exception:
                pred_val = float(np.mean(train_vals))
                
        y_true.append(actual_val)
        y_pred.append(pred_val)
        
    y_true = np.nan_to_num(np.array(y_true, dtype=float))
    y_pred = np.nan_to_num(np.array(y_pred, dtype=float))
    
    try:
        rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
        mae = float(mean_absolute_error(y_true, y_pred))
        r2 = float(r2_score(y_true, y_pred)) if len(np.unique(y_true)) > 1 else 1.0
    except Exception:
        rmse = float(np.std(y_true - y_pred))
        mae = float(np.mean(np.abs(y_true - y_pred)))
        r2 = 0.0
        
    cv_df = valid_df[['village', 'lat', 'lon', target_col]].copy()
    cv_df['Predicted'] = np.round(y_pred, 2)
    cv_df['Abs Error'] = np.round(np.abs(y_true - y_pred), 2)
    
    metrics = {
        "rmse": rmse,
        "mae": mae,
        "r2": r2,
        "y_true": y_true,
        "y_pred": y_pred
    }
    return cv_df, metrics

def detect_sensor_anomalies(df: pd.DataFrame, z_threshold: float = 2.0):
    anomalies = []
    physical_limits = {
        "ph": (3.5, 9.0, "pH out of plausible soil range (3.5 - 9.0)"),
        "ec": (0.0, 2000.0, "EC exceeds maximum probe limit (> 2000 µS/cm)"),
        "nitrogen": (0.0, 150.0, "Nitrogen reading outside sensor operating specs"),
        "phosphorus": (0.0, 80.0, "Phosphorus reading outside sensor operating specs"),
        "potassium": (0.0, 200.0, "Potassium reading outside sensor operating specs"),
        "moisture": (5.0, 95.0, "Moisture sensor uncalibrated (<5% or >95%)"),
        "penetrometer_psi": (0.0, 500.0, "Compaction PSI out of gauge limits")
    }
    
    for idx, row in df.iterrows():
        plot_name = row.get('village', f"Plot {idx}")
        for col, (min_val, max_val, msg) in physical_limits.items():
            if col in df.columns and pd.notna(row[col]):
                val = float(row[col])
                if val < min_val or val > max_val:
                    anomalies.append({
                        "Plot Node": plot_name,
                        "Sensor Metric": col.upper(),
                        "Observed Value": val,
                        "Anomaly Category": "Out of Bounds",
                        "Severity": "🔴 Critical",
                        "Diagnostic Note": msg
                    })
                    
    num_cols = ['nitrogen', 'phosphorus', 'potassium', 'ph', 'moisture']
    for col in num_cols:
        if col in df.columns:
            vals = df[col].dropna()
            if len(vals) >= 4 and vals.std() > 0:
                z_scores = (df[col] - vals.mean()) / vals.std()
                for idx, z in z_scores.items():
                    if abs(z) >= z_threshold:
                        plot_name = df.loc[idx, 'village']
                        val = df.loc[idx, col]
                        anomalies.append({
                            "Plot Node": plot_name,
                            "Sensor Metric": col.upper(),
                            "Observed Value": val,
                            "Anomaly Category": f"Z-Score Drift (|Z|={abs(z):.2f})",
                            "Severity": "🟡 Warning",
                            "Diagnostic Note": f"Deviates from village mean ({vals.mean():.1f})"
                        })
                        
    return pd.DataFrame(anomalies)

# ---------------------------------------------------------
# Data Loader (Backend API + Fallback)
# ---------------------------------------------------------
@st.cache_data(ttl=10)
def fetch_readings(api_base: str):
    try:
        r = requests.get(f"{api_base}/readings", timeout=3)
        r.raise_for_status()
        data = r.json()
        rows = []
        for f in data.get("features", []):
            props = f["properties"]
            lng, lat = f["geometry"]["coordinates"]
            rows.append({
                "village": f"Plot {props['id']}",
                "lat": lat,
                "lon": lng,
                "nitrogen": props["n"],
                "phosphorus": props["p"],
                "potassium": props["k"],
                "ph": props["ph"],
                "moisture": props.get("moisture", 45.0),
                "temperature": props.get("temperature", 28.0),
                "ec": props.get("ec", 500.0),
                "soil_texture": props.get("soil_texture", "Loam"),
                "penetrometer_psi": props.get("penetrometer_psi", 170.0),
                "recorded_at": props.get("recorded_at"),
            })
        if not rows:
            raise ValueError("Empty feature list returned from API")
        return pd.DataFrame(rows), True
    except Exception:
        sample = pd.DataFrame({
            'village': ['Plot 1 (North)', 'Plot 2 (Central)', 'Plot 3 (East)', 'Plot 4 (South)', 'Plot 5 (West)', 'Plot 6 (NE Tier)'],
            'lat': [11.5702, 11.5708, 11.5714, 11.5696, 11.5690, 11.5720],
            'lon': [104.8982, 104.8988, 104.8994, 104.8976, 104.8970, 104.9000],
            'nitrogen': [18.0, 32.0, 45.0, 12.0, 38.0, 22.0],
            'phosphorus': [5.2, 9.8, 16.5, 4.0, 12.0, 6.5],
            'potassium': [20.0, 35.0, 52.0, 18.0, 42.0, 24.0],
            'ph': [5.2, 6.0, 6.8, 4.9, 6.4, 5.4],
            'moisture': [45.0, 52.0, 42.0, 38.0, 47.0, 55.0],
            'temperature': [27.4, 26.8, 28.1, 27.0, 27.9, 28.3],
            'ec': [520.0, 480.0, 560.0, 470.0, 540.0, 510.0],
            'soil_texture': ['Loam', 'Sandy Loam', 'Clay', 'Loamy Sand', 'Clay Loam', 'Sandy Clay'],
            'penetrometer_psi': [180.0, 150.0, 240.0, 130.0, 210.0, 190.0],
            'recorded_at': ['2026-08-18 09:30', '2026-08-18 10:15', '2026-08-18 11:00', '2026-08-18 11:45', '2026-08-18 12:30', '2026-08-18 13:10'],
        })
        return sample, False

# @st.cache_data(ttl=10)
# def fetch_heatmap(api_base: str, nutrient: str, clip: bool = False):
#     try:
#         params = {"grid_size": 25}
#         if clip:
#             params["clip"] = "true"
#             params["max_dist"] = 0.00045
#         r = requests.get(f"{api_base}/heatmap", params=params, timeout=4)
#         r.raise_for_status()
#         data = r.json()
#         points = [
#             {
#                 "lat": f["geometry"]["coordinates"][1],
#                 "lng": f["geometry"]["coordinates"][0],
#                 "value": f["properties"]["value"],
#                 "confidence": f["properties"].get("confidence", 0.8),
#             }
#             for f in data.get("features", [])
#             if f["properties"].get("nutrient") == nutrient
#         ]
#         return points if points else None
#     except Exception:
#         return None

@st.cache_data(ttl=3)
def fetch_heatmap(api_base: str, nutrient: str, clip: bool = False, min_lat: float = None, max_lat: float = None, min_lng: float = None, max_lng: float = None):
    try:
        params = {"grid_size": 12}
        if clip:
            params["clip"] = "true"
            params["max_dist"] = 0.00045
        if min_lat is not None and max_lat is not None and min_lng is not None and max_lng is not None:
            params["min_lat"] = str(min_lat)
            params["max_lat"] = str(max_lat)
            params["min_lng"] = str(min_lng)
            params["max_lng"] = str(max_lng)

        r = requests.get(f"{api_base}/heatmap", params=params, timeout=4)
        r.raise_for_status()
        data = r.json()
        points = [
            {
                "lat": f["geometry"]["coordinates"][1],
                "lng": f["geometry"]["coordinates"][0],
                "value": f["properties"]["value"],
                "confidence": f["properties"].get("confidence", 0.5),
            }
            for f in data.get("features", [])
            if f["properties"].get("nutrient") == nutrient
        ]
        return points if points else None
    except Exception:
        return None
    
# Load dataset
data, is_live = fetch_readings(API_URL)

# Multi-select plot filter
selected_plots = st.sidebar.multiselect(
    t["select_plots"],
    options=data['village'].tolist(),
    default=data['village'].tolist()
)
filtered_data = data[data['village'].isin(selected_plots)]
if filtered_data.empty:
    filtered_data = data

# ---------------------------------------------------------
# Top Header Banner
# ---------------------------------------------------------
st.markdown(f"""
    <div class="header-container">
        <div class="header-title">{t['title']}</div>
        <div class="header-subtitle">{t['subtitle']}</div>
    </div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Top Summary KPI Cards
# ---------------------------------------------------------
kpi1, kpi2, kpi3, kpi4, kpi5, kpi6 = st.columns(6)

n_avg = filtered_data['nitrogen'].mean()
p_avg = filtered_data['phosphorus'].mean()
k_avg = filtered_data['potassium'].mean()
ph_avg = filtered_data['ph'].mean()
moisture_avg = filtered_data['moisture'].mean() if 'moisture' in filtered_data.columns else 50.0

with kpi1:
    st.markdown(f"""
        <div class="metric-card" style="border-top-color: {'#10b981' if is_live else '#f59e0b'};">
            <div class="metric-label">System Mode</div>
            <div class="metric-value" style="font-size: 1.1rem; margin-top: 0.2rem;">
                <span class="badge {'badge-live' if is_live else 'badge-sim'}">
                    {'🟢 Live Database' if is_live else '⚡ Offline Mock'}
                </span>
            </div>
            <div class="metric-subtext">{len(filtered_data)} Plots Analyzed</div>
        </div>
    """, unsafe_allow_html=True)

with kpi2:
    st.markdown(f"""
        <div class="metric-card" style="border-top-color: #10b981;">
            <div class="metric-label">Avg Nitrogen</div>
            <div class="metric-value">{n_avg:.1f} <span style="font-size: 0.85rem;">ppm</span></div>
            <div class="metric-subtext">Target: 40 ppm</div>
        </div>
    """, unsafe_allow_html=True)

with kpi3:
    st.markdown(f"""
        <div class="metric-card" style="border-top-color: #3b82f6;">
            <div class="metric-label">Avg Phosphorus</div>
            <div class="metric-value">{p_avg:.1f} <span style="font-size: 0.85rem;">ppm</span></div>
            <div class="metric-subtext">Target: 15 ppm</div>
        </div>
    """, unsafe_allow_html=True)

with kpi4:
    st.markdown(f"""
        <div class="metric-card" style="border-top-color: #f59e0b;">
            <div class="metric-label">Avg Potassium</div>
            <div class="metric-value">{k_avg:.1f} <span style="font-size: 0.85rem;">ppm</span></div>
            <div class="metric-subtext">Target: 45 ppm</div>
        </div>
    """, unsafe_allow_html=True)

with kpi5:
    st.markdown(f"""
        <div class="metric-card" style="border-top-color: #8b5cf6;">
            <div class="metric-label">Avg Soil pH</div>
            <div class="metric-value">{ph_avg:.2f}</div>
            <div class="metric-subtext">Optimal: 6.0 - 7.0</div>
        </div>
    """, unsafe_allow_html=True)

with kpi6:
    health_score = int(np.clip((n_avg/40.0 + p_avg/15.0 + k_avg/45.0) / 3.0 * 100, 20, 100))
    st.markdown(f"""
        <div class="metric-card" style="border-top-color: #059669;">
            <div class="metric-label">Health Index</div>
            <div class="metric-value" style="color: #059669;">{health_score} / 100</div>
            <div class="metric-subtext">Overall Agronomic Rating</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------
# Clean Top-Level Tab Structure
# ---------------------------------------------------------

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    t["tab_gis"],
    t["tab_cardi"],
    t["tab_data"],
    t["tab_loocv"],
    t["tab_diag"]
])

# =========================================================
# TAB 1: 2D & 3D SPATIAL GIS PIPELINE
# =========================================================
with tab1:
    st.sidebar.markdown("---")
    nutrient_options = ["N", "P", "K", "ph", "moisture"]
    selected_nutrient = st.sidebar.selectbox(t["nutrient_select"], nutrient_options)
    
    col_map = {"N": "nitrogen", "P": "phosphorus", "K": "potassium", "ph": "ph", "moisture": "moisture"}
    target_col = col_map[selected_nutrient]

    # Section 1: 2D GIS Interactive Maps (Side-by-Side Dual Map View)
    st.subheader("🗺️ 2D Interactive GIS Spatial Intelligence Maps")
    st.caption("Side-by-side comparison of the full rectangular interpolation grid vs. the cropped probe field boundary map.")

    heatmap_style = st.radio(
        "🎨 Heatmap Layer Rendering Style:",
        ["🌊 Smooth QGIS Continuous Surface", "🔴 Discrete Grid Points"],
        index=0,
        horizontal=True,
    )
    use_smooth = (heatmap_style == "🌊 Smooth QGIS Continuous Surface")

    # def build_folium_map(heatmap_pts, draw_boundary=False, smooth=True):
    #     center_lat = filtered_data['lat'].mean()
    #     center_lng = filtered_data['lon'].mean()
        
    #     m_obj = folium.Map(location=[center_lat, center_lng], zoom_start=17, tiles=None)

    #     # 1. Real Satellite Imagery Layer (Esri World Imagery)
    #     folium.TileLayer(
    #         tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    #         attr="Esri World Imagery",
    #         name="🛰️ Real Satellite View",
    #         overlay=False,
    #         control=True
    #     ).add_to(m_obj)

    #     # 2. Light Vector Street Map Layer
    #     folium.TileLayer(
    #         tiles="cartodbpositron",
    #         attr="CartoDB",
    #         name="🗺️ Light Street View",
    #         overlay=False,
    #         control=True
    #     ).add_to(m_obj)

    #     # 3. Smooth QGIS Heatmap Surface Layer
    #     if heatmap_pts:
    #         if smooth:
    #             heat_data = [[p["lat"], p["lng"], float(p["value"])] for p in heatmap_pts]
    #             HeatMap(
    #                 heat_data,
    #                 min_opacity=0.35,
    #                 radius=22,
    #                 blur=16,
    #                 gradient={0.2: '#ef4444', 0.5: '#f59e0b', 0.85: '#10b981'}
    #             ).add_to(m_obj)
    #         else:
    #             for p in heatmap_pts:
    #                 color = get_nutrient_color(selected_nutrient, p["value"])
    #                 folium.CircleMarker(
    #                     location=[p["lat"], p["lng"]],
    #                     radius=5,
    #                     color=None,
    #                     fill=True,
    #                     fill_color=color,
    #                     fill_opacity=max(0.2, min(0.85, p["confidence"])),
    #                     stroke=False,
    #                 ).add_to(m_obj)

    #     # 4. Field Boundary Polygon
    #     if draw_boundary and len(filtered_data) >= 3:
    #         pts = list(zip(filtered_data['lat'].tolist(), filtered_data['lon'].tolist()))
    #         folium.PolyLine(
    #             pts + [pts[0]],
    #             color="#60a5fa",
    #             weight=3,
    #             dash_array="6, 6",
    #             tooltip="Tested Probe Field Boundary"
    #         ).add_to(m_obj)

    #     # 5. Ground Reality Probe Point Markers
    #     for _, row in filtered_data.iterrows():
    #         val = row[target_col]
    #         status = evaluate_metric(selected_nutrient, val)
    #         color = get_nutrient_color(selected_nutrient, val)
            
    #         popup_html = f"""
    #         <div style="font-family: sans-serif; width: 190px;">
    #             <b style="font-size: 1.05rem; color: #0f172a;">{row['village']}</b><br>
    #             <hr style="margin: 4px 0; border: 0; border-top: 1px solid #cbd5e1;">
    #             <b>{selected_nutrient.upper()} Level:</b> <span style="color:{color}; font-weight:bold;">{val}</span><br>
    #             <b>Status:</b> <span class="badge badge-{status[:3]}">{status.upper()}</span><br>
    #             <small><b>Recorded:</b> {row.get('recorded_at', 'N/A')}</small>
    #         </div>
    #         """
            
    #         folium.CircleMarker(
    #             location=[row['lat'], row['lon']],
    #             radius=9,
    #             color='#ffffff',
    #             weight=2.5,
    #             fill=True,
    #             fill_color=color,
    #             fill_opacity=0.95,
    #             popup=folium.Popup(popup_html, max_width=220),
    #             tooltip=f"{row['village']}: {selected_nutrient.upper()} = {val}"
    #         ).add_to(m_obj)

    #     # Add Layer Switcher Control in top right corner
    #     folium.LayerControl(position="topright", collapsed=False).add_to(m_obj)

    #     return m_obj

    # Helper function to generate Folium map with Real Satellite View
    def build_folium_map(heatmap_pts, draw_boundary=False, smooth=True):
        center_lat = filtered_data['lat'].mean()
        center_lng = filtered_data['lon'].mean()
        m_obj = folium.Map(location=[center_lat, center_lng], zoom_start=18, tiles=None)

        if heatmap_pts:
            krig_vals = [float(p["value"]) for p in heatmap_pts]
            min_krig, max_krig = min(krig_vals), max(krig_vals)
        else:
            min_krig, max_krig = 0.0, 100.0

        def get_kriging_color(val: float, min_v: float, max_v: float) -> str:
            if min_v == max_v:
                norm = 0.5
            else:
                norm = max(0.0, min(1.0, (val - min_v) / max(max_v - min_v, 0.001)))
            cmap = plt.get_cmap("RdYlGn")
            rgba = cmap(norm)
            return mcolors.to_hex(rgba)

        # 1. Real High-Resolution Satellite View (Esri World Imagery)
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Imagery",
            name="🛰️ Real Satellite View",
            overlay=False,
            control=True
        ).add_to(m_obj)

        # 2. Light Vector Street View
        folium.TileLayer(
            tiles="cartodbpositron",
            attr="CartoDB",
            name="🗺️ Light Street View",
            overlay=False,
            control=True
        ).add_to(m_obj)

        # 3. Heatmap points (Smooth QGIS Surface vs Discrete Grid Dots)
        if heatmap_pts:
            if smooth:
                st.caption("ℹ️ Smooth mode shows nutrient value only - it cannot display confidence. Switch to Discrete Grid Points to see confidence as fading opacity.")
                heat_data = [[p["lat"], p["lng"], float(p["value"])] for p in heatmap_pts]
                HeatMap(
                    heat_data,
                    min_opacity=0.35,
                    radius=22,
                    blur=16,
                    gradient={0.2: '#ef4444', 0.5: '#f59e0b', 0.85: '#10b981'}
                ).add_to(m_obj)
            else:
                for p in heatmap_pts:
                    # 1. Color comes from Kriging predicted value (Red at Phnom Penh, Orange/Yellow at Kampong Cham)
                    color = get_kriging_color(p["value"], min_krig, max_krig)
                    conf = float(p.get("confidence", 0.5))
                    
                    # 2. Transparency comes from Confidence (Dark near probe, Light & Faded far away)
                    op = max(0.08, min(0.92, conf ** 1.8))
                    
                    folium.CircleMarker(
                        location=[p["lat"], p["lng"]],
                        radius=3,
                        color=None,
                        fill=True,
                        fill_color=color,
                        fill_opacity=op,
                        stroke=False,
                        tooltip=f"{selected_nutrient.upper()}: {p['value']} (Confidence: {int(conf*100)}%)"
                    ).add_to(m_obj)

        # 4. Field Boundary polygon (for cropped probe map)
        if draw_boundary and len(filtered_data) >= 3:
            pts = list(zip(filtered_data['lat'].tolist(), filtered_data['lon'].tolist()))
            folium.PolyLine(
                pts + [pts[0]],
                color="#60a5fa",
                weight=3,
                dash_array="6, 6",
                tooltip="Tested Probe Boundary"
            ).add_to(m_obj)

        # 5. Ground Reality Probe Points
        for _, row in filtered_data.iterrows():
            val = row[target_col]
            status = evaluate_metric(selected_nutrient, val)
            color = get_nutrient_color(selected_nutrient, val)
            
            popup_html = f"""
            <div style="font-family: sans-serif; width: 190px;">
                <b style="font-size: 1.05rem; color: #0f172a;">{row['village']}</b><br>
                <hr style="margin: 4px 0; border: 0; border-top: 1px solid #cbd5e1;">
                <b>{selected_nutrient.upper()} Level:</b> <span style="color:{color}; font-weight:bold;">{val}</span><br>
                <b>Status:</b> <span class="badge badge-{status[:3]}">{status.upper()}</span><br>
                <br>
                <small><b>Soil Texture:</b> {row.get('soil_texture', 'N/A')}</small><br>
                <small><b>Compaction:</b> {row.get('penetrometer_psi', 'N/A')} PSI</small><br>
                <small><b>Recorded:</b> {row.get('recorded_at', 'N/A')}</small>
            </div>
            """
            
            folium.CircleMarker(
                location=[row['lat'], row['lon']],
                radius=9,
                color='#ffffff',
                weight=2.5,
                fill=True,
                fill_color=color,
                fill_opacity=0.95,
                popup=folium.Popup(popup_html, max_width=220),
                tooltip=f"{row['village']}: {selected_nutrient.upper()} = {val}"
            ).add_to(m_obj)

        # Add Layer Control Switcher in top right corner
        folium.LayerControl(position="topright", collapsed=False).add_to(m_obj)

        return m_obj

    f_lat_min, f_lat_max = float(filtered_data['lat'].min()), float(filtered_data['lat'].max())
    f_lng_min, f_lng_max = float(filtered_data['lon'].min()), float(filtered_data['lon'].max())

    st.markdown(f"### {t['map_header']}")
    st.caption(t["map_caption"])

    heatmap_full = fetch_heatmap(API_URL, selected_nutrient, clip=False, min_lat=f_lat_min, max_lat=f_lat_max, min_lng=f_lng_min, max_lng=f_lng_max) if is_live else None
    m1 = build_folium_map(heatmap_full, draw_boundary=False, smooth=use_smooth)
    st_folium(m1, use_container_width=True, height=520, key="map_full", returned_objects=[])

    st.markdown("<br>", unsafe_allow_html=True)

    # Section 2: 3D Multi-Layer Spatial Intelligence Pipeline
    st.subheader(t["stack_header"])
    st.caption(t["stack_caption"])

    if len(filtered_data) >= 3:
        with st.spinner("Executing PyKrige Ordinary Kriging & 3D Spatial Pipeline..."):
            sample_lng = filtered_data['lon'].values
            sample_lat = filtered_data['lat'].values
            sample_val = filtered_data[target_col].values

            lng_buf = max((sample_lng.max() - sample_lng.min()) * 0.20, 0.0006)
            lat_buf = max((sample_lat.max() - sample_lat.min()) * 0.20, 0.0006)

            grid_size = 28
            grid_lng = np.linspace(sample_lng.min() - lng_buf, sample_lng.max() + lng_buf, grid_size)
            grid_lat = np.linspace(sample_lat.min() - lat_buf, sample_lat.max() + lat_buf, grid_size)
            X, Y = np.meshgrid(grid_lng, grid_lat)

            try:
                ok = OrdinaryKriging(sample_lng, sample_lat, sample_val, variogram_model="spherical", verbose=False, enable_plotting=False)
                z_pred, ss_3d = ok.execute("grid", grid_lng, grid_lat)
                kriging_grid = np.clip(np.array(z_pred), 0, None)
                # Same confidence normalization validated on the 2D map -
                # captured here too instead of being discarded, so at
                # least the hover tooltip can show it. Plotly's Surface
                # trace doesn't support per-vertex opacity, so this can't
                # fade the surface itself the way the 2D map does - shown
                # as a number on hover instead, better than nothing.
                ss_arr = np.array(ss_3d)
                ss_min_3d, ss_max_3d = float(ss_arr.min()), float(ss_arr.max())
                ss_range_3d = ss_max_3d - ss_min_3d if ss_max_3d > ss_min_3d else 1.0
                confidence_grid = 1.0 - ((ss_arr - ss_min_3d) / ss_range_3d)
            except Exception:
                try:
                    kriging_grid = griddata((sample_lng, sample_lat), sample_val, (X, Y), method='nearest')
                    kriging_grid = np.nan_to_num(kriging_grid, nan=float(np.mean(sample_val)))
                except Exception:
                    kriging_grid = np.full_like(X, float(np.mean(sample_val)))
                confidence_grid = np.full_like(kriging_grid, 0.5)
                st.warning("⚠️ 3D Kriging failed for this nutrient - showing a cruder fallback estimate (nearest-neighbor), not real Kriging interpolation.")

            # Prescription matrix
            prescription_grid = np.zeros_like(kriging_grid)
            for i in range(grid_size):
                for j in range(grid_size):
                    eval_st = evaluate_metric(selected_nutrient, kriging_grid[i, j])
                    prescription_grid[i, j] = 3.0 if eval_st == "low" else (2.0 if eval_st == "medium" else 1.0)

            # --- PLOTLY 3D INTERACTIVE ---
            if "Plotly" in viz_engine:
                Z_PRESCRIPTION, Z_KRIGING, Z_PROBE = 0.0, 4.5, 9.0

                fig = go.Figure()

                # Layer 3: Priority tier (from your own thresholds, not an external source)
                fig.add_trace(go.Surface(
                    x=X, y=Y, z=np.full_like(X, Z_PRESCRIPTION),
                    surfacecolor=prescription_grid,
                    colorscale="Blues",
                    showscale=False,
                    name="Layer 3: Priority Tier",
                    hovertemplate="Priority Tier: %{surfacecolor}<extra></extra>",
                    opacity=0.85
                ))

                # Layer 2: Kriging Surface
                colorscale_choice = "RdYlGn" if selected_nutrient in ['N', 'P', 'K', 'ph'] else "Blues"
                fig.add_trace(go.Surface(
                    x=X, y=Y, z=np.full_like(X, Z_KRIGING) + (kriging_grid - kriging_grid.min()) / (kriging_grid.max() - kriging_grid.min() + 1e-5) * 1.5,
                    surfacecolor=kriging_grid,
                    colorscale=colorscale_choice,
                    colorbar=dict(title=f"{selected_nutrient.upper()}", len=0.6, y=0.5),
                    name=f"Layer 2: {selected_nutrient.upper()} Kriging",
                    customdata=confidence_grid,
                    hovertemplate=f"Interpolated {selected_nutrient.upper()}: %{{surfacecolor:.2f}}<br>Confidence: %{{customdata:.0%}}<extra></extra>",
                    opacity=0.90
                ))

                # Layer 1: Probes
                fig.add_trace(go.Scatter3d(
                    x=sample_lng, y=sample_lat, z=np.full_like(sample_lng, Z_PROBE),
                    mode='markers+text',
                    marker=dict(size=8, color='#8B0000', symbol='diamond', line=dict(color='white', width=1)),
                    text=filtered_data['village'],
                    name="Layer 1: Probe Points",
                    hovertemplate="<b>%{text}</b><br>Lon: %{x}<br>Lat: %{y}<extra></extra>"
                ))

                # Pillars
                for slng, slat in zip(sample_lng, sample_lat):
                    fig.add_trace(go.Scatter3d(
                        x=[slng, slng], y=[slat, slat], z=[Z_PRESCRIPTION, Z_PROBE],
                        mode='lines',
                        line=dict(color='rgba(100, 116, 139, 0.4)', width=2, dash='dot'),
                        showlegend=False,
                        hoverinfo='none'
                    ))

                fig.update_layout(
                    scene=dict(
                        xaxis=dict(title="Longitude"),
                        yaxis=dict(title="Latitude"),
                        zaxis=dict(title="Layer", range=[-1, 11], tickvals=[Z_PRESCRIPTION, Z_KRIGING, Z_PROBE], ticktext=["L3: Priority Tier", "L2: Kriging Surface", "L1: Probe Points"]),
                        aspectmode='manual',
                        aspectratio=dict(x=1, y=1, z=0.65),
                        camera=dict(eye=dict(x=1.4, y=-1.4, z=1.1))
                    ),
                    margin=dict(l=0, r=0, b=0, t=30),
                    height=520
                )
                st.plotly_chart(fig, use_container_width=True)

            else:
                # Static Matplotlib fallback
                fig = plt.figure(figsize=(10, 5), dpi=180)
                ax = fig.add_subplot(111, projection='3d')

                Z_PRESCRIPTION, Z_KRIGING, Z_PROBE = 0.0, 4.5, 9.0
                ax.contourf(X, Y, prescription_grid, zdir='z', offset=Z_PRESCRIPTION, cmap='Blues', alpha=0.85, levels=3)
                cmap_name = 'RdYlGn' if selected_nutrient in ['N', 'P', 'K', 'ph'] else 'Blues'
                ax.contourf(X, Y, kriging_grid, zdir='z', offset=Z_KRIGING, cmap=cmap_name, alpha=0.90, levels=15)

                surface_dummy = np.full_like(X, Z_PROBE)
                ax.plot_surface(X, Y, surface_dummy, color='#90EE90', alpha=0.25, edgecolor='#2E8B57', lw=0.2)
                ax.scatter(sample_lng, sample_lat, np.full_like(sample_lng, Z_PROBE), c='#8B0000', s=70, marker='v', edgecolors='black')

                ax.view_init(elev=24, azim=-55)
                ax.set_zlim(-1, 11)
                ax.set_axis_off()
                plt.tight_layout()

                st.pyplot(fig, use_container_width=True)
                plt.close(fig)

    else:
        st.info("ℹ️ Requires at least 3 distinct soil sample plots to generate 3D Spatial Kriging Pipeline.")

# =========================================================
# TAB 2: CARDI FERTILIZER CALCULATOR
# =========================================================
with tab2:
    st.subheader(t["cardi_header"])
    st.caption(t["cardi_caption"])

    fcol1, fcol2 = st.columns([1, 2])
    with fcol1:
        st.info("📖 This calculator is based on CARDI/MAFF/IRRI guidance for **paddy rice** specifically. The source document does not differentiate by season or provide thresholds for other crops - other crop selections have been removed rather than shown with unsupported numbers.")
        field_ha = st.number_input(t["field_size"], min_value=0.1, max_value=50.0, value=1.0, step=0.5)
        
        st.markdown("""
            <div class="section-box">
                <h4 style="margin-top:0; color:#065f46;">💡 Fertilizer Index Formula</h4>
                <small>
                • <b>Urea (46-0-0)</b>: Supplies Nitrogen (N)<br>
                • <b>DAP (18-46-0)</b>: Supplies Phosphorus (P₂O₅) + N<br>
                • <b>MOP / KCl (0-0-60)</b>: Supplies Potassium (K₂O)<br>
                • <b>Bag Size</b>: 50 kg / bag
                </small>
            </div>
        """, unsafe_allow_html=True)

    with fcol2:
        # Uses the SAME engine as the Telegram bot (Shared/recommendation_engine.py)
        # - CARDI (2019) Prateah Lang soil group target (N:P2O5:K2O = 45:23:30
        # kg/ha), properly converts elemental soil readings and deficits to
        # oxide-equivalent form before sizing DAP/MOP, and nets out DAP's
        # nitrogen contribution before sizing Urea. Previously this dashboard
        # used a separate, simpler tiered-classification calculation that
        # could produce very different bag counts from the bot for the same
        # soil reading - verified up to 4x different in testing.

        calc = calculate_fertilizer_bags(
            n_ppm=n_avg, p_ppm=p_avg, k_ppm=k_avg, field_area_ha=field_ha
        )
        urea_bags, dap_bags, mop_bags = calc["urea_bags"], calc["dap_bags"], calc["mop_bags"]

        st.caption("📖 Source: CARDI (2019), Prateah Lang soil group standard - same engine used by the Telegram bot, so numbers here always match what farmers receive.")

        st.markdown("#### 📦 Prescribed Commercial Fertilizer Quantity")
        rc1, rc2, rc3 = st.columns(3)
        with rc1:
            st.markdown(f"""
                <div class="metric-card" style="border-top-color: #10b981;">
                    <div class="metric-label">Urea (46-0-0)</div>
                    <div class="metric-value">{urea_bags} <span style="font-size:0.9rem;">bags</span></div>
                    <div class="metric-subtext">{calc['urea_kg']} kg total</div>
                </div>
            """, unsafe_allow_html=True)

        with rc2:
            st.markdown(f"""
                <div class="metric-card" style="border-top-color: #3b82f6;">
                    <div class="metric-label">DAP (18-46-0)</div>
                    <div class="metric-value">{dap_bags} <span style="font-size:0.9rem;">bags</span></div>
                    <div class="metric-subtext">{calc['dap_kg']} kg total</div>
                </div>
            """, unsafe_allow_html=True)

        with rc3:
            st.markdown(f"""
                <div class="metric-card" style="border-top-color: #f59e0b;">
                    <div class="metric-label">MOP / KCl (0-0-60)</div>
                    <div class="metric-value">{mop_bags} <span style="font-size:0.9rem;">bags</span></div>
                    <div class="metric-subtext">{calc['mop_kg']} kg total</div>
                </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        # Lime/zinc guidance now matches the bot's messages.py exactly
        # (1-2 t/ha lime, sourced range) instead of the dashboard's
        # previous separate, slightly different figure (2 t/ha within a
        # 1-3 t/ha range) - another place the two had silently drifted.
        if ph_avg < 5.5:
            st.warning(f"⚠️ **Acidic Soil Alert (Avg pH = {ph_avg:.2f})**: Apply agricultural lime (CaCO₃) at **1-2 tonnes/ha** ({field_ha * 1500:.0f} kg for this field, using the range midpoint) 2-4 weeks before planting.")
        elif ph_avg > 7.5:
            st.warning(f"⚠️ **Alkaline Soil Alert (Avg pH = {ph_avg:.2f})**: Consider organic matter or ammonium sulfate (21-0-0) to help reduce alkalinity.")

        with st.expander("🔍 Preview exact farmer message (what the Telegram bot sends)"):
            preview_message = get_farmer_recommendation(
                n_ppm=n_avg, p_ppm=p_avg, k_ppm=k_avg,
                field_area_ha=field_ha, ph_val=ph_avg, moisture_val=moisture_avg,
            )
            # Bot message uses Telegram's HTML formatting - strip tags for
            # a clean plain-text preview here rather than rendering raw HTML
            import re
            plain_preview = re.sub(r"<[^>]+>", "", preview_message)
            st.text(plain_preview)

    st.markdown("#### 📋 Plot Recommendation Matrix")
    rec_rows = []
    for _, r in filtered_data.iterrows():
        n_st = evaluate_metric("N", r['nitrogen'])
        p_st = evaluate_metric("P", r['phosphorus'])
        k_st = evaluate_metric("K", r['potassium'])
        ph_st = evaluate_metric("ph", r['ph'])
        
        rec_rows.append({
            "Plot Name": r['village'],
            "Nitrogen (N)": f"{r['nitrogen']} ppm ({n_st.upper()})",
            "Phosphorus (P)": f"{r['phosphorus']} ppm ({p_st.upper()})",
            "Potassium (K)": f"{r['potassium']} ppm ({k_st.upper()})",
            "pH Level": f"{r['ph']} ({ph_st.upper()})",
            "Action Advice": "Apply Nitrogen Boost" if n_st == "low" else ("Apply Lime" if ph_st == "low" else "Maintain Current Balance")
        })
    st.dataframe(pd.DataFrame(rec_rows), use_container_width=True)

# =========================================================
# TAB 3: READINGS & SOIL PHYSICAL STRUCTURE
# =========================================================
with tab3:
    st.subheader(t["table_header"])

    def highlight_status(val, metric_type):
        st_eval = evaluate_metric(metric_type, val)
        if st_eval == "low":
            return 'background-color: #fee2e2; color: #991b1b; font-weight: bold;'
        elif st_eval == "medium":
            return 'background-color: #fef3c7; color: #92400e;'
        elif st_eval == "optimal":
            return 'background-color: #d1fae5; color: #065f46;'
        return ''

    styled_df = filtered_data[['village', 'nitrogen', 'phosphorus', 'potassium', 'ph', 'moisture', 'soil_texture', 'penetrometer_psi']].style\
        .map(lambda v: highlight_status(v, "N"), subset=['nitrogen'])\
        .map(lambda v: highlight_status(v, "P"), subset=['phosphorus'])\
        .map(lambda v: highlight_status(v, "K"), subset=['potassium'])\
        .map(lambda v: highlight_status(v, "ph"), subset=['ph'])

    st.dataframe(styled_df, use_container_width=True)
    st.caption(t["legend"])

    csv_data = filtered_data.to_csv(index=False).encode('utf-8')
    st.download_button(
        label=t["download_csv"],
        data=csv_data,
        file_name="statnode_soil_readings.csv",
        mime="text/csv",
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader(t["phys_header"])

    pcol1, pcol2 = st.columns(2)
    with pcol1:
        st.markdown("##### 🧱 Soil Texture Breakdown")
        tex_series = filtered_data['soil_texture'].fillna('Unspecified')
        texture_counts = tex_series.value_counts().reset_index()
        texture_counts.columns = ['Soil Texture', 'Count']
        fig_tex = go.Figure(data=[go.Pie(labels=texture_counts['Soil Texture'], values=texture_counts['Count'], hole=.4)])
        fig_tex.update_layout(margin=dict(l=20, r=20, t=20, b=20), height=280)
        st.plotly_chart(fig_tex, use_container_width=True)

    with pcol2:
        st.markdown("##### 🔨 Penetrometer Compaction Level (PSI)")
        psi_clean = [float(psi) if (psi is not None and not pd.isna(psi)) else 0.0 for psi in filtered_data['penetrometer_psi']]
        psi_colors = ['#ef4444' if psi > 200 else '#10b981' for psi in psi_clean]
        fig_psi = go.Figure(data=[go.Bar(
            x=filtered_data['village'],
            y=psi_clean,
            marker_color=psi_colors
        )])
        fig_psi.update_layout(
            yaxis_title="PSI (Root Resistance)",
            margin=dict(l=20, r=20, t=20, b=20),
            height=280
        )
        st.plotly_chart(fig_psi, use_container_width=True)

# =========================================================
# TAB 4: MODEL ACCURACY BENCHMARK (LOOCV)
# =========================================================
with tab4:
    st.subheader("🧪 Leave-One-Out Cross-Validation (LOOCV)")
    st.caption("Evaluates spatial Kriging model prediction accuracy by holding out each sample point.")

    target_loocv_nutrient = st.selectbox(
        "Select Soil Metric for LOOCV Validation",
        ["nitrogen", "phosphorus", "potassium", "ph", "moisture"],
        key="loocv_select_unique"
    )

    loocv_res = run_loocv(filtered_data, target_loocv_nutrient)
    if loocv_res is not None and loocv_res[0] is not None:
        cv_table, metrics = loocv_res

        mcol1, mcol2, mcol3 = st.columns(3)
        mcol1.metric("RMSE (Root Mean Sq Error)", f"{metrics['rmse']:.3f}")
        mcol2.metric("MAE (Mean Absolute Error)", f"{metrics['mae']:.3f}")
        mcol3.metric("R² Score (Goodness of Fit)", f"{metrics['r2']:.3f}")

        fig_cv = go.Figure()
        min_v = min(metrics['y_true'].min(), metrics['y_pred'].min()) * 0.9
        max_v = max(metrics['y_true'].max(), metrics['y_pred'].max()) * 1.1
        
        fig_cv.add_trace(go.Scatter(
            x=[min_v, max_v], y=[min_v, max_v],
            mode='lines', line=dict(color='gray', dash='dash'),
            name='Ideal Prediction (y = x)'
        ))
        
        fig_cv.add_trace(go.Scatter(
            x=metrics['y_true'],
            y=metrics['y_pred'],
            mode='markers+text',
            text=cv_table['village'],
            marker=dict(size=10, color='#059669', line=dict(width=1, color='black')),
            name='LOOCV Samples',
            hovertemplate="<b>%{text}</b><br>Observed: %{x}<br>Predicted: %{y:.2f}<extra></extra>"
        ))
        
        fig_cv.update_layout(
            title=f"Observed vs. Predicted Values ({target_loocv_nutrient.upper()})",
            xaxis_title="Observed Ground Truth",
            yaxis_title="Predicted Kriging Value",
            height=400,
            margin=dict(l=20, r=20, t=40, b=20)
        )
        st.plotly_chart(fig_cv, use_container_width=True)

        st.markdown("#### 📋 LOOCV Residuals Table")
        st.dataframe(cv_table, use_container_width=True)
    else:
        st.info("ℹ️ Requires at least 3 sample points to run Cross-Validation.")

# =========================================================
# TAB 5: HARDWARE SENSOR DIAGNOSTICS & DRIFT
# =========================================================
with tab5:
    st.subheader("📡 IoT Sensor Diagnostics & Anomaly Inspector")
    st.caption("Detects out-of-bounds sensor readings, hardware calibration drift, and noisy probe signals.")

    z_sens = st.slider("Z-Score Sensitivity Threshold", min_value=1.5, max_value=3.0, value=2.0, step=0.1)
    
    anom_df = detect_sensor_anomalies(filtered_data, z_threshold=z_sens)

    if not anom_df.empty:
        st.warning(f"⚠️ **Detected {len(anom_df)} Sensor Anomalies / Calibration Warnings!**")
        st.dataframe(anom_df, use_container_width=True)
    else:
        st.success("✅ **All Hardware Sensors Operating Normally.** No calibration drift or physical out-of-bounds readings detected.")


