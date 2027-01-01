# Teleki téri levegőminőség – Home Assistant

A Budapest Teleki tér mérőállomás óránkénti adatai a HungaroMet mérőhálózatából, saját grafikus kártyával. API-kulcs nem kell. Az adatforrás átállítható, a fokozatok mindig a magyar levegőminőségi index szerint készülnek.

![Városkép](docs/varoskep.webp)

*A Városkép megjelenés. Alatta a Részecskék, majd a Kompakt.*

![Részecskék](docs/reszecskek.webp)

![Kompakt, világos és sötét témában](docs/kompakt.svg)

*A Kompakt fél és teljes szélességben, világos és sötét témában. A jobb felső kártyán ki van kapcsolva a 72 órás sáv.*

## Mit kapsz

- **Kártya** három választható megjelenéssel: az aktuális fokozat, az utolsó mérések és az elmúlt 72 óra. Követi a világos és a sötét témát.
- **Szenzorok**: levegőminőségi index, a forrás által adott szennyezők és az utolsó érték ideje. Automatizálásban is használhatók.
- **Három adatforrás**: HungaroMet, Open-Meteo vagy a saját szenzoraid.
- **Magyar és angol nyelv**, a Home Assistant nyelvétől függetlenül.

Home Assistant 2026.2 vagy újabb kell hozzá.

<!-- ha-marketplace:exclude-start -->
## Telepítés

### Marketplace-ből (Home Assistant 2026.11-től)

A HACS a 2026.11-es verziótól Marketplace néven a Home Assistant része.

