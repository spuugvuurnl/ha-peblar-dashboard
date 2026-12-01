"""Laadlogica: bediening per modus, Gepland bij aansluiten, prijspauze in Direct en meldingen.

In meekijkmodus (Configureren > Laadpaal aansturen uit) wordt alles berekend en vastgelegd in de
entiteit 'Beslissing', maar wordt de Peblar niet geschakeld en worden geen meldingen verstuurd.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta
import math
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_CONTROL, CONF_DEVICE_ID, CONF_NOTIFY, DOMAIN, LOGGER
from .coordinator import Hour, PriceCoordinator
from .helpers import peblar_entities

DASHBOARD_URL = "/peblar-laadplanner/peblar"
NO_CAR = ("no_ev_connected", "unknown", "unavailable")
MAX_LOG = 15


def cheapest_blocks(hours: list[Hour], start: datetime, pole: float | None) -> str:
    """Max. twee goedkoopste aaneengesloten blokken in de komende 24 uur, als "HH:MM-HH:MM,HH:MM-HH:MM".

    Een uur telt mee als het bij de goedkoopste 25% hoort en (met tarief) niet duurder is dan de laadpaal.
    Lege string als er niets geschikt is.
    """
    by_start = {h.start: h.thuis for h in hours}
    values = [by_start.get(start + timedelta(hours=i)) for i in range(24)]
    known = sorted(v for v in values if v is not None)
    if not known:
        return ""
    limit = known[math.ceil(len(known) * 0.25) - 1]
    blocks: list[tuple[int, int, float]] = []
    first, total, count = None, 0.0, 0
    for i in range(25):
        v = values[i] if i < 24 else None
        if v is not None and v <= limit and (pole is None or v <= pole) and count < 23:
            first = i if first is None else first
            total, count = total + v, count + 1
        elif first is not None:
            blocks.append((first, i, total / count))
            first, total, count = None, 0.0, 0
    best = sorted(sorted(blocks, key=lambda b: b[2])[:2], key=lambda b: b[0])
    fmt = lambda i: (start + timedelta(hours=i)).strftime("%H:%M")  # noqa: E731
    return ",".join(f"{fmt(a)}-{fmt(z)}" for a, z, _ in best)


def in_blocks(blocks: str, moment: datetime) -> bool:
    """Valt dit moment in een van de blokken (een blok over middernacht mag)?"""
    now = moment.strftime("%H:%M")
    for block in blocks.split(","):
        if block.count("-") != 1:
            continue
        a, z = (part.strip() for part in block.split("-"))
        if (a < z and a <= now < z) or (a > z and (now >= a or now < z)):
            return True
    return False


class Controller:
    """Stuurt de Peblar aan volgens de modus van de laadplanner."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, coordinator: PriceCoordinator) -> None:
        self.hass = hass
        self.entry = entry
        self.coordinator = coordinator
        self._lock = asyncio.Lock()
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.price_paused = False
        self.log: list[dict[str, str]] = []
        self.decision = "Gestart"
        self._unsubs: list[Callable[[], None]] = []

    # ---------- opstarten en luisteren ----------

    @property
    def control(self) -> bool:
        return bool(self.entry.options.get(CONF_CONTROL))

    def own(self, domain: str, key: str) -> str | None:
        return er.async_get(self.hass).async_get_entity_id(domain, DOMAIN, f"{self.entry.entry_id}_{key}")

    @property
    def peblar(self) -> dict[str, str]:
        return peblar_entities(self.hass, self.entry.data[CONF_DEVICE_ID])

    async def async_start(self) -> None:
        if stored := await self._store.async_load():
            self.price_paused = bool(stored.get("prijspauze"))
            self.log = list(stored.get("log", []))[-MAX_LOG:]
            if self.log:
                self.decision = self.log[-1]["beslissing"]
        mode, override, blocks = self.own("select", "modus"), self.own("switch", "altijd_laden"), self.own("text", "laadblokken")
        status = self.peblar.get("status")
        self._unsubs += [
            async_track_state_change_event(self.hass, [e for e in (mode, override, blocks) if e], self._on_own_change),
            async_track_time_change(self.hass, self._on_tick, minute="/15", second=5),
            self.coordinator.async_add_listener(self._on_prices),
        ]
        if status:
            self._unsubs.append(async_track_state_change_event(self.hass, [status], self._on_peblar_status))
        self.hass.async_create_task(self.run("start"))

    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()

    @callback
    def _on_own_change(self, event: Event[EventStateChangedData]) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        if new is None or (old is not None and old.state == new.state):
            return
        previous = old.state if old else None
        if event.data["entity_id"] == self.own("select", "modus"):
            self.hass.async_create_task(self.run("modus", previous_mode=previous))
        else:
            self.hass.async_create_task(self.run("instelling"))

    @callback
    def _on_prices(self) -> None:
        self.hass.async_create_task(self.run("prijzen"))

    @callback
    def _on_tick(self, now: datetime) -> None:
        self.hass.async_create_task(self.run("kwartier"))

    @callback
    def _on_peblar_status(self, event: Event[EventStateChangedData]) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        if old and new and old.state == "no_ev_connected" and new.state in ("suspended", "charging"):
            self.hass.async_create_task(self.on_connect())
        else:
            self.hass.async_create_task(self.run("peblar"))

    # ---------- logica ----------

    def _state(self, entity_id: str | None) -> str | None:
        state = self.hass.states.get(entity_id) if entity_id else None
        return state.state if state else None

    async def run(self, trigger: str, previous_mode: str | None = None) -> None:
        """Eén beoordeling; altijd één tegelijk (zoals mode: queued in de YAML-versie)."""
        async with self._lock:
            await self._evaluate(trigger, previous_mode)

    async def _evaluate(self, trigger: str, previous_mode: str | None) -> None:
        peblar = self.peblar
        mode = self._state(self.own("select", "modus"))
        if not peblar.get("laden") or mode is None:
            return
        actions: list[str] = []

        if trigger == "modus" and previous_mode not in (None, mode):
            # Bij het kiezen van Gepland: de goedkoopste blokken invullen (bestaande blijven als er niets geschikt is).
            if mode == "gepland":
                blocks = cheapest_blocks(self.coordinator.data or [], dt_util.now().replace(minute=0, second=0, microsecond=0), self.coordinator.pole_tariff())
                if blocks:
                    await self._own("text", "set_value", "laadblokken", {"value": blocks})
                    actions.append(f"Laadblokken ingevuld: {blocks.replace(',', ', ')}")
            # Bij het kiezen van Direct staat Altijd laden altijd eerst uit.
            if mode == "direct" and self._state(self.own("switch", "altijd_laden")) == STATE_ON:
                await self._own("switch", "turn_off", "altijd_laden")
                actions.append("Altijd laden uitgezet (nieuwe keuze voor Direct)")

        status = self._state(peblar.get("status"))
        car = status not in NO_CAR

        if mode == "uit":
            # Altijd uitzetten, ook als hij uit lijkt: de status loopt na een schakeling even achter.
            if self._state(peblar["laden"]) != "off":
                actions.append("Laden uit (modus Uit)")
            await self._peblar_switch(False, quiet=True)
            await self._set_paused(False)
            return await self._finish(trigger, actions)

        current = self.coordinator.current()
        override = self._state(self.own("switch", "altijd_laden")) == STATE_ON
        pause = mode == "direct" and self.coordinator.is_red(current) and not override

        # Bewuste wissel vanaf Uit: laden weer aan (andere momenten laten een handmatige pauze met rust).
        if trigger == "modus" and previous_mode == "uit" and not pause:
            await self._peblar_switch(True)
            actions.append("Laden aan (wissel vanaf Uit)")

        if pause:
            await self._peblar_switch(False, quiet=True)
            if not self.price_paused:
                actions.append("Laden gepauzeerd: prijs rood")
                if car:
                    resume = self._resume_at()
                    await self._notify(
                        "Laden gepauzeerd",
                        "De prijs thuis is hoger dan bij de laadpaal. "
                        + (f"Laden hervat rond {resume}." if resume else "Laden hervat zodra de prijs zakt."),
                        "peblar_prijspauze",
                    )
            await self._set_paused(True)
        elif self.price_paused:
            await self._peblar_switch(True)
            await self._set_paused(False)
            actions.append("Prijspauze opgeheven")
            if mode == "direct" and not override and car:
                await self._notify("Laden hervat", "De prijs thuis is niet meer hoger dan bij de laadpaal.", "peblar_prijspauze")

        blocks = self._state(self.own("text", "laadblokken")) or ""
        wanted = {"direct": "default", "zon": "pure_solar"}.get(mode) or ("default" if in_blocks(blocks, dt_util.now()) else "pure_solar")
        if (smart := peblar.get("slim_laden")) and self._state(smart) not in (wanted, None, "unavailable", "unknown"):
            await self._act("select", "select_option", smart, {"option": wanted})
            actions.append(f"Slim laden → {wanted}")
        await self._finish(trigger, actions)

    async def on_connect(self) -> None:
        """Auto aangesloten: modus Gepland (vult de blokken), daarna een melding met de planning."""
        await self._own("select", "select_option", "modus", {"option": "gepland"})
        await asyncio.sleep(3)  # de modus-wissel vult eerst de blokken in
        async with self._lock:
            blocks = [b.strip().replace("-", "–") for b in (self._state(self.own("text", "laadblokken")) or "").split(",") if b.count("-") == 1]
            await self._notify(
                "Peblar staat op Gepland",
                (f"Laadt op zon, en direct van {' en '.join(blocks)}." if blocks else "Laadt alleen op zon.")
                + " Pas de planning zo nodig aan in het Peblar-dashboard.",
                "peblar_aansluiten",
            )
            await self._finish("aansluiten", ["Auto aangesloten: modus Gepland, melding verstuurd"])

    def _resume_at(self) -> str | None:
        """Eerste hele uur in de komende 24 uur dat niet rood is."""
        start = dt_util.now().replace(minute=0, second=0, microsecond=0)
        for hour in self.coordinator.data or []:
            if start < hour.start <= start + timedelta(hours=24) and not self.coordinator.is_red(hour):
                return hour.start.strftime("%H:%M")
        return None

    # ---------- uitvoeren (of in meekijkmodus alleen vastleggen) ----------

    async def _own(self, domain: str, service: str, key: str, data: dict[str, Any] | None = None) -> None:
        """Eigen entiteiten bijwerken mag altijd, ook in meekijkmodus."""
        if entity_id := self.own(domain, key):
            await self.hass.services.async_call(domain, service, {"entity_id": entity_id, **(data or {})}, blocking=True)

    async def _peblar_switch(self, on: bool, quiet: bool = False) -> None:
        entity_id = self.peblar["laden"]
        if not quiet or self._state(entity_id) != ("on" if on else "off"):
            await self._act("switch", "turn_on" if on else "turn_off", entity_id)

    async def _act(self, domain: str, service: str, entity_id: str, data: dict[str, Any] | None = None) -> None:
        if not self.control:
            LOGGER.debug("Meekijkmodus, niet uitgevoerd: %s.%s %s %s", domain, service, entity_id, data or "")
            return
        await self.hass.services.async_call(domain, service, {"entity_id": entity_id, **(data or {})}, blocking=True)

    async def _notify(self, title: str, message: str, tag: str) -> None:
        if not self.control:
            LOGGER.debug("Meekijkmodus, melding niet verstuurd: %s – %s", title, message)
            return
        for service in self.entry.options.get(CONF_NOTIFY, []):
            try:
                await self.hass.services.async_call(
                    "notify", service,
                    {"title": title, "message": message, "data": {"tag": tag, "clickAction": DASHBOARD_URL, "url": DASHBOARD_URL}},
                    blocking=True,
                )
            except Exception as err:  # noqa: BLE001 - een onbereikbare telefoon mag de andere niet blokkeren
                LOGGER.warning("Melding naar %s mislukt: %s", service, err)

    async def _set_paused(self, paused: bool) -> None:
        if paused != self.price_paused:
            self.price_paused = paused
            await self._save()

    async def _finish(self, trigger: str, actions: list[str]) -> None:
        if not actions:
            return
        prefix = "" if self.control else "Zou: "
        self.decision = prefix + "; ".join(actions)
        self.log = [*self.log, {"tijd": dt_util.now().isoformat(timespec="seconds"), "aanleiding": trigger, "beslissing": self.decision}][-MAX_LOG:]
        LOGGER.info("Laadplanner (%s): %s", trigger, self.decision)
        await self._save()
        async_dispatcher_send(self.hass, f"{DOMAIN}_{self.entry.entry_id}_beslissing")

    async def _save(self) -> None:
        await self._store.async_save({"prijspauze": self.price_paused, "log": self.log})
