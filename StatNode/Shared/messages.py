from .thresholds import classify

def generate_telegram_message(
    n_ppm: float, 
    p_ppm: float, 
    k_ppm: float, 
    field_area_ha: float, 
    result: dict, 
    ph_val: float,
    moisture_val: float,
) -> str:
    """
    បង្កើតសារអនុសាសន៍ប្រើប្រាស់ជី និងថែទាំដីជាភាសាខ្មែរកសិកម្មសាមញ្ញ
    សម្រាប់ផ្ញើជូនកសិករតាម Telegram Bot

    Sourcing notes:
    - N:P2O5:K2O target ratio (45:23:30, Prateah Lang, rainfed) is
      directly from CARDI (2019).
    - The 3-stage N split (basal/tillering/panicle) reflects a widely
      used pattern in rice agronomy research; exact percentages vary
      by study (commonly seen splits include 25/25/50, 50/25/25, and
      33/33/33) - 30/40/30 here is a reasonable choice within that
      established range, not a single-source figure.
    - Lime rate (1-2 t/ha) sits within the standard range cited for
      correcting moderate soil acidity; the exact rate in practice
      depends on soil buffering capacity/texture, which the current
      sensor does not measure - this is a simplification, not a
      precise per-plot calculation.
    - Excess-N (lodging, disease risk) and excess-P (zinc deficiency)
      advisories reflect well-documented rice agronomy findings.
    """
    # 1. Classify Soil Indicators
    n_status = classify("N", n_ppm)
    p_status = classify("P", p_ppm)
    k_status = classify("K", k_ppm)
    ph_status = classify("ph", ph_val)
    moisture_status = classify("moisture", moisture_val)

    # Clean Status Formatting (កែសម្រួលពាក្យបង្ហាញស្ថានភាព)
    status_map = {
        "low": "🔴 <b>ខ្វះ (ទាប)</b>", 
        "medium": "🟢 <b>ល្មម (សមស្រប)</b>", 
        "high": "🟡 <b>លើស (ខ្ពស់)</b>"
    }

    # 1b. Excess-nutrient advisory (high N/P/K carries real agronomic
    # risk, not just "no fertilizer needed" - this makes that risk visible
    # instead of leaving the farmer with only a silent "high" badge).
    excess_notes = []
    if n_status == "high":
        excess_notes.append(
            "⚠️ <b>អាសូតលើសកម្រិត៖</b> ប្រុងប្រយ័ត្នដើមស្រូវអាចដួល (Lodging) "
            "និងងាយប្រឈមនឹងជំងឺផាតកឺ (Blast) ឬសត្វល្អិត។ សូមកុំបន្ថែមជីអាសូតទៀត។"
        )
    if p_status == "high":
        excess_notes.append(
            "⚠️ <b>ផូស្វ័រលើសកម្រិត៖</b> អាចបណ្ដាលឲ្យខ្វះជាតិស័ង្កសី (Zinc) ។ "
            "សូមតាមដានលក្ខណៈស្លឹកស្រូវប្រសិនបើមានស្លាកសញ្ញាមិនប្រក្រតី។"
        )
    excess_advisory = "\n".join(f"• {note}" for note in excess_notes)

    # 2. Urea Display Logic
    if result['urea_bags'] == 0 and result['dap_bags'] > 0:
        urea_line = "• <b>ជីអ៊ុយរ៉េ (Urea 46-0-0):</b> <code>0 បាវ</code> <i>(ជាតិអាសូតទទួលបានពីជី DAP គ្រប់គ្រាន់ហើយ)</i>"
    elif result['urea_bags'] > 0:
        urea_line = f"• <b>ជីអ៊ុយរ៉េ (Urea 46-0-0):</b> <code>{result['urea_bags']} បាវ</code> ({result['urea_kg']} គីឡូក្រាម)"
    else:
        urea_line = "• <b>ជីអ៊ុយរ៉េ (Urea 46-0-0):</b> <code>0 បាវ</code> <i>(ជាតិអាសូតក្នុងដីមានគ្រប់គ្រាន់)</i>"

    # 3. Dynamic pH Advice (អនុសាសន៍ pH បែបបច្ចេកទេស)
    if ph_status == "low":
        ph_advice = "<b>ដីជូរ (អាស៊ីត):</b> គួរបាចកំបោរកសិកម្ម <b>1-2 តោន/ហិកតា</b> នៅពេលភ្ជួររាស់រៀបចំដី ដើម្បីសម្រួល pH ឱ្យស្រូវស្រូបជីបានល្អ។"
    elif ph_status == "high":
        ph_advice = "<b>ដីប្រៃ/បាស:</b> គួរប្រើប្រាស់ជីសរីរាង្គ ឬជីអាម៉ូញ៉ូមស៊ុលហ្វាត (21-0-0) ដើម្បីជួយកាត់បន្ថយកម្រិតបាស។"
    else:
        ph_advice = "<b>កម្រិត pH ល្អ:</b> ដីមាន pH សមស្រប ងាយស្រួលឱ្យឫសស្រូវស្រូបយកជាតិជី។"

    # 4. Dynamic Moisture Advice (អនុសាសន៍សំណើមដី)
    if moisture_status == "low":
        moisture_advice = "<b>ដីស្ងួតពេក:</b> គួរបញ្ចូលទឹកស្រែ <b>3-5 សង់ទីម៉ែត្រ</b> មុនបាចជី ដើម្បីឱ្យជីរលាយ និងជ្រាបចូលដីបានល្អ។"
    elif moisture_status == "high":
        moisture_advice = "<b>ដីជាំទឹកខ្លាំង:</b> គួរបង្ហូរទឹកចេញខ្លះមុនបាចជី ដើម្បីការពារកុំឱ្យជីហូរច្រោះបាត់បង់។"
    else:
        moisture_advice = "<b>សំណើមដីសមស្រប:</b> លក្ខខណ្ឌដីល្អប្រសើរ អាចបាចជីបានភ្លាមៗ។"

    # 5. Dynamic Application Schedule Logic (កាលវិភាគបាចជីតាមដំណាក់កាល)
    has_urea = result['urea_bags'] > 0
    has_dap = result['dap_bags'] > 0
    has_mop = result['mop_bags'] > 0

    if not has_urea and not has_dap and not has_mop:
        # Soil already has sufficient N, P, and K - no fertilizer needed at all
        schedule = (
            "🟢 <b>ដីរបស់អ្នកមានសារធាតុចិញ្ចឹមគ្រប់គ្រាន់រួចហើយ!</b>\n"
            "   <i>👉 មិនចាំបាច់បាចជីបន្ថែមទេ ក្នុងវដ្តដាំដុះនេះ។ សូមថែទាំតាមធម្មតា "
            "ហើយធ្វើតេស្តដីម្តងទៀតនៅវដ្តបន្ទាប់។</i>"
        )
    else:
        # Build each stage line only for fertilizers that are actually needed
        stage1_parts = []
        if has_dap:
            stage1_parts.append("<code>ជី DAP (100%)</code>")
        if has_urea:
            stage1_parts.append("<code>ជី Urea (30%)</code>")
        stage1_line = " + ".join(stage1_parts) if stage1_parts else "<i>មិនបាច់បាចបន្ថែម</i>"

        stage2_line = "<code>ជី Urea (40%)</code>" if has_urea else "<i>មិនបាច់បាចបន្ថែម</i>"

        stage3_parts = []
        if has_urea:
            stage3_parts.append("<code>ជី Urea (30%)</code>")
        if has_mop:
            stage3_parts.append("<code>ជី MOP (100%)</code>")
        stage3_line = " + ".join(stage3_parts) if stage3_parts else "<i>មិនបាច់បាចបន្ថែម</i>"

        schedule = (
            "<b>១. លើកទី១៖ ពេលទ្រាប់បាត ​(មុន ឬពេលស្ទូង/ព្រួស១ថ្ងៃ):</b>\n"
            f"   └ 🌾 {stage1_line}\n"
            "   <i>👉 ជួយដល់ប្រព័ន្ធឫស និងដុះលូតលាស់ដំបូង </i>\n\n"
            "<b>២. លើកទី២៖ ពេលបំប៉នបែកគុម្ព (ក្រោយស្ទូង ឬព្រួស ១០ ដល់ ២០ថ្ងៃ):</b>\n"
            f"   └ 🌾 {stage2_line}\n"
            "   <i>👉 ជួយឱ្យដើមស្រូវលូតលាស់លឿន និងបែកគុម្ពបានល្អ </i>\n\n"
            "<b>៣. លើកទី៣៖ ពេលបំប៉នមុនចេញកួរ:</b>\n"
            f"   └ 🌾 {stage3_line}\n"
            "   <i>👉 ជួយឱ្យកួរធំ គ្រាប់ពេញ ទម្ងន់ធ្ងន់ និងមិនងាយបាក់ដួល</i>"
        )

    # 6b. Application tips only make sense if fertilizer is actually
    # being recommended - showing them when the answer is "0 bags,
    # nothing needed" would be confusing/contradictory.
    if has_urea or has_dap or has_mop:
        application_tips = (
            "📌 <b>បច្ចេកទេសបន្ថែមសំខាន់ៗ៖</b>\n"
            "• រក្សាកម្រិតទឹកក្នុងស្រែត្រឹម <b>3-5 សង់ទីម៉ែត្រ</b> ពេលបាចជី ដើម្បីឱ្យជីរលាយបានល្អ។\n"
            "• ចៀសវាងការបាចជីនៅពេលថ្ងៃក្តៅខ្លាំង ឬពេលមានភ្លៀងធ្លាក់ខ្លាំង ដើម្បីការពារការបាត់បង់ជាតិជី។"
        )
    else:
        application_tips = ""

    # 6c. Total Bags
    total_bags = round(result['urea_bags'] + result['dap_bags'] + result['mop_bags'], 1)

    # 7. Final HTML Message
    message = f"""🌾 <b>[ របាយការណ៍ និងអនុសាសន៍ប្រើប្រាស់ជី | STATNODE ]</b>
─────────────────────────
📍 <b>ព័ត៌មានដីស្រែ៖</b>
• ទំហំដីស្រែ: <code>{field_area_ha} ហិកតា</code>

📊 <b>លទ្ធផលវិភាគជាតិជីក្នុងដី៖</b>
• ជាតិអាសូត (N): {n_ppm} ppm — {status_map[n_status]}
• ជាតិផូស្វ័រ (P): {p_ppm} ppm — {status_map[p_status]}
• ជាតិប៉ូតាសស្យូម (K): {k_ppm} ppm — {status_map[k_status]}
• កម្រិតជូរ/ប្រៃ (pH): <code>{ph_val}</code> 
• សំណើមដី: <code>{moisture_val}%</code>

💡 <b>ការថែទាំដី និងសំណើម៖</b>
• <b>pH៖</b> {ph_advice}
• <b>សំណើម៖</b> {moisture_advice}
{f"{chr(10)}{excess_advisory}{chr(10)}" if excess_advisory else ""}
─────────────────────────
🧪 <b>តម្រូវការជីសរុប៖ {total_bags} បាវ</b>
<i>(បានគណនាដកកាត់ជាតិ N ក្នុងជី DAP រួចរាល់)</i>

{urea_line}
• <b>ជីដេអាប៉េ (DAP 18-46-0):</b> <code>{result['dap_bags']} បាវ</code> ({result['dap_kg']} គីឡូក្រាម)
• <b>ជីប៉ូតាស់ (MOP 0-0-60):</b> <code>{result['mop_bags']} បាវ</code> ({result['mop_kg']} គីឡូក្រាម)

─────────────────────────
📅 <b>ដំណាក់កាលនៃការបាចជី៖</b>
{schedule}

{application_tips}"""

    return message