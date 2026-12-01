"""Hulpfuncties: Peblar-entiteiten, prijsbronnen, telefoons en opslagprofielen vinden."""

from __future__ import annotations

from datetime import date

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.selector import SelectOptionDict
from homeassistant.util import dt as dt_util, slugify

from .const import PEBLAR_KEYS, PRICE_PROVIDERS


def peblar_entities(hass: HomeAssistant, device_id: str) -> dict[str, str]:
    """Geef {rol: entity_id} voor de Peblar met dit device-id (taalonafhankelijk via unique_id)."""
    registry = er.async_get(hass)
    entries = [e for e in er.async_entries_for_device(registry, device_id) if e.platform == "peblar"]
    found: dict[str, str] = {}
    for role, (domain, key) in PEBLAR_KEYS.items():
        for entry in entries:
            if entry.domain == domain and entry.unique_id.endswith(f"_{key}"):
                found[role] = entry.entity_id
                break
    return found


def device_name(hass: HomeAssistant, device_id: str) -> str | None:
    """Naam van een apparaat zoals de gebruiker hem ziet."""
    device = dr.async_get(hass).async_get(device_id)
    return (device.name_by_user or device.name) if device else None


def peblar_entries(hass: HomeAssistant) -> list[ConfigEntry]:
    """Geladen Peblar-integraties."""
    return [e for e in hass.config_entries.async_entries("peblar") if e.state is ConfigEntryState.LOADED]


def price_source_options(hass: HomeAssistant) -> list[SelectOptionDict]:
    """Beschikbare prijsbronnen als keuzelijst: waarde '<provider>:<config_entry_id>'."""
    options: list[SelectOptionDict] = []
    for provider in PRICE_PROVIDERS:
        for entry in hass.config_entries.async_entries(provider):
            if entry.state is ConfigEntryState.LOADED:
                options.append(SelectOptionDict(value=f"{provider}:{entry.entry_id}", label=entry.title))
    return options


def phone_options(hass: HomeAssistant) -> list[SelectOptionDict]:
    """Telefoons met de Home Assistant-app als keuzelijst: waarde = notify-dienst zonder 'notify.'."""
    services = hass.services.async_services_for_domain("notify")
    options: list[SelectOptionDict] = []
    for entry in hass.config_entries.async_entries("mobile_app"):
        service = f"mobile_app_{slugify(entry.data.get('device_name') or entry.title)}"
        if service in services:
            options.append(SelectOptionDict(value=service, label=entry.title))
    known = {o["value"] for o in options}
    # Diensten die niet aan een app-registratie te koppelen zijn toch tonen, met technische naam.
    for service in sorted(services):
        if service.startswith("mobile_app_") and service not in known:
            options.append(SelectOptionDict(value=service, label=service))
    return sorted(options, key=lambda o: o["label"].lower())


def active_surcharge(profiles: list[dict], on: date | None = None) -> float:
    """Opslag die op een datum geldt (laatste profiel met 'vanaf' <= datum)."""
    day = (on or dt_util.now().date()).isoformat()
    value = 0.0
    for profile in sorted(profiles, key=lambda p: p["vanaf"]):
        if profile["vanaf"] <= day:
            value = float(profile["opslag"])
    return value


def with_surcharge(profiles: list[dict], value: float) -> list[dict]:
    """Voeg een opslag toe die vanaf vandaag geldt; eerdere profielen blijven staan."""
    if profiles and abs(active_surcharge(profiles) - value) < 1e-9:
        return profiles
    today = dt_util.now().date().isoformat()
    kept = [p for p in profiles if p["vanaf"] < today]
    return [*kept, {"vanaf": today, "opslag": round(value, 4)}]
