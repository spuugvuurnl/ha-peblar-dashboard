"""Prijs nu rood: thuisladen is dit uur duurder dan de laadpaal in de wijk."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import PriceCoordinator
from .entity import PlannerEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([RedPriceSensor(entry, entry.runtime_data)])


class RedPriceSensor(PlannerEntity, CoordinatorEntity[PriceCoordinator], BinarySensorEntity):
    """Aan als de thuisprijs van dit uur boven het tarief van de laadpaal in de wijk ligt (uit zonder tarief)."""

    def __init__(self, entry: ConfigEntry, coordinator: PriceCoordinator) -> None:
        PlannerEntity.__init__(self, entry, "prijs_rood")
        CoordinatorEntity.__init__(self, coordinator)

    @property
    def is_on(self) -> bool:
        return self.coordinator.is_red(self.coordinator.current())
