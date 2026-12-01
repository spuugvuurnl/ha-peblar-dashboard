/*
 * Peblar laadplanner-kaart.
 *   type: custom:peblar-laadplanner-card
 *   onderdeel: status | prijzen | instellingen   (standaard: status)
 *   entity: select.…_modus                       (optioneel; anders de eerste laadplanner)
 * De kaart vindt alle bijbehorende entiteiten via het attribuut 'entiteiten' van de modus-entiteit.
 */
const MODES = [
  ['uit', 'mdi:power', '229,83,75'],
  ['direct', 'mdi:lightning-bolt-outline', '90,169,255'],
  ['zon', 'mdi:white-balance-sunny', '242,201,76'],
  ['gepland', 'mdi:calendar-clock-outline', '111,191,115'],
];

const TEXT = {
  nl: {
    modes: { uit: 'Uit', direct: 'Direct', zon: 'Zon', gepland: 'Gepland' },
    help: {
      uit: 'Laden staat uit, ook als de auto is aangesloten.', direct: 'Laadt meteen op vol vermogen.',
      zon: 'Laadt alleen met zonne-overschot.', gepland: 'Laadt op zon, en binnen je blokken direct.',
    },
    titles: {
      chargingUit: 'Laadt nog, ondanks Uit', charging: 'Laden', chargingZon: 'Laden met zon', chargingBlok: 'Laden in blok',
      noCar: 'Geen auto aangesloten', off: 'Aangesloten · laden uit', paused: 'Gepauzeerd',
      pausedDirect: 'Aangesloten · gepauzeerd', waitSun: 'Aangesloten · wacht op zon', error: 'Controleer de lader',
      offline: 'Lader offline', loading: 'Status wordt opgehaald',
    },
    power: 'vermogen', session: 'kWh sessie', watch: 'Meekijkmodus · de laadpaal wordt nog niet aangestuurd',
    always: 'Altijd laden',
    alwaysOn: 'De auto laadt direct op <strong>zonder rekening te houden</strong> met prijzen van de laadpaal in de wijk.',
    alwaysOff: 'De auto <strong>stopt</strong> met laden als de prijs thuis hoger is dan bij de laadpaal in de wijk.',
    blocksTitle: 'Direct laden tussen', addBlock: 'Blok toevoegen', removeBlock: 'Blok verwijderen',
    cheapNow: (t) => `Nu goedkoop, tot ${t}`, cheapBlock: (a, z) => `Goedkoop blok: ${a}–${z}`,
    red: ['Nu niet thuis laden', 'Duurder dan de laadpaal'], green: ['Prijs nu', 'Een van de goedkoopste uren'],
    grey: ['Prijs nu', 'Gemiddeld uur'], none: ['Prijs nu onbekend', 'Geen actuele prijsdata'],
    chartTitle: 'Stroomprijs thuis na aftrek ERE, komende 24 uur', missing: (t) => `Prijzen vanaf ${t} zijn nog niet bekend.`,
    legendCheap: 'Goedkoopst', legendRed: 'Duurder dan laadpaal', legendPlanned: 'Gepland',
    prices: 'Prijzen', pole: 'Tarief laadpaal in de wijk', ere: 'ERE-vergoeding', surcharge: 'Leveranciersopslag',
    priceNote: 'Thuisprijs = all-in + leveranciersopslag − ERE. Hoger dan de laadpaal in de wijk? Dan kleurt het uur rood. Tarief leeg of 0 = geen vergelijking.',
    moreSettings: 'Meldingen en prijsbron: Instellingen > Apparaten & diensten > Peblar laadplanner > Configureren.',
    notFound: 'Geen Peblar laadplanner gevonden. Voeg de integratie toe via Instellingen > Apparaten & diensten.',
  },
  en: {
    modes: { uit: 'Off', direct: 'Direct', zon: 'Solar', gepland: 'Planned' },
    help: {
      uit: 'Charging is off, even when the car is plugged in.', direct: 'Charges right away at full power.',
      zon: 'Charges only with solar surplus.', gepland: 'Charges on solar, and directly within your blocks.',
    },
    titles: {
      chargingUit: 'Still charging, despite Off', charging: 'Charging', chargingZon: 'Charging on solar', chargingBlok: 'Charging in block',
      noCar: 'No car connected', off: 'Connected · charging off', paused: 'Paused',
      pausedDirect: 'Connected · paused', waitSun: 'Connected · waiting for sun', error: 'Check the charger',
      offline: 'Charger offline', loading: 'Fetching status',
    },
    power: 'power', session: 'kWh session', watch: 'Watch-only mode · the charger is not controlled yet',
    always: 'Always charge',
    alwaysOn: 'The car charges right away <strong>regardless</strong> of the public charger price.',
    alwaysOff: 'The car <strong>stops</strong> charging when the price at home is higher than at the public charger.',
    blocksTitle: 'Charge directly between', addBlock: 'Add block', removeBlock: 'Remove block',
    cheapNow: (t) => `Cheap now, until ${t}`, cheapBlock: (a, z) => `Cheap block: ${a}–${z}`,
    red: ['Do not charge at home now', 'More expensive than the public charger'], green: ['Price now', 'One of the cheapest hours'],
    grey: ['Price now', 'Average hour'], none: ['Price unknown', 'No current price data'],
    chartTitle: 'Home price after ERE, next 24 hours', missing: (t) => `Prices from ${t} are not known yet.`,
    legendCheap: 'Cheapest', legendRed: 'More expensive than public charger', legendPlanned: 'Planned',
    prices: 'Prices', pole: 'Public charger tariff', ere: 'ERE credit', surcharge: 'Supplier surcharge',
    priceNote: 'Home price = all-in + supplier surcharge − ERE. Higher than the public charger? Then the hour turns red. Tariff empty or 0 = no comparison.',
    moreSettings: 'Notifications and price source: Settings > Devices & services > Peblar laadplanner > Configure.',
    notFound: 'No Peblar laadplanner found. Add the integration under Settings > Devices & services.',
  },
};

