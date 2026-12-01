"""Dashboard 'Peblar' dat de integratie zelf levert (zoals HA een YAML-dashboard registreert).

De inhoud komt uit de integratie en groeit dus mee bij een update. Het dashboard is niet te bewerken
in de UI; wie het wil aanpassen, kan de kaart 'peblar-laadplanner-card' op een eigen dashboard zetten.
Er is één dashboard; de kaart toont de eerste laadplanner.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components import frontend
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.components.lovelace.dashboard import LovelaceConfig
from homeassistant.core import HomeAssistant
from homeassistant.helpers.json import json_bytes, json_fragment

from .const import LOGGER

URL_PATH = "peblar-laadplanner"


def _config(language: str) -> dict[str, Any]:
    nl = language.startswith("nl")
    card = lambda part: {"type": "custom:peblar-laadplanner-card", "onderdeel": part, "grid_options": {"columns": "full"}}  # noqa: E731
    view = lambda title, path, icon, cards: {  # noqa: E731
        "title": title, "path": path, "icon": icon, "type": "sections", "max_columns": 1,
        "sections": [{"type": "grid", "cards": cards}],
    }
    return {
        "title": "Peblar",
        "views": [
            view("Peblar", "peblar", "mdi:ev-station", [card("status"), card("prijzen")]),
            view("Instellingen" if nl else "Settings", "instellingen", "mdi:cog-outline", [card("instellingen")]),
        ],
    }


class PlannerDashboard(LovelaceConfig):
    """Alleen-lezen dashboardconfiguratie, door de integratie gegenereerd."""

    @property
    def mode(self) -> str:
        return "yaml"  # in de UI niet te bewerken, net als een YAML-dashboard

    async def async_get_info(self) -> dict[str, Any]:
        return {"mode": self.mode, "views": 2}

    async def async_load(self, force: bool) -> dict[str, Any]:
        return _config(self.hass.config.language)

    async def async_json(self, force: bool) -> json_fragment:
        return json_fragment(json_bytes(_config(self.hass.config.language)))


def async_register_dashboard(hass: HomeAssistant) -> bool:
    """Zet 'Peblar' in de zijbalk. False als het adres al in gebruik is (bijv. een eigen dashboard)."""
    lovelace = hass.data.get(LOVELACE_DATA)
    if lovelace is None:
        return False
    if URL_PATH in lovelace.dashboards:
        LOGGER.warning("Dashboard /%s bestaat al; het dashboard van de laadplanner wordt niet toegevoegd", URL_PATH)
        return False
    lovelace.dashboards[URL_PATH] = PlannerDashboard(hass, URL_PATH, {"mode": "yaml", "title": "Peblar"})
    try:
        frontend.async_register_built_in_panel(
            hass, "lovelace", sidebar_title="Peblar", sidebar_icon="mdi:ev-station",
            frontend_url_path=URL_PATH, config={"mode": "yaml"}, require_admin=False,
        )
    except ValueError as err:
        lovelace.dashboards.pop(URL_PATH, None)
        LOGGER.warning("Dashboard van de laadplanner niet toegevoegd: %s", err)
        return False
    return True


def async_remove_dashboard(hass: HomeAssistant) -> None:
    """Haal het dashboard weg (bij verwijderen of herladen van de laadplanner)."""
    lovelace = hass.data.get(LOVELACE_DATA)
    if lovelace and isinstance(lovelace.dashboards.get(URL_PATH), PlannerDashboard):
        lovelace.dashboards.pop(URL_PATH)
        frontend.async_remove_panel(hass, URL_PATH, warn_if_unknown=False)
