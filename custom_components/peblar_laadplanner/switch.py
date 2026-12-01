"""Altijd laden: in Direct ook laden als thuisladen duurder is dan de laadpaal in de wijk."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .entity import PlannerEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([AlwaysChargeSwitch(entry)])


class AlwaysChargeSwitch(PlannerEntity, SwitchEntity, RestoreEntity):
    """Override van de prijspauze in Direct. Gaat uit bij elke keuze voor Direct (volgt in de laadlogica)."""

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "altijd_laden")
        self._attr_is_on = False

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if last := await self.async_get_last_state():
            self._attr_is_on = last.state == STATE_ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._attr_is_on = False
        self.async_write_ha_state()
