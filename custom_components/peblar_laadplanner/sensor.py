"""Stroomprijs thuis: de thuisprijs van dit uur, met alle uurprijzen als attribuut."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PriceCoordinator
from .entity import PlannerEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([HomePriceSensor(entry, entry.runtime_data), DecisionSensor(entry, entry.runtime_data)])


class HomePriceSensor(PlannerEntity, CoordinatorEntity[PriceCoordinator], SensorEntity):
    """Thuisprijs (all-in + leveranciersopslag − ERE) van het huidige uur."""

    _attr_native_unit_of_measurement = "€/kWh"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 3

    def __init__(self, entry: ConfigEntry, coordinator: PriceCoordinator) -> None:
        PlannerEntity.__init__(self, entry, "stroomprijs_thuis")
        CoordinatorEntity.__init__(self, coordinator)

    @property
    def native_value(self) -> float | None:
        hour = self.coordinator.current()
        return round(hour.thuis, 4) if hour else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "tarief_laadpaal": self.coordinator.pole_tariff(),
            "uren": [
                {"start": h.start.isoformat(), "thuis": round(h.thuis, 4), "all_in": round(h.all_in, 4)}
                for h in self.coordinator.data or []
            ],
        }


class DecisionSensor(PlannerEntity, SensorEntity):
    """Laatste beslissing van de laadlogica (in meekijkmodus: wat hij zou doen), met een kort logboek."""

    def __init__(self, entry: ConfigEntry, coordinator: PriceCoordinator) -> None:
        super().__init__(entry, "beslissing")
        self._controller = coordinator.controller

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(self.hass, f"{DOMAIN}_{self._entry.entry_id}_beslissing", self.async_write_ha_state)
        )

    @property
    def native_value(self) -> str:
        return self._controller.decision[:255]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "aansturen": self._controller.control,
            "prijspauze": self._controller.price_paused,
            "logboek": list(reversed(self._controller.log)),
        }
