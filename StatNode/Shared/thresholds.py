# Threshold bands and agronomic standards for Cambodian Lowland Rice
# (CARDI Standards)

# Classification Bands for Soil Status
THRESHOLDS = {
    "N": {"low": 10.0, "high": 25.0},         # mg/kg (ppm), elemental N
    "P": {"low": 5.0, "high": 12.0},          # mg/kg (ppm), elemental P
    "K": {"low": 50.0, "high": 100.0},        # mg/kg (ppm), elemental K
    "ph": {"low": 5.5, "high": 6.5},          # unitless
    "moisture": {"low": 40.0, "high": 80.0},  # %
}

# CARDI Target Nutrient Standards for Rice (kg/ha, ELEMENTAL)
# Source: CARDI (2019), Prateah Lang soil group - the most common soil
# type in Cambodia and confirmed present in Kandal province, our
# target region. Rainfed condition, non-photoperiod-sensitive variety.
# Published as N:P2O5:K2O = 45:23:30 kg/ha. P and K are converted from
# oxide form to elemental form below, since sensor readings report
# elemental ppm, not oxide equivalents.
#   P2O5 -> elemental P : x 0.436   ->  23 x 0.436 = 10.03
#   K2O  -> elemental K : x 0.830   ->  30 x 0.830 = 24.90
TARGET_N_KGHA = 45.0
TARGET_P_KGHA = 10.03
TARGET_K_KGHA = 24.9

# Conversion factors, reused in recommendation_engine.py to convert an
# elemental nutrient DEFICIT back into oxide-equivalent terms before
# sizing DAP/MOP - both fertilizer ratios below are oxide-based (per
# the bag's printed N-P2O5-K2O grade), so a straight elemental deficit
# cannot be divided by them directly without this conversion.
ELEMENTAL_TO_OXIDE_P = 1 / 0.436   # approx 2.294
ELEMENTAL_TO_OXIDE_K = 1 / 0.830   # approx 1.205

# Soil Conversion Factor: 1 ppm (mg/kg) topsoil approx 2.6 kg/ha available nutrient
PPM_TO_KGHA = 2.6

# Commercial Fertilizer Nutrient Ratios (as printed on the bag)
UREA_N_RATIO = 0.46  # Urea (46-0-0): 46% Nitrogen (elemental - urea has no oxide form)
DAP_P_RATIO = 0.46   # DAP (18-46-0): 46% P2O5
DAP_N_RATIO = 0.18   # DAP (18-46-0): 18% Nitrogen
MOP_K_RATIO = 0.60   # MOP (0-0-60): 60% K2O

BAG_WEIGHT_KG = 50.0


def classify(nutrient: str, value: float) -> str:
    """Return 'low', 'medium', or 'high' for a given nutrient/sensor value."""
    key = "ph" if nutrient.lower() == "ph" else nutrient.upper()
    if key not in THRESHOLDS:
        key = nutrient

    band = THRESHOLDS[key]
    if value < band["low"]:
        return "low"
    elif value > band["high"]:
        return "high"
    else:
        return "medium"