"""Prijzen ophalen en omrekenen naar de thuisprijs per uur."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import CONF_ERE, CONF_POLE_TARIFF, CONF_PRICE_SOURCE, CONF_SURCHARGE_PROFILES, LOGGER, PROVIDER_ENERGYZERO
from .helpers import active_surcharge

UPDATE_INTERVAL = timedelta(minutes=15)


@dataclass(slots=True)
class Hour:
    """Eén uur met de all-in prijs van de bron en de thuisprijs (na opslag en ERE)."""

    start: datetime
    all_in: float
    thuis: float


class PriceCoordinator(DataUpdateCoordinator[list[Hour]]):
    """Haalt uurprijzen op bij de gekozen prijsbron (vandaag en, zodra bekend, morgen)."""

    config_entry: ConfigEntry
    controller: Any  # Controller; gezet in __init__.py

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, LOGGER, config_entry=entry, name="Peblar laadplanner prijzen", update_interval=UPDATE_INTERVAL)

    async def _async_update_data(self) -> list[Hour]:
        provider, _, source_id = self.config_entry.options[CONF_PRICE_SOURCE].partition(":")
        if provider != PROVIDER_ENERGYZERO:
            raise UpdateFailed(f"Onbekende prijsbron: {provider}")
        today = dt_util.start_of_local_day()
        raw: list[dict[str, Any]] = []
        # Morgen is pas 's middags bekend; lukt 48 uur niet, dan alleen vandaag.
        for end in (today + timedelta(days=2), today + timedelta(days=1)):
            try:
                response = await self.hass.services.async_call(
                    "energyzero",
                    "get_energy_prices",
                    {
                        "config_entry": source_id,
                        "incl_vat": True,
                        "price_type": "all_in",
                        "interval": "hour",
                        "start": today.isoformat(),
                        "end": (end - timedelta(seconds=1)).isoformat(),
                    },
                    blocking=True,
                    return_response=True,
                )
            except HomeAssistantError as err:
                LOGGER.debug("Prijzen tot %s niet beschikbaar: %s", end, err)
                continue
            raw = list((response or {}).get("prices", []))
            if raw:
                break
        if not raw:
            raise UpdateFailed("Geen prijzen ontvangen van EnergyZero")
        return self.hours_from(raw)

    def hours_from(self, raw: list[dict[str, Any]]) -> list[Hour]:
        """Groepeer per uur (werkt ook bij kwartierprijzen) en reken om naar de thuisprijs."""
        options = self.config_entry.options
        ere = float(options.get(CONF_ERE) or 0)
        profiles = options.get(CONF_SURCHARGE_PROFILES, [])
        buckets: dict[datetime, list[float]] = {}
        for item in raw:
            start = dt_util.parse_datetime(str(item.get("start") or item.get("timestamp")))
            price = item.get("price")
            if start is None or not isinstance(price, (int, float)):
                continue
            hour = dt_util.as_local(start).replace(minute=0, second=0, microsecond=0)
            buckets.setdefault(hour, []).append(float(price))
        return [
            Hour(start=hour, all_in=(avg := sum(v) / len(v)), thuis=avg + active_surcharge(profiles, hour.date()) - ere)
            for hour, v in sorted(buckets.items())
        ]

    def recalculate(self) -> None:
        """Na een wijziging van ERE/opslag: thuisprijzen opnieuw berekenen zonder opnieuw op te halen."""
        if self.data:
            raw = [{"start": h.start.isoformat(), "price": h.all_in} for h in self.data]
            self.async_set_updated_data(self.hours_from(raw))

    def current(self) -> Hour | None:
        """Het uur waarin we nu zitten."""
        now = dt_util.now()
        return next((h for h in self.data or [] if h.start <= now < h.start + timedelta(hours=1)), None)

    def pole_tariff(self) -> float | None:
        """Tarief laadpaal in de wijk, of None als de vergelijking uit staat."""
        value = self.config_entry.options.get(CONF_POLE_TARIFF)
        return float(value) if value else None

    def is_red(self, hour: Hour | None) -> bool:
        """Is thuisladen in dit uur duurder dan de laadpaal in de wijk?"""
        tariff = self.pole_tariff()
        return hour is not None and tariff is not None and hour.thuis > tariff