const CSS = `
  :host { display: block; }
  ha-card { padding: 16px; border-radius: 20px; }
  .col { display: flex; flex-direction: column; min-width: 0; }
  .row { display: flex; align-items: center; gap: 12px; min-width: 0; }
  .muted { color: var(--secondary-text-color); }
  .modes { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; background: rgba(0,0,0,.22);
    border-radius: 16px; padding: 5px; }
  .mode { min-height: 60px; border-radius: 12px; border: 1px solid transparent; background: transparent;
    color: var(--secondary-text-color); display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 4px; cursor: pointer; padding: 6px 4px; font: inherit; -webkit-tap-highlight-color: transparent; }
  .mode span { font-size: 13px; font-weight: 500; color: var(--primary-text-color); line-height: 1.1; }
  .mode:focus-visible, .toggle:focus-visible, .add:focus-visible, .del:focus-visible { outline: 2px solid #6fbf73; outline-offset: 2px; }
  .panel { background: rgba(0,0,0,.22); border-radius: 16px; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
  .badge { font-size: 12px; border-radius: 10px; padding: 6px 10px; background: rgba(90,169,255,.12);
    border: 1px solid rgba(90,169,255,.4); color: #b9d9ff; }
  .toggle { display: flex; align-items: center; gap: 12px; width: 100%; min-height: 48px; padding: 8px 12px; border-radius: 12px;
    border: 1px solid var(--divider-color, #444); background: rgba(255,255,255,.04); color: var(--primary-text-color);
    font: inherit; text-align: left; cursor: pointer; -webkit-tap-highlight-color: transparent; }
  .toggle[aria-checked="true"] { border-color: rgba(229,83,75,.6); background: rgba(229,83,75,.12); }
  .sw { position: relative; flex: none; width: 46px; height: 28px; border-radius: 14px; background: rgba(255,255,255,.18); }
  .sw::after { content: ''; position: absolute; top: 3px; left: 3px; width: 22px; height: 22px; border-radius: 11px;
    background: #fff; transition: transform .15s; }
  .toggle[aria-checked="true"] .sw { background: #e5534b; }
  .toggle[aria-checked="true"] .sw::after { transform: translateX(18px); }
  .block { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr) 44px; gap: 8px; align-items: center; }
  .tp { position: relative; display: flex; align-items: center; justify-content: center; height: 44px; border-radius: 10px;
    background: rgba(255,255,255,.06); cursor: pointer; }
  .tp b { font-size: 18px; font-weight: 500; font-variant-numeric: tabular-nums; }
  .tp input { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; margin: 0; border: 0; font-size: 16px;
    cursor: pointer; color-scheme: dark; }
  .tp:focus-within { outline: 2px solid #6fbf73; outline-offset: 2px; }
  .del { width: 44px; height: 44px; border-radius: 10px; border: 0; background: transparent; cursor: pointer;
    color: var(--secondary-text-color); display: flex; align-items: center; justify-content: center; }
  .add { display: flex; align-items: center; justify-content: center; gap: 6px; min-height: 44px; border-radius: 10px;
    border: 1px dashed var(--divider-color, #444); background: transparent; color: var(--primary-text-color); font: inherit;
    font-size: 14px; cursor: pointer; }
  ha-icon { flex: none; margin: 0; }
  .h { display: flex; align-items: center; gap: 8px; font-size: 15px; font-weight: 600; }
  .field { display: flex; align-items: center; gap: 12px; min-height: 48px; }
  .field > span:first-child { flex: 1; min-width: 0; font-size: 15px; font-weight: 500; }
  .num { display: flex; align-items: center; gap: 6px; flex: none; height: 44px; padding: 0 12px; border-radius: 10px;
    background: rgba(255,255,255,.06); border: 1px solid transparent; }
  .num:focus-within { border-color: #6fbf73; }
  .num input { width: 64px; border: 0; outline: 0; background: transparent; color: var(--primary-text-color); font: inherit;
    font-size: 17px; font-weight: 500; text-align: right; font-variant-numeric: tabular-nums; padding: 0; }
  .num input:invalid { color: #f4a7a1; }
  .num small { color: var(--secondary-text-color); font-size: 13px; white-space: nowrap; }
`;

