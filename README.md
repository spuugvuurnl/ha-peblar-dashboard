# Peblar laadplanner voor Home Assistant

Een integratie voor een Peblar-laadpaal met laadmodi, een planning op basis van de dynamische stroomprijs
(EnergyZero) en een vergelijking met het tarief van de openbare laadpaal in de wijk. Inclusief een eigen,
mobielvriendelijk dashboard dat automatisch in de zijbalk verschijnt.

## Wat het doet

- **Vier modi:**
  - **Uit:** laden staat uit.
  - **Direct:** laadt meteen op vol vermogen.
  - **Zon:** laadt alleen met zonne-overschot.
  - **Gepland:** laadt op zon, en binnen zelf gekozen tijdblokken direct.
- **Bij aansluiten van de auto** gaat de modus naar **Gepland**. De (max. 2) goedkoopste blokken van de komende
  24 uur worden ingevuld, en je krijgt een melding met de planning.
- **Prijzen:** de thuisprijs per uur is de all-in prijs plus de opslag van je leverancier, min de ERE-vergoeding.
  - Groen: de goedkoopste uren.
  - Rood: duurder dan de laadpaal in de wijk.
- **Prijspauze in Direct:** is de prijs rood, dan pauzeert het laden tot de prijs zakt. Je krijgt een melding bij
  pauzeren en hervatten. Met **Altijd laden** laadt de auto toch.
- **Meekijkmodus:** na installatie rekent de laadplanner alleen mee en laat hij in de entiteit *Beslissing* zien
  wat hij zou doen. Pas als je **Laadpaal aansturen** aanzet, schakelt hij de Peblar echt.

## Vereisten

- **Home Assistant 2026.11** of nieuwer.
- **Peblar-integratie:** de standaardintegratie in HA, met je laadpaal.
- **EnergyZero-integratie:** de standaardintegratie in HA, voor de stroomprijzen.
- **Optioneel:** de **Home Assistant-app** op je telefoon, voor meldingen.

Er zijn geen extra dashboardkaarten (zoals button-card) nodig: de kaart en het dashboard worden meegeleverd.

## Installeren

1. **Repository toevoegen.** Ga in Home Assistant naar de **Marketplace** (of HACS) en voeg als eigen repository toe:
   `https://github.com/spuugvuurnl/ha-peblar-dashboard`, met de categorie **Integratie**.
2. **Installeren:** installeer **Peblar laadplanner** en herstart Home Assistant.
3. **Toevoegen:** ga naar Instellingen > Apparaten & diensten > **Integratie toevoegen** > *Peblar laadplanner*.
   - Scherm 1: kies je Peblar, de prijsbron, en (optioneel) het tarief van de laadpaal in de wijk, de ERE-vergoeding
     en de leveranciersopslag.
   - Scherm 2: kies welke telefoons meldingen krijgen.
4. **Pagina verversen** (in de app: omlaag vegen of de app herstarten). In de zijbalk staat nu het dashboard
   **Peblar**, met de tabbladen *Peblar* (status, modi, blokken, prijzen) en *Instellingen*.
5. **Eigen dashboard (optioneel):** het dashboard Peblar wordt door de integratie geleverd en groeit mee bij updates,
   maar is niet te bewerken. Wil je de kaart op een eigen dashboard, voeg dan een kaart toe in YAML-modus:

   ```yaml
   type: custom:peblar-laadplanner-card
   onderdeel: status        # of: prijzen, instellingen
   ```

6. **Aansturen aanzetten:** zet bij Instellingen > Apparaten & diensten > Peblar laadplanner > **Configureren** de
   optie **Laadpaal aansturen** aan. Doe dat pas als geen andere automatisering je Peblar aanstuurt.

## Instellingen wijzigen

- **Tarieven:** op de kaart (onderdeel `instellingen`) of via **Configureren**. Een gewijzigde leveranciersopslag
  geldt vanaf vandaag; eerdere opslagen blijven bewaard voor oudere prijzen.
- **Meldingen, prijsbron en Laadpaal aansturen:** via **Configureren**.
- **Laat je het tarief van de laadpaal in de wijk leeg (of 0),** dan vergelijkt de laadplanner niet met de laadpaal:
  geen rode uren en geen prijspauze.

## Entiteiten

| Entiteit | Wat het is |
|---|---|
| Modus | Uit, Direct, Zon of Gepland |
| Altijd laden | Laden in Direct, ook bij een rode prijs |
| Laadblokken | Tijdblokken voor Gepland, bijv. `23:00-05:00` |
| Tarief laadpaal in de wijk, ERE-vergoeding, Leveranciersopslag | De tarieven in €/kWh |
| Stroomprijs thuis | Thuisprijs van dit uur, met alle uurprijzen als attribuut |
| Prijs nu rood | Aan als thuisladen nu duurder is dan de laadpaal in de wijk |
| Beslissing | Wat de laadplanner het laatst deed (of in meekijkmodus zou doen), met een kort logboek |

## Voor ontwikkelaars

`deploy.py` installeert de integratie via SSH op een eigen Home Assistant (backup + `ha core check`).
Kopieer `deploy.local.example.json` naar `deploy.local.json` en vul je host en sleutel in.
Gebruik `python deploy.py --check`, `python deploy.py` of `python deploy.py --restart`.

## Licentie

MIT, zie [LICENSE](LICENSE).
