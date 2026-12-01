"""Wizard (config flow) en Configureren (options flow) voor Peblar laadplanner."""

from __future__ import annotations

from typing import Any

import probatio

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.selector import (
    BooleanSelector,
    DeviceSelector,
    DeviceSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
)

from .const import (
    CONF_CONTROL,
    CONF_DEVICE_ID,
    CONF_ERE,
    CONF_NOTIFY,
    CONF_POLE_TARIFF,
    CONF_PRICE_SOURCE,
    CONF_SURCHARGE,
    CONF_SURCHARGE_PROFILES,
    DOMAIN,
    SECTION_CHARGER,
    SECTION_CONTROL,
    SECTION_NOTIFY,
    SECTION_PRICES,
    TARIFF_MAX,
)
from .helpers import (
    active_surcharge,
    device_name,
    peblar_entities,
    peblar_entries,
    phone_options,
    price_source_options,
    with_surcharge,
)


def _required(key: str, default: Any) -> probatio.Required:
    """Verplicht veld; alleen een standaardwaarde als die er is."""
    return probatio.Required(key) if default is None else probatio.Required(key, default=default)


def _tariff(prices: dict[str, Any]) -> float | None:
    """Tarief wijk laadpaal, of None als het niet (of als 0) is ingevuld."""
    value = prices.get(CONF_POLE_TARIFF)
    return value if value else None


def _euro(min_value: float = 0.0) -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(
            min=min_value, max=TARIFF_MAX, step=0.001, unit_of_measurement="€/kWh", mode=NumberSelectorMode.BOX
        )
    )


def _prices_schema(hass: HomeAssistant, defaults: dict[str, Any]) -> probatio.Schema:
    sources = price_source_options(hass)
    return probatio.Schema(
        {
            _required(
                CONF_PRICE_SOURCE, defaults.get(CONF_PRICE_SOURCE, sources[0]["value"] if sources else None)
            ): SelectSelector(SelectSelectorConfig(options=sources)),
            # Optioneel: zonder tarief geen vergelijking met de wijk laadpaal (geen rode uren, geen prijspauze).
            probatio.Optional(CONF_POLE_TARIFF): _euro(),
            probatio.Required(CONF_ERE, default=defaults.get(CONF_ERE, 0.0)): _euro(),
            probatio.Required(CONF_SURCHARGE, default=defaults.get(CONF_SURCHARGE, 0.0)): _euro(),
        }
    )


def _notify_schema(hass: HomeAssistant, chosen: list[str]) -> probatio.Schema:
    return probatio.Schema(
        {
            probatio.Optional(CONF_NOTIFY, default=chosen): SelectSelector(
                SelectSelectorConfig(options=phone_options(hass), multiple=True)
            ),
        }
    )


class PeblarLaadplannerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Wizard: (1) laadpaal en prijzen, (2) meldingen."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._options: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> PeblarLaadplannerOptionsFlow:
        return PeblarLaadplannerOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Scherm 1: welke laadpaal, prijsbron en tarieven."""
        # Vereisten vooraf: zonder Peblar of prijsbron heeft de wizard geen zin.
        if not peblar_entries(self.hass):
            return self.async_abort(reason="no_peblar")
        if not price_source_options(self.hass):
            return self.async_abort(reason="no_price_source")

        errors: dict[str, str] = {}
        if user_input is not None:
            charger = user_input[SECTION_CHARGER]
            prices = user_input[SECTION_PRICES]
            device_id = charger[CONF_DEVICE_ID]
            if not peblar_entities(self.hass, device_id).get("laden"):
                errors["base"] = "peblar_entities_missing"
            else:
                await self.async_set_unique_id(device_id)
                self._abort_if_unique_id_configured()
                self._data = {CONF_DEVICE_ID: device_id}
                self._options = {
                    CONF_PRICE_SOURCE: prices[CONF_PRICE_SOURCE],
                    CONF_POLE_TARIFF: _tariff(prices),
                    CONF_ERE: prices[CONF_ERE],
                    CONF_SURCHARGE_PROFILES: with_surcharge([], prices[CONF_SURCHARGE]),
                    CONF_CONTROL: False,  # altijd starten in meekijkmodus
                }
                return await self.async_step_meldingen()

        # Eén Peblar? Dan staat die alvast geselecteerd.
        devices = [
            device
            for entry in peblar_entries(self.hass)
            for device in dr.async_entries_for_config_entry(dr.async_get(self.hass), entry.entry_id)
        ]
        default_device = devices[0].id if len(devices) == 1 else None

        schema = probatio.Schema(
            {
                probatio.Required(SECTION_CHARGER): section(
                    probatio.Schema(
                        {
                            _required(CONF_DEVICE_ID, default_device): DeviceSelector(
                                DeviceSelectorConfig(integration="peblar")
                            ),
                        }
                    )
                ),
                probatio.Required(SECTION_PRICES): section(_prices_schema(self.hass, {})),
            }
        )
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_meldingen(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Scherm 2: welke telefoons meldingen krijgen."""
        if user_input is not None:
            self._options[CONF_NOTIFY] = user_input.get(CONF_NOTIFY, [])
            name = device_name(self.hass, self._data[CONF_DEVICE_ID]) or "Peblar"
            return self.async_create_entry(title=f"Laadplanner {name}", data=self._data, options=self._options)
        return self.async_show_form(
            step_id="meldingen",
            data_schema=_notify_schema(self.hass, []),
            description_placeholders={"telefoons": str(len(phone_options(self.hass)))},
        )


class PeblarLaadplannerOptionsFlow(OptionsFlowWithReload):
    """Configureren: dezelfde instellingen als de wizard, plus aansturen aan/uit."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        options = dict(self.config_entry.options)
        if user_input is not None:
            prices = user_input[SECTION_PRICES]
            return self.async_create_entry(
                data={
                    **options,
                    CONF_PRICE_SOURCE: prices[CONF_PRICE_SOURCE],
                    CONF_POLE_TARIFF: _tariff(prices),
                    CONF_ERE: prices[CONF_ERE],
                    CONF_SURCHARGE_PROFILES: with_surcharge(
                        options.get(CONF_SURCHARGE_PROFILES, []), prices[CONF_SURCHARGE]
                    ),
                    CONF_NOTIFY: user_input[SECTION_NOTIFY].get(CONF_NOTIFY, []),
                    CONF_CONTROL: user_input[SECTION_CONTROL][CONF_CONTROL],
                }
            )

        current = {
            **options,
            CONF_SURCHARGE: active_surcharge(options.get(CONF_SURCHARGE_PROFILES, [])),
        }
        schema = probatio.Schema(
            {
                probatio.Required(SECTION_PRICES): section(_prices_schema(self.hass, current)),
                probatio.Required(SECTION_NOTIFY): section(_notify_schema(self.hass, options.get(CONF_NOTIFY, []))),
                probatio.Required(SECTION_CONTROL): section(
                    probatio.Schema(
                        {probatio.Required(CONF_CONTROL, default=options.get(CONF_CONTROL, False)): BooleanSelector()}
                    ),
                    {"collapsed": True},
                ),
            }
        )
        # Huidig tarief als voorgestelde waarde, zodat het veld ook weer leeggemaakt kan worden.
        schema = self.add_suggested_values_to_schema(
            schema, {SECTION_PRICES: {CONF_POLE_TARIFF: options.get(CONF_POLE_TARIFF)}}
        )
        return self.async_show_form(step_id="init", data_schema=schema)
