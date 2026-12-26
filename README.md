# Teleki téri levegőminőség – Home Assistant

A Budapest Teleki tér mérőállomás óránkénti adatai a HungaroMet mérőhálózatából, saját grafikus kártyával. API-kulcs nem kell. Az adatforrás átállítható, a fokozatok mindig a magyar levegőminőségi index szerint készülnek.

![Városkép](docs/varoskep.webp)

*A Városkép megjelenés. Alatta a Részecskék, majd a Kompakt.*

![Részecskék](docs/reszecskek.webp)

![Kompakt, világos és sötét témában](docs/kompakt.svg)

*A Kompakt fél és teljes szélességben, világos és sötét témában. A jobb felső kártyán ki van kapcsolva a 72 órás sáv.*

## Mit kapsz

- **Kártya**: az aktuális fokozat, az utolsó mérések és 72 órás idősor szennyezőnként. Követi a világos és a sötét témát.
- **Szenzorok**: levegőminőségi index, a forrás által adott szennyezők és az utolsó érték ideje. Automatizálásban is használhatók.

Home Assistant 2026.2 vagy újabb kell hozzá.

## Telepítés

### HACS-szal

1. HACS > ⋮ > **Egyéni tárolók**: add hozzá ezt a címet: `https://github.com/LouiS22/ha-magyar-levegominoseg`, típusa **Integráció**.
2. Keresd meg a **Teleki téri levegőminőség** bejegyzést, és töltsd le.
3. Indítsd újra a Home Assistantot.

### ZIP-ből, a telepítővel

1. Töltsd le a legfrissebb kiadás forráskódját (**Source code, zip**), és csomagold ki a Home Assistant konfigurációs mappájába.
2. A Terminal kiegészítőben futtasd a kicsomagolt mappából a telepítőt, például: `sh /config/ha-magyar-levegominoseg-2.4.0/install.sh`
3. Indítsd újra a Home Assistantot.

### Kézzel

Másold a `custom_components/hu_levegominoseg` mappát a konfigurációs mappád `custom_components` könyvtárába, majd indítsd újra a Home Assistantot.

## Beállítás

1. **Beállítások > Eszközök és szolgáltatások > Integráció hozzáadása > Teleki téri levegőminőség**. Válaszd ki a nyelvet, majd az adatforrást.
2. **Frissítsd az oldalt**: számítógépen Ctrl+F5, telefonon zárd be teljesen, majd nyisd meg újra az alkalmazást.
3. A műszerfalon: **Kártya hozzáadása > Kártya szerint**, és keress rá a **Teleki téri levegőminőség** névre. A kártya magától megtalálja az adatokat, erőforrást nem kell felvenni.

**Nem látod a kártyát a választóban?** Letöltés és újraindítás után az integrációt is hozzá kell adni (1. pont), a kártya csak ezután töltődik be. Ha ez megvan, frissítsd az oldalt. A választó az **Entitás szerint** füllel nyílik meg, a kártya a **Kártya szerint** fülön van.

### Nyelv

A kártya, a szenzorok és a beállító ablakok alapból magyarul jelennek meg, akkor is, ha a Home Assistant angol nyelvű. Az angolt az integráció fogaskerék ikonjával választhatod. A kártyán a **Nyelv / Language** mezővel ettől eltérő nyelv is megadható.

### Adatforrás

Később a fogaskerék ikonnal állíthatod át: **Beállítások > Eszközök és szolgáltatások > Teleki téri levegőminőség**.

| Forrás | Mit ad |
|---|---|
| **HungaroMet** (alap) | A Teleki tér mérőállomásának mért adatai: PM2,5, PM10, NO₂ |
| **Open-Meteo** | A CAMS európai modell számított értékei a Teleki tér környékére (kb. 11 km-es rács): PM2,5, PM10, NO₂, O₃, SO₂, CO. Csak nem kereskedelmi célra ingyenes. |
| **Saját szenzorok** | Bármely Home Assistant-szenzor, amelynek mértékegysége µg/m³ vagy mg/m³ |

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

### Kártya YAML-ban

YAML-ban, a `type` kivételével minden elhagyható:

```yaml
type: custom:magyar-levegominoseg-card
design: varoskep        # vagy: reszecskek, kompakt
name: Otthon
language: hu             # vagy: en
show_pollutants: true
show_history: true
animation: true
pollutants:
  - pm2_5
  - no2
```

### Megjelenés

- **Városkép** (`varoskep`, alapértelmezett): minél szennyezettebb a levegő, annál jobban eltűnik a párában a tér. Világos témában nappal, sötétben éjszaka van. Az idősávon visszahúzva a rajz és a fokozatok az adott órát mutatják.
- **Részecskék** (`reszecskek`): az eredeti változat, szennyezőnkénti idősorral.
- **Kompakt** (`kompakt`): egysoros, csempe méretű kártya. Keskenyen a fokozat látszik, szélesebben a szennyezők is. A `show_pollutants` és a `show_history` itt is működik.

![A Kompakt kártya a hat fokozattal](docs/kompakt-fokozatok.svg)

*A Kompakt a hat fokozattal, kitalált értékekkel.*

### Frissítés az 1.x változatról

Futtasd újra a telepítőt, és indítsd újra a Home Assistantot. Ha korábban más állomást vettél fel, töröld a bejegyzését az Eszközök és szolgáltatások oldalon, utána add hozzá az integrációt.

Az index állapotai: `excellent`, `good`, `moderate`, `poor`, `very_poor`, `extremely_poor`. A `level` attribútum ugyanez számként, 1-től 6-ig. Példa automatizálásra:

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

## Változások

A változatok leírása a [kiadási naplóban](CHANGELOG.md) olvasható.

## Eltávolítás

Töröld az integrációt az Eszközök és szolgáltatások oldalon, majd HACS-ban a letöltést (vagy `sh install.sh --uninstall`), és indítsd újra a Home Assistantot.

---

Nem hivatalos projekt, nem áll kapcsolatban a HungaroMettel. Az ikon körvonala: Natural Earth. Licenc: MIT.

---

**English:** hourly air quality at Teleki tér, Budapest, rated on the six levels of the Hungarian index, with a dashboard card. Install it from HACS as a custom repository (type: Integration), restart Home Assistant, add the **Teleki téri levegőminőség** integration and choose **English** in the first step. Reload the page, then add the card from the **By card** tab.
