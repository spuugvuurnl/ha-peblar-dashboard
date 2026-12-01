# Peblar laaddashboard voor Home Assistant

Een mobielvriendelijk dashboard voor een Peblar-laadpaal, met automatische laadplanning op basis van
de dynamische stroomprijs (EnergyZero) en het tarief van de openbare laadpaal in de wijk.

## Wat het doet

- **Vier modi** via grote knoppen:
  - **Uit:** laden staat uit.
  - **Direct:** laadt meteen op vol vermogen.
  - **Zon:** laadt alleen met zonne-overschot.
  - **Gepland:** laadt op zon, en binnen zelf gekozen tijdblokken direct.
- **Laadblokken** (modus Gepland) stel je in met tijdkiezers in het dashboard. Je kunt meerdere blokken
  instellen, ook over middernacht.
- **Bij aansluiten van de auto** gaat de modus automatisch op **Gepland**. Daarbij worden de (max. 2)
  goedkoopste blokken van de komende 24 uur ingevuld, alleen met uren die goedkoper zijn dan de laadpaal.
  Je krijgt een melding met de planning.
- **Prijskaart:** stroomprijs thuis per uur voor de komende 24 uur, na aftrek van de ERE-vergoeding.
  - Groen: de goedkoopste uren.
  - Rood: duurder dan de laadpaal in de wijk.
- **Direct + "Altijd laden":** staat "Altijd laden" uit (standaard), dan pauzeert het laden in Direct
  zolang de prijs rood is en hervat het daarna vanzelf. Je krijgt een melding bij pauzeren en hervatten.
  Staat hij aan, dan laadt de auto ook bij een rode prijs.
- **Tabblad Instellingen:** laadpaaltarief, ERE-vergoeding, leveranciersopslag en de telefoons die
  meldingen krijgen. Alle persoonlijke instellingen staan in Home Assistant zelf, niet in de bestanden.

## Vereisten

Getest op **Home Assistant 2026.11.3**. Bij oudere versies kan de YAML-syntax (`triggers:`/`actions:`,
`default_entity_id`) niet werken.

| Onderdeel | Waarom | Installeren |
|---|---|---|
| **Peblar**-integratie (standaard in HA) | Laadpaal uitlezen en aansturen | Instellingen > Apparaten & diensten > Integratie toevoegen > Peblar |
| **EnergyZero**-integratie (standaard in HA) | Dynamische uurprijzen (NL) | Instellingen > Apparaten & diensten > Integratie toevoegen > EnergyZero |
| **HACS** + **button-card** (getest met v7.1.1) | Het dashboard is opgebouwd uit button-cards | HACS > Frontend > zoek "button-card" > Downloaden |
| **Home Assistant Companion-app** op je telefoon | Meldingen (aansluiten, prijspauze) | App installeren en inloggen; de telefoon verschijnt als `notify.mobile_app_<naam>` |
| **Packages** ingeschakeld in `configuration.yaml` | De automatiseringen en helpers staan in packages | Zie de installatiestappen hieronder |

Niet nodig voor dit dashboard, wel handig: de Peblar heeft eigen loadbalancing via een P1-meter
(bijv. HomeWizard). Die regelt de Peblar zelf en staat los van Home Assistant.

## Inhoud van deze map

| Bestand | Inhoud |
|---|---|
| `dashboards/peblar.yaml` | Het dashboard: statuskaart met modi en blokken, prijskaart en het tabblad Instellingen |
| `packages/peblar_planning.yaml` | Modus-helper, laadblokken, laadpaaltarief, schakelaars voor "Altijd laden", de lijst met telefoons voor meldingen, de automatiseringen (bediening en tijdsplanning, Gepland bij aansluiten) en het meldingsscript |
| `packages/peblar_energieprijzen.yaml` | Uurprijzen uit EnergyZero voor 48 uur (de integratie wordt automatisch gevonden), optionele leveranciersopslag en de ERE-vergoeding |
| `deploy.py` | Optioneel: installeert de bestanden via SSH, met backup en configuratiecontrole |

## Installatie

1. **Bestanden kopiëren** naar je Home Assistant-configuratiemap. Doe dit met de add-on File editor of Samba, of met
   `deploy.py` (zie *Installeren met deploy.py* onderaan):
   - `packages/peblar_planning.yaml` → `/config/packages/peblar_planning.yaml`
   - `packages/peblar_energieprijzen.yaml` → `/config/packages/peblar_energieprijzen.yaml`
   - `dashboards/peblar.yaml` → `/config/dashboards/peblar.yaml`

