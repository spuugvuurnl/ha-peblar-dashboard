"""Basis voor de entiteiten van de laadplanner: één apparaat per laadpaal."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import CONF_DEVICE_ID, DOMAIN


class PlannerEntity(Entity):
    """Gemeenschappelijke eigenschappen; naam via vertaling (translation_key)."""

    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry, key: str) -> None:
        self._entry = entry
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Peblar laadplanner",
            manufacturer="spuugvuurnl",
            model="Laadplanner",
            entry_type=DeviceEntryType.SERVICE,
            via_device_id=entry.data[CONF_DEVICE_ID],  # hoort bij de Peblar
        )
        self._peblar_device_id = entry.data[CONF_DEVICE_ID]
