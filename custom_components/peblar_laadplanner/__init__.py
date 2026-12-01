"""Peblar laadplanner: laadmodi en planning op dynamische stroomprijzen voor een Peblar-laadpaal."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_change
from homeassistant.loader import async_get_integration

from .const import CONF_CONTROL, CONF_DEVICE_ID, CONF_PRICE_SOURCE, DOMAIN, LOGGER
from .controller import Controller
from .coordinator import PriceCoordinator
from .dashboard import async_register_dashboard, async_remove_dashboard
from .helpers import device_name, peblar_entities

PLATFORMS = [Platform.BINARY_SENSOR, Platform.NUMBER, Platform.SELECT, Platform.SENSOR, Platform.SWITCH, Platform.TEXT]
CARD_URL = f"/{DOMAIN}/peblar-laadplanner-card.js"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Start de laadplanner: prijzen, entiteiten en kaart (laadlogica volgt in een volgende stap)."""
    _check_requirements(hass, entry)
    await _register_card(hass)
    # Dashboard 'Peblar' in de zijbalk; bij meerdere laadplanners levert de eerste het dashboard.
    if async_register_dashboard(hass):
        hass.data[f"{DOMAIN}_dashboard"] = entry.entry_id

    coordinator = PriceCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    coordinator.controller = Controller(hass, entry, coordinator)
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await coordinator.controller.async_start()
    entry.async_on_unload(coordinator.controller.async_stop)
    async_dispatcher_send(hass, f"{DOMAIN}_{entry.entry_id}_klaar")

    @callback
    def _new_hour(now: datetime) -> None:
        # Op het hele uur verandert de huidige prijs; entiteiten bijwerken zonder opnieuw op te halen.
        coordinator.async_update_listeners()

    entry.async_on_unload(async_track_time_change(hass, _new_hour, minute=0, second=1))
    LOGGER.info(
        "Laadplanner gestart voor %s in %s",
        device_name(hass, entry.data[CONF_DEVICE_ID]) or entry.data[CONF_DEVICE_ID],
        "aanstuurmodus" if entry.options.get(CONF_CONTROL) else "meekijkmodus",
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Stop de laadplanner."""
    if hass.data.get(f"{DOMAIN}_dashboard") == entry.entry_id:
        async_remove_dashboard(hass)
        hass.data.pop(f"{DOMAIN}_dashboard")
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Ruim meldingen onder Reparaties op als de laadplanner wordt verwijderd."""
    for issue in ("peblar_missing", "price_source_missing"):
        ir.async_delete_issue(hass, DOMAIN, f"{issue}_{entry.entry_id}")


async def _register_card(hass: HomeAssistant) -> None:
    """Lever de kaart mee en laad hem automatisch in de frontend (één keer per HA-start)."""
    if hass.data.get(f"{DOMAIN}_card"):
        return
    hass.data[f"{DOMAIN}_card"] = True
    version = (await async_get_integration(hass, DOMAIN)).version
    path = Path(__file__).parent / "www" / "peblar-laadplanner-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(path), cache_headers=False)])
    add_extra_js_url(hass, f"{CARD_URL}?v={version}")


def _check_requirements(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Toon onder Instellingen > Reparaties wat ontbreekt; ruim op wat weer in orde is."""
    name = entry.title
    peblar_ok = bool(peblar_entities(hass, entry.data[CONF_DEVICE_ID]).get("laden"))
    _issue(hass, entry, "peblar_missing", not peblar_ok, {"naam": name})

    provider, _, source_id = entry.options.get(CONF_PRICE_SOURCE, "").partition(":")
    source = hass.config_entries.async_get_entry(source_id)
    # Alleen bestaan controleren: tijdens het opstarten kan de bron nog aan het laden zijn.
    source_ok = source is not None and source.domain == provider
    _issue(hass, entry, "price_source_missing", not source_ok, {"naam": name, "bron": provider or "?"})


def _issue(hass: HomeAssistant, entry: ConfigEntry, key: str, active: bool, placeholders: dict[str, str]) -> None:
    issue_id = f"{key}_{entry.entry_id}"
    if active:
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=key,
            translation_placeholders=placeholders,
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, issue_id)