[![Megnyitás a Home Assistantban](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=LouiS22&repository=ha-magyar-levegominoseg&category=integration)

Vagy kézzel:

1. **Beállítások > Marketplace > Hozzáadás hivatkozásból**: a **GitHub-hivatkozás** mezőbe illeszd be ezt a címet: `https://github.com/LouiS22/ha-magyar-levegominoseg`. Ha még nem kapcsoltad össze a GitHub-fiókoddal, előbb ezt kéri.
2. Nyisd meg a listában a **Teleki téri levegőminőség** bejegyzést, és válaszd a **Telepítés** gombot.
3. Ha a Home Assistant újraindítást kér, indítsd újra.

### HACS-szal (Home Assistant 2026.10-ig)

1. HACS > ⋮ > **Egyéni tárolók**: add hozzá ezt a címet: `https://github.com/LouiS22/ha-magyar-levegominoseg`, típusa **Integráció**.
2. Keresd meg a **Teleki téri levegőminőség** bejegyzést, és töltsd le.
3. Indítsd újra a Home Assistantot.

### ZIP-ből, a telepítővel

1. Töltsd le a legfrissebb kiadás forráskódját (**Source code, zip**), és csomagold ki a Home Assistant konfigurációs mappájába.
2. A Terminal kiegészítőben futtasd a kicsomagolt mappából a telepítőt, például: `sh /config/ha-magyar-levegominoseg-1.0.1/install.sh`
3. Indítsd újra a Home Assistantot.

Ha a telepítő nem találja a konfigurációs mappát, add meg neki: `sh install.sh --config /utvonal`

### Kézzel

Másold a `custom_components/hu_levegominoseg` mappát a konfigurációs mappád `custom_components` könyvtárába, majd indítsd újra a Home Assistantot.
<!-- ha-marketplace:exclude-end -->

## Frissítés

Az új változat a **Beállítások > Frissítések** oldalon jelenik meg. ZIP-ből telepítve futtasd újra a telepítőt az új csomagból. Utána indítsd újra a Home Assistantot, majd töltsd újra az oldalt. A beállítások, a szenzorok és a kártyák megmaradnak.

**2.x változatról jössz?** A számozás újraindult, az 1.0.0 az újabb. Ez nem jelenik meg frissítésként: a bejegyzés ⋮ menüjében töltsd le újra, és válaszd a legfrissebb 1.x változatot.

## Beállítás

[![Integráció hozzáadása](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=hu_levegominoseg)

1. **Beállítások > Eszközök és szolgáltatások > Integráció hozzáadása > Teleki téri levegőminőség**. Válaszd ki a nyelvet, majd az adatforrást.
2. **Frissítsd az oldalt**: számítógépen Ctrl+F5, telefonon zárd be teljesen, majd nyisd meg újra az alkalmazást.
3. A műszerfalon: **Kártya hozzáadása > Kártya szerint**, és keress rá a **Teleki téri levegőminőség** névre. A kártya magától megtalálja az adatokat, erőforrást nem kell felvenni.

**Nem látod a kártyát a választóban?** Letöltés és újraindítás után az integrációt is hozzá kell adni (1. pont), a kártya csak ezután töltődik be. Ha ez megvan, frissítsd az oldalt. A választó az **Entitás szerint** füllel nyílik meg, a kártya a **Kártya szerint** fülön van. Home Assistant 2026.6-tól az **Entitás szerint** fülön is megjelenik, ha a Teleki tér valamelyik szenzorát választod.

### Nyelv

A kártya, a szenzorok és a beállító ablakok alapból magyarul jelennek meg, akkor is, ha a Home Assistant angol nyelvű. Az angolt az integráció fogaskerék ikonjával választhatod. A kártyán a **Nyelv / Language** mezővel ettől eltérő nyelv is megadható.

### Adatforrás

Később a fogaskerék ikonnal állíthatod át: **Beállítások > Eszközök és szolgáltatások > Teleki téri levegőminőség**.

| Forrás | Mit ad | Frissítés |
|---|---|---|
| **HungaroMet** (alap) | A Teleki tér mérőállomásának mért adatai: PM2,5, PM10, NO₂ | 20 percenként |
| **Open-Meteo** | A CAMS európai modell számított értékei a Teleki tér környékére (kb. 11 km-es rács): PM2,5, PM10, NO₂, O₃, SO₂, CO. Csak nem kereskedelmi célra ingyenes. | 30 percenként |
| **Saját szenzorok** | Bármely Home Assistant-szenzor, amelynek mértékegysége µg/m³ vagy mg/m³: PM2,5, PM10, NO₂, O₃, SO₂, CO, benzol | 5 percenként |

Váltáskor az index entitása megmarad, a forrásban nem szereplő szennyezők szenzorai törlődnek.

A HungaroMetnél a fokozatokat a szolgáltató adja. A másik két forrásnál az integráció számolja a [hivatalos határértékekkel](https://legszennyezettseg.met.hu/levegominoseg/informacio/aq-index-tajekoztato), µg/m³-ben:

| | Kiváló | Jó | Megfelelő | Szennyezett | Erősen szennyezett | Rendkívül szennyezett |
|---|---|---|---|---|---|---|
| PM2,5 (24 órás átlag) | 10-ig | 20-ig | 25-ig | 50-ig | 75-ig | 800-ig |
| PM10 (24 órás átlag) | 20-ig | 40-ig | 50-ig | 100-ig | 150-ig | 1200-ig |
| NO₂ | 40-ig | 90-ig | 120-ig | 230-ig | 340-ig | 1000-ig |
| O₃ | 50-ig | 100-ig | 130-ig | 240-ig | 380-ig | 800-ig |
| SO₂ | 100-ig | 200-ig | 350-ig | 500-ig | 750-ig | 1250-ig |
| CO | 4000-ig | 8000-ig | 10 000-ig | 20 000-ig | 30 000-ig | 50 000-ig |
| Benzol (24 órás átlag) | 4-ig | 8-ig | 10-ig | 20-ig | 30-ig | 50-ig |

Az összesített fokozatot a legrosszabb szennyező adja. A 24 órás átlaghoz legalább 18 órányi adat kell. Saját szenzoroknál a korábbi órákat a Home Assistant hosszú távú statisztikája adja, ehhez a szenzornak `state_class: measurement` beállítás kell.

## Kártya

### Megjelenés

- **Városkép** (`varoskep`, alapértelmezett): minél szennyezettebb a levegő, annál jobban eltűnik a párában a tér. Világos témában nappal, sötétben éjszaka van. Az idősávon visszahúzva a rajz és a fokozatok az adott órát mutatják.
- **Részecskék** (`reszecskek`): minél szennyezettebb a levegő, annál több részecske sodródik. Szennyezőnként külön idősora van.
- **Kompakt** (`kompakt`): egysoros, csempe méretű kártya. Keskenyen a fokozat látszik, szélesebben a szennyezők is, a legrosszabb elöl.

![A Kompakt kártya a hat fokozattal](docs/kompakt-fokozatok.svg)

*A Kompakt a hat fokozattal, kitalált értékekkel.*

### Beállítások

Minden beállítás elérhető a kártya szerkesztőjében, és mindegyik elhagyható.

| Mező | YAML | Alapérték | Mit csinál |
|---|---|---|---|
| Megjelenés | `design` | `varoskep` | `varoskep`, `reszecskek` vagy `kompakt` |
| Cím | `name` | az állomás neve | A kártya címe |
| Nyelv / Language | `language` | az integráció nyelve | `hu` vagy `en` |
| Szennyezők listája | `show_pollutants` | `true` | A szennyezők értéke és fokozata |
| 72 órás idősor | `show_history` | `true` | Az elmúlt 72 óra fokozatai |
| Mozgás | `animation` | `true` | A pára és a részecskék mozgása. A Kompakt nem mozog. |
| Megjelenített szennyezők | `pollutants` | mind | `pm2_5`, `pm10`, `no2`, `o3`, `so2`, `co`, `benzol` |

```yaml
type: custom:magyar-levegominoseg-card
design: kompakt
name: Otthon
pollutants:
  - pm2_5
  - no2
```

## Szenzorok

| Szenzor | Entitásazonosító | Érték |
|---|---|---|
| Levegőminőségi index | `sensor.budapest_teleki_ter_levegominosegi_index` | A hat fokozat egyike |
| PM2,5 | `sensor.budapest_teleki_ter_pm25` | µg/m³ |
| PM10 | `sensor.budapest_teleki_ter_pm10` | µg/m³ |
| Nitrogén-dioxid | `sensor.budapest_teleki_ter_nitrogen_dioxid` | µg/m³ |
| Utolsó mérés | `sensor.budapest_teleki_ter_utolso_meres` | Az utolsó érték ideje |

Az Open-Meteo forrásnál ózon, kén-dioxid és szén-monoxid is van, saját szenzoroknál az, amit kiválasztottál.

**Nálad más lehet az azonosító.** Az első beállításkor választott nyelvből és forrásból készül, és később nem változik. Angolul például `sensor.budapest_teleki_ter_air_quality_index`, saját szenzorokkal `sensor.sajat_szenzorok_levegominosegi_index`.

Az index állapotai és a `level` attribútum értékei:

| Állapot | `level` | Fokozat |
|---|---|---|
| `excellent` | 1 | Kiváló |
| `good` | 2 | Jó |
| `moderate` | 3 | Megfelelő |
| `poor` | 4 | Szennyezett |
| `very_poor` | 5 | Erősen szennyezett |
| `extremely_poor` | 6 | Rendkívül szennyezett |

Az index `dominant_pollutant` attribútuma a fokozatot meghatározó szennyező. A szennyezők szenzorainál a `category` attribútum a saját fokozatuk.

### Automatizálás

Értesítés, ha a levegő legalább „Szennyezett”:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.budapest_teleki_ter_levegominosegi_index
    attribute: level
    above: 3
actions:
  - action: notify.notify
    data:
      message: Szennyezett a levegő, zárd be az ablakokat.
```

## Tudnivalók az adatokról

- A HungaroMet adatai nem validáltak, tájékoztató jellegűek. Az Open-Meteo modell, nem mérés: a két forrás fokozata ugyanabban az órában is eltérhet.
- A PM2,5 és a PM10 fokozata [a hivatalos index szerint](https://legszennyezettseg.met.hu/levegominoseg/informacio/aq-index-tajekoztato) 24 órás átlagból készül. Az érték viszont az utolsó óra mérése, ezért a kettő eltérhet.
- Alapbeállításban az integráció a HungaroMet nyilvános térképének adatszolgáltatását használja, 20 percenként. Ez nem dokumentált API: ha a HungaroMet megváltoztatja, az integrációt frissíteni kell.
- A HungaroMetnél a mérés órája dátum és időzóna nélkül érkezik. Az integráció UTC-ként értelmezi, és magyar időre átváltva mutatja. Ezt a forrás nem dokumentálja, ezért ha egyórás eltérést látsz, jelezd.

## Ha valami nem jó

- **„Nincs adat” egy szennyezőnél:** az állomás épp nem közöl hozzá értéket. Magától megjelenik, amint újra van adat.
- **„Régi adat”:** a forrás több mint 4 órája nem adott újabb értéket. A kártya az utolsót mutatja.
- **„Még nincs fokozat”:** a 24 órás átlaghoz még nincs meg a 18 órányi adat.
- **Az adatforrás nem érhető el:** az integráció magától újra próbálkozik. A fogaskerék ikonnal másik forrást is választhatsz.
- **Más hiba:** nyiss egy [hibajegyet](https://github.com/LouiS22/ha-magyar-levegominoseg/issues), és csatold az integráció ⋮ menüjéből letölthető diagnosztikát.

## Változások

A változatok leírása a [kiadási naplóban](CHANGELOG.md) olvasható.

## Eltávolítás

1. Vedd le a kártyát a műszerfalakról.
2. Töröld az integrációt az Eszközök és szolgáltatások oldalon.
3. Távolítsd el a Marketplace-ben (Home Assistant 2026.10-ig a HACS-ban), ZIP-es telepítésnél pedig így: `sh install.sh --uninstall`
4. Indítsd újra a Home Assistantot.

---

Nem hivatalos projekt, nem áll kapcsolatban a HungaroMettel. Az ikon körvonala: Natural Earth. Licenc: MIT.

---

## English

Hourly air quality at Teleki tér, Budapest, rated on the six levels of the Hungarian index, with a dashboard card. Requires Home Assistant 2026.2 or newer.

1. In **Settings > Marketplace > Add from link**, enter `https://github.com/LouiS22/ha-magyar-levegominoseg` and install it. On Home Assistant 2026.10 or older, add it in HACS under ⋮ > **Custom repositories** as an **Integration**, download it and restart Home Assistant.
2. Add the **Teleki téri levegőminőség** integration and choose **English** in the first step. The default is Hungarian, whatever language Home Assistant uses.
3. Choose a data source: the HungaroMet station (measured), Open-Meteo (CAMS model) or your own sensors in µg/m³ or mg/m³. You can change the language and the source later with the gear icon.
4. Reload the page, then add the card from the **By card** tab.

The card has three designs: Cityscape (`varoskep`), Particles (`reszecskek`) and Compact (`kompakt`). All options are in the card editor.