const esc = (t) => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const hm = (d) => d.toTimeString().slice(0, 5);

class PeblarLaadplannerCard extends HTMLElement {
  setConfig(config) {
    this._config = { onderdeel: 'status', ...config };
    this._key = null;
  }

  static getStubConfig() { return { onderdeel: 'status' }; }

  getCardSize() { return this._config?.onderdeel === 'prijzen' ? 4 : 5; }

  set hass(hass) {
    this._hass = hass;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: 'open' });
      this.shadowRoot.addEventListener('click', (e) => this._onClick(e));
      this.shadowRoot.addEventListener('change', (e) => this._onChange(e));
      this.shadowRoot.addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target.matches('.num input')) e.target.blur(); });
    }
    // Niet opnieuw tekenen terwijl iemand een getal typt.
    if (this.shadowRoot.activeElement?.matches?.('.num input')) return;
    const ids = this._ids();
    const key = JSON.stringify([hass.locale?.language, ids && Object.values(ids).map((id) => hass.states[id]?.last_updated + hass.states[id]?.state)]);
    if (key === this._key) return;
    this._key = key;
    this._render();
  }

  get _t() { return TEXT[(this._hass?.locale?.language || 'nl').startsWith('nl') ? 'nl' : 'en']; }

  _ids() {
    const states = this._hass.states;
    let select = this._config.entity && states[this._config.entity];
    if (!select) select = Object.values(states).find((s) => s.entity_id.startsWith('select.') && s.attributes?.entiteiten?.modus === s.entity_id);
    return select ? { ...select.attributes.entiteiten } : null;
  }

  _call(domain, service, data) { this._hass.callService(domain, service, data); }

  _render() {
    const ids = this._ids();
    const body = !ids ? `<div class="muted">${this._t.notFound}</div>`
      : this._config.onderdeel === 'prijzen' ? this._prices(ids)
      : this._config.onderdeel === 'instellingen' ? this._settings(ids)
      : this._status(ids);
    this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card>${body}</ha-card>`;
  }

  _state(id) { return this._hass.states[id]; }

  _hours(ids) {
    // Uurprijzen vanaf het huidige uur, 24 stuks; null waar nog onbekend.
    const list = this._state(ids.prijs)?.attributes?.uren || [];
    const from = new Date(); from.setMinutes(0, 0, 0);
    const byStart = new Map(list.map((u) => [new Date(u.start).getTime(), u.thuis]));
    return Array.from({ length: 24 }, (_, i) => {
      const d = new Date(from.getTime() + i * 36e5);
      const v = byStart.get(d.getTime());
      return { d, hm: hm(d), v: v === undefined ? null : v };
    });
  }

  _cheapMax(slots) {
    const known = slots.filter((x) => x.v !== null).map((x) => x.v).sort((a, b) => a - b);
    return known.length ? known[Math.max(0, Math.ceil(known.length * 0.25) - 1)] : -Infinity;
  }

  _blocks(ids) {
    const raw = String(this._state(ids.laadblokken)?.state || '');
    return raw.split(',').map((b) => b.trim()).filter((b) => /^\d{2}:\d{2}-\d{2}:\d{2}$/.test(b)).map((b) => b.split('-'));
  }

  _status(ids) {
    const t = this._t, nl = (n, d) => n.toLocaleString(this._hass.locale?.language || 'nl', { minimumFractionDigits: d, maximumFractionDigits: d });
    const mode = this._state(ids.modus)?.state || 'gepland';
    const s = this._state(ids.peblar_status)?.state;
    const watts = Number(this._state(ids.peblar_vermogen)?.state);
    const kwh = Number(this._state(ids.peblar_sessie_energie)?.state);
    const always = this._state(ids.altijd_laden)?.state === 'on';
    const red = this._state(ids.rood)?.state === 'on';
    const tariff = Number(this._state(ids.tarief_laadpaal)?.state) || 0;
    const blocks = this._blocks(ids);
    const inBlock = (x) => blocks.some(([a, z]) => (a < z ? x >= a && x < z : a > z ? x >= a || x < z : false));
    const unknown = ['unknown', 'unavailable', undefined].includes(s);

    let title;
    if (s === 'charging') title = mode === 'uit' ? t.titles.chargingUit : mode === 'direct' ? t.titles.charging : mode === 'zon' ? t.titles.chargingZon : inBlock(hm(new Date())) ? t.titles.chargingBlok : t.titles.chargingZon;
    else if (s === 'no_ev_connected') title = t.titles.noCar;
    else if (mode === 'uit' && s !== 'error' && !unknown) title = t.titles.off;
    else if (mode === 'direct' && red && !always && s !== 'error' && !unknown) title = t.titles.paused;
    else if (s === 'suspended') title = mode === 'direct' ? t.titles.pausedDirect : t.titles.waitSun;
    else if (s === 'error' || s === 'fault') title = t.titles.error;
    else if (unknown) title = t.titles.offline;
    else title = t.titles.loading;

    const charging = s === 'charging' && Number.isFinite(watts) && watts > 0;
    const power = !Number.isFinite(watts) ? '— W' : watts >= 1000 ? `${nl(watts / 1000, 1)} kW` : `${Math.round(watts)} W`;
    const powerSub = s !== 'no_ev_connected' && Number.isFinite(kwh) && kwh >= 0.05 ? `${nl(kwh, 1)} ${t.session}` : t.power;
    const accent = (MODES.find(([m]) => m === mode) || MODES[0])[2];
    const watch = this._state(ids.modus)?.attributes?.aansturen === false ? `<div class="badge">${t.watch}</div>` : '';

    const buttons = MODES.map(([m, icon, rgb]) => {
      const sel = m === mode;
      return `<button type="button" class="mode" aria-pressed="${sel}" data-mode="${m}"
        style="${sel ? `background:rgba(${rgb},.14);border-color:rgba(${rgb},.6)` : ''}">
        <ha-icon icon="${icon}" style="--mdc-icon-size:22px;color:${sel ? `rgb(${rgb})` : 'var(--secondary-text-color)'}"></ha-icon>
        <span>${t.modes[m]}</span></button>`;
    }).join('');

    let extra = '';
    if (mode === 'direct' && tariff > 0) {
      extra = `<button type="button" class="toggle" role="switch" aria-checked="${always}" data-action="always">
        <span class="col" style="flex:1;gap:4px"><span style="font-size:17px;font-weight:600">${t.always}</span>
          <span class="muted" style="font-size:13px;line-height:1.35">${always ? t.alwaysOn : t.alwaysOff}</span></span>
        <span class="sw" aria-hidden="true"></span></button>`;
    }
    if (mode === 'gepland') {
      const slots = this._hours(ids), cheapMax = this._cheapMax(slots);
      const cheap = (x) => x && x.v !== null && x.v <= cheapMax;
      let tip = '', sug = null;
      const i0 = slots.findIndex(cheap);
      if (i0 >= 0) {
        let i1 = i0; while (cheap(slots[i1 + 1])) i1++;
        const end = hm(new Date(slots[i0].d.getTime() + (i1 - i0 + 1) * 36e5));
        sug = [slots[i0].hm, end];
        tip = `<div class="row" style="gap:8px;font-size:14px;font-weight:500;color:#a8dcaa">
          <ha-icon icon="mdi:lightbulb-on-outline" style="--mdc-icon-size:18px;color:#6fbf73"></ha-icon>
          <span>${i0 === 0 ? t.cheapNow(end) : t.cheapBlock(sug[0], end)}</span></div>`;
      }
      const B = blocks.length ? blocks : [['23:00', '07:00']];
      if (!sug || B.some(([a, z]) => a === sug[0] && z === sug[1])) {
        const last = B[B.length - 1][1];
        sug = [last, String((parseInt(last, 10) + 1) % 24).padStart(2, '0') + last.slice(2)];
      }
      this._blockList = B;
      const tp = (i, k, val) => `<label class="tp"><b>${val}</b>
        <input type="time" step="900" value="${val}" data-block="${i}" data-part="${k}" aria-label="${val}"></label>`;
      const rows = B.map(([a, z], i) => `<div class="block">${tp(i, 0, a)}<span class="muted">–</span>${tp(i, 1, z)}
        ${B.length > 1 ? `<button type="button" class="del" data-del="${i}" aria-label="${t.removeBlock} ${a}–${z}"><ha-icon icon="mdi:close" style="--mdc-icon-size:20px"></ha-icon></button>` : '<span></span>'}</div>`).join('');
      extra = `<div class="panel"><div style="font-size:15px;font-weight:500">${t.blocksTitle}</div>
        <div class="col" style="gap:8px">${rows}</div>
        ${B.length < 12 ? `<button type="button" class="add" data-add="${sug.join('-')}"><ha-icon icon="mdi:plus" style="--mdc-icon-size:18px"></ha-icon><span>${t.addBlock}</span></button>` : ''}
        ${tip}</div>`;
    }

    return `<div class="col" style="gap:12px">
      <div class="row">
        <div style="width:48px;height:48px;flex:none;border-radius:14px;background:rgba(${accent},.14);display:flex;align-items:center;justify-content:center">
          <ha-icon icon="mdi:ev-station" style="--mdc-icon-size:26px;color:rgb(${accent})"></ha-icon></div>
        <div class="col" style="flex:1;gap:2px">
          <div class="muted" style="font-size:12px;letter-spacing:.08em;text-transform:uppercase">Peblar · ${t.modes[mode]}</div>
          <div style="font-size:19px;font-weight:700;line-height:1.2">${title}</div></div>
        <div style="flex:none;text-align:right">
          <div style="font-size:22px;font-weight:700;white-space:nowrap;color:${charging ? '#6fbf73' : 'var(--primary-text-color)'}">${power}</div>
          <div class="muted" style="font-size:12px;white-space:nowrap">${powerSub}</div></div>
      </div>
      ${watch}
      <div class="modes" role="group">${buttons}</div>
      <div class="muted" style="font-size:14px;padding:0 4px">${t.help[mode]}</div>
      ${extra}
    </div>`;
  }

  _prices(ids) {
    const t = this._t, nl = (n, d) => n.toLocaleString(this._hass.locale?.language || 'nl', { minimumFractionDigits: d, maximumFractionDigits: d });
    const tariff = Number(this._state(ids.tarief_laadpaal)?.state) || 0;
    const dearer = (v) => tariff > 0 && v > tariff;
    const slots = this._hours(ids), cheapMax = this._cheapMax(slots);
    const known = slots.filter((s) => s.v !== null).map((s) => s.v);
    const kMin = Math.min(...known), kMax = Math.max(...known);
    const lo = kMin - Math.max(kMax - kMin, 0.02) * 0.15, hi = Math.max(kMax, lo + 0.01);
    const mode = this._state(ids.modus)?.state;
    const blocks = this._blocks(ids);
    const inBlock = (x) => blocks.some(([a, z]) => (a < z ? x >= a && x < z : a > z ? x >= a || x < z : false));
    const now = slots[0].v;
    const kind = now === null ? 'none' : dearer(now) ? 'red' : now <= cheapMax ? 'green' : 'grey';
    const look = {
      red: ['rgba(229,83,75,.12)', 'rgba(229,83,75,.45)', '#e5534b', '#f4a7a1'],
      green: ['rgba(111,191,115,.12)', 'rgba(111,191,115,.45)', '#6fbf73', '#a8dcaa'],
      grey: ['rgba(255,255,255,.03)', 'var(--divider-color, #2f2f2f)', '#9e9e9e', 'var(--primary-text-color)'],
      none: ['rgba(255,255,255,.03)', 'var(--divider-color, #2f2f2f)', '#9e9e9e', 'var(--primary-text-color)'],
    }[kind];
    const bars = slots.map((s, i) => {
      if (s.v === null) return '<div style="flex:1;height:6px;border-radius:3px;background:rgba(255,255,255,.07)"></div>';
      const h = Math.round(14 + ((s.v - lo) / (hi - lo)) * 86);
      const c = dearer(s.v) ? '#e5534b' : s.v <= cheapMax ? '#6fbf73' : 'rgba(255,255,255,.18)';
      return `<div title="${s.hm} · € ${nl(s.v, 3)}" style="flex:1;height:${h}px;background:${c};border-radius:3px 3px 1px 1px;${i === 0 ? 'outline:2px solid var(--primary-text-color);outline-offset:1px;' : ''}"></div>`;
    }).join('');
    const plan = slots.map((s) => `<div style="flex:1;border-radius:2px;background:${mode === 'gepland' && inBlock(s.hm) ? 'var(--primary-text-color)' : 'transparent'}"></div>`).join('');
    const labels = slots.map((s) => `<div style="flex:1;position:relative;height:14px">${s.d.getHours() % 3 === 0 ? `<span class="muted" style="position:absolute;left:50%;transform:translateX(-50%);font-size:11px">${String(s.d.getHours()).padStart(2, '0')}</span>` : ''}</div>`).join('');
    const firstMissing = slots.find((s) => s.v === null);
    const dot = (c, w) => `<span style="width:${w || 10}px;height:${w ? 4 : 10}px;border-radius:${w ? 2 : 3}px;background:${c};flex:none"></span>`;
    return `<div class="col" style="gap:14px">
      <div class="row" style="background:${look[0]};border:1px solid ${look[1]};border-radius:14px;padding:12px 14px">
        <span style="width:12px;height:12px;flex:none;border-radius:6px;background:${look[2]}"></span>
        <div class="col" style="flex:1"><div style="font-size:16px;font-weight:700;color:${look[3]}">${t[kind][0]}</div>
          <div class="muted" style="font-size:13px">${t[kind][1]}</div></div>
        <div style="font-size:19px;font-weight:700;white-space:nowrap">${now === null ? '—' : '€ ' + nl(now, 3)}</div>
      </div>
      <div class="col" style="gap:6px">
        <div class="muted" style="font-size:13px">${t.chartTitle}</div>
        <div style="height:100px;display:flex;align-items:flex-end;gap:3px;padding:0 1px">${bars}</div>
        <div style="display:flex;gap:3px;height:4px;padding:0 1px">${plan}</div>
        <div style="display:flex;gap:3px;padding:0 1px">${labels}</div>
        ${firstMissing && known.length ? `<div class="muted" style="font-size:12px">${t.missing(firstMissing.hm)}</div>` : ''}
        <div class="muted" style="display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;padding-top:2px">
          <span class="row" style="gap:6px">${dot('#6fbf73')}${t.legendCheap}</span>
          ${tariff > 0 ? `<span class="row" style="gap:6px">${dot('#e5534b')}${t.legendRed}</span>` : ''}
          ${mode === 'gepland' ? `<span class="row" style="gap:6px">${dot('var(--primary-text-color)', 14)}${t.legendPlanned}</span>` : ''}
        </div>
      </div>
    </div>`;
  }

  _settings(ids) {
    const t = this._t;
    const lang = this._hass.locale?.language || 'nl';
    const field = (label, id) => {
      const v = Number(this._state(id)?.state);
      const val = Number.isFinite(v) ? v.toLocaleString(lang, { minimumFractionDigits: 3, maximumFractionDigits: 3 }) : '';
      return `<label class="field"><span>${label}</span><span class="num"><small>€</small>
        <input type="text" inputmode="decimal" pattern="[0-9]*([.,][0-9]{1,3})?" value="${esc(val)}"
          data-number="${esc(id)}" aria-label="${esc(label)}"><small>/kWh</small></span></label>`;
    };
    return `<div class="col" style="gap:14px"><div class="panel">
      <div class="h"><ha-icon icon="mdi:currency-eur" style="--mdc-icon-size:20px;color:var(--secondary-text-color)"></ha-icon>${t.prices}</div>
      ${field(t.pole, ids.tarief_laadpaal)}${field(t.ere, ids.ere)}${field(t.surcharge, ids.opslag)}
      <div class="muted" style="font-size:13px">${t.priceNote}</div>
      <div class="muted" style="font-size:13px">${t.moreSettings}</div></div></div>`;
  }

  _onClick(e) {
    const ids = this._ids(); if (!ids) return;
    const el = e.target.closest('button'); if (!el) return;
    if (el.dataset.mode) this._call('select', 'select_option', { entity_id: ids.modus, option: el.dataset.mode });
    else if (el.dataset.action === 'always') this._call('switch', 'toggle', { entity_id: ids.altijd_laden });
    else if (el.dataset.del !== undefined) this._saveBlocks(ids, this._blockList.filter((_, i) => i !== Number(el.dataset.del)));
    else if (el.dataset.add) this._saveBlocks(ids, [...this._blockList, el.dataset.add.split('-')]);
  }

  _onChange(e) {
    const ids = this._ids(); if (!ids) return;
    const el = e.target;
    if (el.dataset.block !== undefined && el.value) {
      const list = this._blockList.map((b) => [...b]);
      list[Number(el.dataset.block)][Number(el.dataset.part)] = el.value;
      this._saveBlocks(ids, list);
    } else if (el.dataset.number) {
      const v = Number(el.value.trim().replace(',', '.'));
      if (!el.checkValidity() || !Number.isFinite(v)) { el.reportValidity(); return; }
      this._key = null;  // na opslaan opnieuw tekenen met de bevestigde waarde
      this._call('number', 'set_value', { entity_id: el.dataset.number, value: v });
    }
  }

  _saveBlocks(ids, list) {
    this._call('text', 'set_value', { entity_id: ids.laadblokken, value: list.map((b) => b.join('-')).join(',') });
  }
}

customElements.define('peblar-laadplanner-card', PeblarLaadplannerCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: 'peblar-laadplanner-card',
  name: 'Peblar laadplanner',
  description: 'Laadmodi, laadblokken, stroomprijzen en instellingen van de Peblar laadplanner.',
});
