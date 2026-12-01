"""Modus van de laadplanner: Uit, Direct, Zon of Gepland."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONF_CONTROL, DOMAIN
from .entity import PlannerEntity
from .helpers import peblar_entities

MODES = ["uit", "direct", "zon", "gepland"]

# Eigen entiteiten die de kaart nodig heeft: rol -> (domein, sleutel)
OWN = {
    "modus": ("select", "modus"),
    "altijd_laden": ("switch", "altijd_laden"),
    "laadblokken": ("text", "laadblokken"),
    "tarief_laadpaal": ("number", "tarief_laadpaal"),
    "ere": ("number", "ere"),
    "opslag": ("number", "opslag"),
    "prijs": ("sensor", "stroomprijs_thuis"),
    "rood": ("binary_sensor", "prijs_rood"),
}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([ModeSelect(entry)])


class ModeSelect(PlannerEntity, SelectEntity, RestoreEntity):
    """Laadmodus. De kaart vindt via de attributen alle bijbehorende entiteiten."""

    _attr_options = MODES

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "modus")
        self._attr_current_option = "gepland"

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) and last.state in MODES:
            self._attr_current_option = last.state
        # Als alle entiteiten bestaan, de lijst met entiteit-ID's in de attributen vernieuwen.
        self.async_on_remove(
            async_dispatcher_connect(self.hass, f"{DOMAIN}_{self._entry.entry_id}_klaar", self.async_write_ha_state)
        )

    async def async_select_option(self, option: str) -> None:
        self._attr_current_option = option
        self.async_write_ha_state()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        registry = er.async_get(self.hass)
        own = {
            role: registry.async_get_entity_id(domain, DOMAIN, f"{self._entry.entry_id}_{key}")
            for role, (domain, key) in OWN.items()
        }
        peblar = {f"peblar_{role}": entity_id for role, entity_id in peblar_entities(self.hass, self._peblar_device_id).items()}
        return {"entiteiten": {**own, **peblar}, "aansturen": bool(self._entry.options.get(CONF_CONTROL))}
