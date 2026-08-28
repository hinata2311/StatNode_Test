# StatNode — Project Structure

Reorganized for clarity. Each top-level folder is a **separate, independently-run program** — they only ever talk to each other over HTTP (through the Backend's API), never by importing each other's code directly. The one exception is `Shared/`, a small library both Dashboard and TelegramBot import directly for fertilizer calculations, so they can never disagree with each other.

```
StatNode/
├── Backend/          FastAPI + PostGIS + Kriging - the one source of truth for all data
├── Dashboard/         Streamlit - internal tool for the team/researchers
├── TelegramBot/       Farmer-facing bot, delivers recommendations in Khmer
├── Shared/            Fertilizer recommendation engine - used by BOTH Dashboard and TelegramBot
├── Hardware/          ESP32 + 7-in-1 sensor firmware
└── Docs/              Project status, and the real CARDI/MAFF/IRRI source documents
```

## Why this structure, and what changed from before

**Shared/ is new, and fixes a serious bug.** The Dashboard and Telegram Bot each used to have their own separate fertilizer-quantity calculation. Testing the exact same soil reading through both produced a **4x difference in recommended fertilizer bags** — the bot said 1.0 Urea bags, the dashboard said 4.3, for identical input. Both now import and call the exact same functions in `Shared/recommendation_engine.py`, so this kind of drift can no longer happen silently.

**Backend/kriging.py is also new.** Previously, the Kriging math was duplicated across two different endpoints in `main.py` (`/heatmap` and `/heatmap/image`) — which meant a confidence-calculation bug found and fixed in one copy was still silently present in the other. It's now one shared module both endpoints call, so a fix here fixes it everywhere.

**~220 lines of dead, commented-out code were removed from `main.py`.** If you ever need to see that old code for reference, it's preserved in version history — it no longer needs to live in the working file.

**A real schema bug was fixed.** `farmer_links` was missing the `field_area_ha` column that `main.py` actually queries — this would have caused a real crash the first time `/recommendations/{id}` was called against a fresh database. Fixed in `schema.sql`.

## How to run each piece

### 1. Backend (start this first — everything else depends on it)
```bash
cd Backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # then fill in your real Supabase DATABASE_URL
uvicorn main:app --reload --host 0.0.0.0
```

### 2. Dashboard (separate venv — do not install into Backend's venv)
```bash
cd Dashboard
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Note: `app.py` imports from `../Shared/` — run this from inside the `Dashboard/` folder as shown, with `Shared/` present as a sibling folder (already the case in this zip).

### 3. Telegram Bot (also separate venv)
```bash
cd TelegramBot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # then fill in your real bot token from BotFather
python3 bot.py
```
Also imports from `../Shared/` — same requirement as the Dashboard above.

### 4. Hardware
Open `Hardware/statnode_firmware.ino` in the Arduino IDE. Update the WiFi credentials and `BACKEND_URL` (your computer's real local IP, from `ipconfig getifaddr en0`) before uploading.

`Hardware/esp32_connectivity_test.ino` is a minimal sketch with no sensor dependency — useful for testing the WiFi/backend connection in isolation if the full firmware isn't behaving as expected.

## Known open items (see Docs/StatNode_Project_Status.pdf for full detail)

- The Backend currently only runs locally — real deployment needs actual cloud hosting (Render, Railway, Fly.io, etc.), not just a laptop
- Real field testing with actual farmers hasn't happened yet — everything has been tested with simulated data
- The fertilizer calculator (`Shared/recommendation_engine.py`) is rice-specific, sourced from CARDI (2019) Prateah Lang soil group standards — expanding to other crops or soil groups needs additional sourced data, not invented numbers
- Two different real CARDI-sourced documents now exist in `Docs/` with slightly different lime application rates (1-2 t/ha vs 1-3 t/ha) — `Shared/messages.py` currently uses the 1-2 t/ha figure; worth confirming with your team which source should be treated as authoritative going forward
