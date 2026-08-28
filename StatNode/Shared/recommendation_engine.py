from .thresholds import (
    TARGET_N_KGHA, TARGET_P_KGHA, TARGET_K_KGHA,
    PPM_TO_KGHA, UREA_N_RATIO, DAP_P_RATIO, DAP_N_RATIO, MOP_K_RATIO, BAG_WEIGHT_KG,
    ELEMENTAL_TO_OXIDE_P, ELEMENTAL_TO_OXIDE_K,
)
from .messages import generate_telegram_message


def calculate_fertilizer_bags(n_ppm: float, p_ppm: float, k_ppm: float, field_area_ha: float) -> dict:
    """
    Calculates physical 50kg fertilizer bag requirements based on soil ppm and field size.
    Includes multi-nutrient adjustment: Subtracts N supplied by DAP before computing Urea.

    Unit handling: sensor readings and TARGET_*_KGHA are elemental.
    DAP/MOP composition ratios (DAP_P_RATIO, MOP_K_RATIO) are oxide-based
    (P2O5, K2O), matching what's printed on the fertilizer bag. The P
    and K deficits are converted to oxide-equivalent terms before being
    divided by those ratios, so the resulting bag sizes are correct.
    """
    # 1. Convert current soil ppm to available kg/ha (elemental)
    current_n = n_ppm * PPM_TO_KGHA
    current_p = p_ppm * PPM_TO_KGHA
    current_k = k_ppm * PPM_TO_KGHA

    # 2. Calculate pure nutrient deficits (kg/ha, elemental)
    def_n = max(0.0, TARGET_N_KGHA - current_n)
    def_p_elemental = max(0.0, TARGET_P_KGHA - current_p)
    def_k_elemental = max(0.0, TARGET_K_KGHA - current_k)

    # 2b. Convert P and K deficits to oxide-equivalent, to match the
    # fertilizer ratios below (this step was missing previously - it's
    # what makes the DAP/MOP bag sizes agronomically correct).
    def_p_oxide = def_p_elemental * ELEMENTAL_TO_OXIDE_P
    def_k_oxide = def_k_elemental * ELEMENTAL_TO_OXIDE_K

    # 3. Calculate DAP required (based on Phosphorus deficit, oxide terms)
    dap_kg = (def_p_oxide / DAP_P_RATIO) * field_area_ha
    dap_bags = dap_kg / BAG_WEIGHT_KG

    # 4. Multi-Nutrient Interaction: Deduct 18% N provided by DAP
    n_supplied_by_dap = (dap_kg * DAP_N_RATIO) / field_area_ha
    net_n_deficit = max(0.0, def_n - n_supplied_by_dap)

    # 5. Calculate Net Urea required (elemental - urea has no oxide form)
    urea_kg = (net_n_deficit / UREA_N_RATIO) * field_area_ha
    urea_bags = urea_kg / BAG_WEIGHT_KG

    # 6. Calculate MOP required (based on Potassium deficit, oxide terms)
    mop_kg = (def_k_oxide / MOP_K_RATIO) * field_area_ha
    mop_bags = mop_kg / BAG_WEIGHT_KG

    return {
        "urea_bags": round(urea_bags, 1),
        "urea_kg": round(urea_kg, 1),
        "dap_bags": round(dap_bags, 1),
        "dap_kg": round(dap_kg, 1),
        "mop_bags": round(mop_bags, 1),
        "mop_kg": round(mop_kg, 1)
    }


def get_farmer_recommendation(
    n_ppm: float,
    p_ppm: float,
    k_ppm: float,
    field_area_ha: float,
    ph_val: float,
    moisture_val: float,
) -> str:
    """
    Main entry-point for the Telegram bot team.
    Converts raw inputs -> calculates net requirements -> returns formatted string.
    """
    calc = calculate_fertilizer_bags(n_ppm, p_ppm, k_ppm, field_area_ha)
    return generate_telegram_message(
        n_ppm=n_ppm,
        p_ppm=p_ppm,
        k_ppm=k_ppm,
        field_area_ha=field_area_ha,
        result=calc,
        ph_val=ph_val,
        moisture_val=moisture_val
    )


if __name__ == "__main__":
    # Quick sanity check
    sample = calculate_fertilizer_bags(n_ppm=5, p_ppm=3, k_ppm=20, field_area_ha=0.5)
    print(sample)