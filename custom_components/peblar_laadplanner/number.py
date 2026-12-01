"""Tarieven als getalentiteiten; de waarden staan in de instellingen van de integratie (één bron)."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_ERE, CONF_POLE_TARIFF, CONF_SURCHARGE_PROFILES, TARIFF_MAX
from .coordinator import PriceCoordinator
from .entity import PlannerEntity
from .helpers import active_surcharge, with_surcharge


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    coordinator: PriceCoordinator = entry.runtime_data
    add([TariffNumber(entry, coordinator, key) for key in ("tarief_laadpaal", "ere", "opslag")])


class TariffNumber(PlannerEntity, NumberEntity):
    """Tarief laadpaal in de wijk (0 = vergelijking uit), ERE-vergoeding of leveranciersopslag in €/kWh."""

    _attr_native_min_value = 0
    _attr_native_max_value = TARIFF_MAX
    _attr_native_step = 0.001
    _attr_native_unit_of_measurement = "€/kWh"
    _attr_mode = NumberMode.BOX

    def __init__(self, entry: ConfigEntry, coordinator: PriceCoordinator, key: str) -> None:
        super().__init__(entry, key)
        self._coordinator = coordinator
        self._key = key

    @property
    def native_value(self) -> float:
        options = self._entry.options
        if self._key == "tarief_laadpaal":
            return float(options.get(CONF_POLE_TARIFF) or 0)
        if self._key == "ere":
            return float(options.get(CONF_ERE) or 0)
        return active_surcharge(options.get(CONF_SURCHARGE_PROFILES, []))

    async def async_set_native_value(self, value: float) -> None:
        options = dict(self._entry.options)
        if self._key == "tarief_laadpaal":
            options[CONF_POLE_TARIFF] = value or None
        elif self._key == "ere":
            options[CONF_ERE] = value
        else:
            options[CONF_SURCHARGE_PROFILES] = with_surcharge(options.get(CONF_SURCHARGE_PROFILES, []), value)
        self.hass.config_entries.async_update_entry(self._entry, options=options)
        self._coordinator.recalculate()
        self.async_write_ha_state()
