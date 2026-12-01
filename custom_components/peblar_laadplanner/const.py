"""Constanten voor Peblar laadplanner."""

from __future__ import annotations

import logging
from typing import Final

DOMAIN: Final = "peblar_laadplanner"
LOGGER = logging.getLogger(__package__)

# Config entry data / options
CONF_DEVICE_ID: Final = "device_id"
CONF_PRICE_SOURCE: Final = "prijsbron"  # "<provider>:<config_entry_id>", bv. "energyzero:01ABC..."
CONF_POLE_TARIFF: Final = "tarief_wijk_laadpaal"
CONF_ERE: Final = "ere_vergoeding"
CONF_SURCHARGE: Final = "opslag_leverancier"  # alleen in formulieren; opgeslagen als profielen
CONF_SURCHARGE_PROFILES: Final = "opslag_profielen"  # [{"vanaf": "YYYY-MM-DD", "opslag": 0.018}]
CONF_NOTIFY: Final = "meldingen_naar"  # ["mobile_app_telefoon_jan", ...]
CONF_CONTROL: Final = "aansturen"  # False = meekijkmodus: berekenen en loggen, laadpaal niet schakelen

# Formuliersecties
SECTION_CHARGER: Final = "laadpaal"
SECTION_PRICES: Final = "prijzen"
SECTION_NOTIFY: Final = "meldingen"
SECTION_CONTROL: Final = "aansturing"

# Prijsbronnen (uitbreidbaar: elke bron levert uurprijzen)
PROVIDER_ENERGYZERO: Final = "energyzero"
PRICE_PROVIDERS: Final = (PROVIDER_ENERGYZERO,)

# Peblar-entiteiten, taalonafhankelijk te vinden via unique_id "<entry.unique_id>_<sleutel>"
PEBLAR_KEYS: Final = {
    "status": ("sensor", "cp_state"),
    "vermogen": ("sensor", "power_total"),
    "sessie_energie": ("sensor", "energy_session"),
    "laden": ("switch", "charge"),
    "slim_laden": ("select", "smart_charging"),
}

TARIFF_MAX: Final = 1.5
