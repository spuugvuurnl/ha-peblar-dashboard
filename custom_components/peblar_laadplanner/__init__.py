"""Peblar laadplanner: laadmodi en planning op dynamische stroomprijzen voor een Peblar-laadpaal."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .const import CONF_CONTROL, CONF_DEVICE_ID, CONF_PRICE_SOURCE, DOMAIN, LOGGER
from .helpers import device_name, peblar_entities


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Start de laadplanner (stap 1: alleen controles; logica en entiteiten volgen)."""
    _check_requirements(hass, entry)
    LOGGER.info(
        "Laadplanner gestart voor %s in %s",
        device_name(hass, entry.data[CONF_DEVICE_ID]) or entry.data[CONF_DEVICE_ID],
        "aanstuurmodus" if entry.options.get(CONF_CONTROL) else "meekijkmodus",
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Stop de laadplanner."""
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Ruim meldingen onder Reparaties op als de laadplanner wordt verwijderd."""
    for issue in ("peblar_missing", "price_source_missing"):
        ir.async_delete_issue(hass, DOMAIN, f"{issue}_{entry.entry_id}")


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