2. **`configuration.yaml` aanvullen.** Bestaan de blokken `homeassistant:` of `lovelace:` al, voeg de regels dan daaraan toe in plaats van ze dubbel op te nemen:

   ```yaml
   homeassistant:
     packages: !include_dir_named packages

   lovelace:
     dashboards:
       peblar-mobiel:
         mode: yaml
         title: Peblar
         icon: mdi:ev-station
         show_in_sidebar: true
         require_admin: false
         filename: dashboards/peblar.yaml
   ```

   Houd de naam `peblar-mobiel` aan: de meldingen openen het dashboard op `/peblar-mobiel/peblar`.

3. **Entiteitnamen van de Peblar controleren.** De bestanden gaan uit van deze entiteit-ID's. Ze zijn
   ontstaan bij een Nederlandstalige HA en een laadpaal met de naam "Peblar EV Charger":

   | Entiteit-ID in de bestanden | Wat het is |
   |---|---|
   | `sensor.peblar_ev_charger_status` | Laadstatus (`charging`, `suspended`, `no_ev_connected`, …) |
   | `sensor.peblar_ev_charger_vermogen` | Laadvermogen (W) |
   | `sensor.peblar_ev_charger_sessie_energie` | Energie in de huidige sessie (kWh) |
   | `switch.peblar_ev_charger_opladen` | Laden aan/uit |
   | `select.peblar_ev_charger_slim_laden` | Slim-ladenmodus (`default` = direct, `pure_solar` = alleen zon) |

   Heten ze bij jou anders (bijvoorbeeld bij een Engelstalige HA)? Het makkelijkst is om de
   entiteit-ID's in HA te hernoemen naar de namen hierboven: Instellingen > Entiteiten > entiteit >
   tandwiel. Dan hoef je de bestanden niet aan te passen.

   Van EnergyZero is `sensor.energyzero_today_energy_all_in_current_price` nodig. Heet die bij jou
   anders, hernoem hem dan ook. Ontbreekt hij, dan wordt de prijssensor 'unavailable' en blijft de
   prijskaart leeg.

4. **Controleren en herstarten:** Ontwikkelaarshulpmiddelen > YAML > *Configuratie controleren*.
   Is die in orde, herstart dan Home Assistant.

5. **Instellen** op het tabblad **Instellingen** van het dashboard. De waarden blijven bewaard na een herstart:
   - **Tarief wijk laadpaal:** wat je per kWh betaalt bij de laadpaal in de wijk.
   - **ERE-vergoeding:** de ERE-vergoeding per kWh voor thuisladen. Geen ERE? Laat hem op 0.
   - **Opslag leverancier** (optioneel): de opslag van je leverancier bovenop de EnergyZero all-in prijs.
     Een nieuwe waarde geldt vanaf vandaag; eerdere opslagen blijven bewaard voor oudere prijzen.
   - **Meldingen naar:** zet de telefoons aan die meldingen moeten krijgen. Alle telefoons met de
     Home Assistant-app staan in de lijst.

## Goed om te weten

- De prijsvergelijking gebruikt per uur het **gemiddelde** van de prijzen in dat uur, min de ERE-vergoeding.
- Het dashboard schakelt alleen via de helpers en de laadschakelaar van de Peblar. Met de
  Peblar-app kun je altijd zelf blijven ingrijpen.
- Schakel je zelf naar **Uit**, dan gaat de laadschakelaar uit. Pas bij een bewuste keuze voor een andere
  modus gaat hij weer aan.

## Installeren met deploy.py

Voor wie Home Assistant via SSH kan bereiken (add-on *Terminal & SSH* met een SSH-sleutel):

1. Kopieer `deploy.local.example.json` naar `deploy.local.json` en vul je host en sleutel in.
   Dat bestand komt niet in git.
2. `python deploy.py --check` laat zien welke bestanden afwijken van wat er op HA staat.
3. `python deploy.py` kopieert de bestanden. Het maakt eerst een backup onder `/config/backups/` en draait
   `ha core check`. Mislukt die controle, dan worden de vorige bestanden teruggezet.
   Met `--restart` herstart Home Assistant daarna.

`configuration.yaml` (stap 2) past het script niet aan; dat doe je één keer zelf.

## Licentie

MIT, zie [LICENSE](LICENSE).
