"""
StatNode - Per-plot QR code generator
----------------------------------------
Generates one QR code per plot, encoding that plot's GPS location into a
Telegram deep-link. Scanning it opens the bot with /start already carrying
the plot's location, which the bot uses to show the confirmation + map
flow before permanently linking the farmer to that plot.

Why coordinates are encoded this way (not as plain "11.5564,104.9282"):
Telegram's start parameter only allows letters, digits, underscore, and
hyphen - no dots or commas. So each coordinate's decimal point is replaced
with 'p', and lat/lng are joined with an underscore:
    11.5564, 104.9282  ->  loc_11p5564_104p9282
This is reversible - see decode_start_param() below, which the bot uses
to read it back.

Usage:
    pip install qrcode --break-system-packages
    python3 generate_qr.py
"""

import qrcode

BOT_USERNAME = "statnode_soil_bot"  # change to your real bot's username


def encode_start_param(lat: float, lng: float) -> str:
    """Turns a GPS location into a Telegram-safe deep-link parameter."""
    lat_str = f"{lat:.4f}".replace(".", "p")
    lng_str = f"{lng:.4f}".replace(".", "p")
    return f"loc_{lat_str}_{lng_str}"


def decode_start_param(param: str):
    """Reverses encode_start_param() - returns (lat, lng) or None if the
    parameter isn't a location-encoded one (e.g. a plain /start with no
    QR scan, or a malformed/tampered link).
    """
    if not param.startswith("loc_"):
        return None
    try:
        _, lat_str, lng_str = param.split("_")
        lat = float(lat_str.replace("p", "."))
        lng = float(lng_str.replace("p", "."))
        return lat, lng
    except (ValueError, IndexError):
        return None


def generate_qr_for_plot(plot_name: str, lat: float, lng: float):
    start_param = encode_start_param(lat, lng)
    url = f"https://t.me/{BOT_USERNAME}?start={start_param}"

    img = qrcode.make(url)
    filename = f"qr_{plot_name}.png"
    img.save(filename)

    print(f"{plot_name}: {lat}, {lng}")
    print(f"  -> {url}")
    print(f"  -> saved {filename}")
    return url


if __name__ == "__main__":
    # Replace with your team's real plot locations before printing for the field
    plots = [
        ("plot_17", 11.5564, 104.9282),
        ("plot_18", 11.6000, 104.9700),
    ]

    for name, lat, lng in plots:
        generate_qr_for_plot(name, lat, lng)
