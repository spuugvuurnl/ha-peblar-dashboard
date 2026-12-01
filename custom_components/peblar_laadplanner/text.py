"""Laadblokken voor modus Gepland: "HH:MM-HH:MM", gescheiden door komma's; over middernacht mag."""

from __future__ import annotations

from homeassistant.components.text import TextEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .entity import PlannerEntity

PATTERN = r"^(\d{2}:\d{2}-\d{2}:\d{2})(,\d{2}:\d{2}-\d{2}:\d{2})*$"
DEFAULT = "23:00-07:00"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([BlocksText(entry)])


class BlocksText(PlannerEntity, TextEntity, RestoreEntity):
    """Tijdblokken waarin Gepland direct laadt."""

    _attr_pattern = PATTERN
    _attr_native_max = 255

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "laadblokken")
        self._attr_native_value = DEFAULT

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) and last.state not in ("unknown", "unavailable", ""):
            self._attr_native_value = last.state

    async def async_set_value(self, value: str) -> None:
        self._attr_native_value = value
        self.async_write_ha_state()
