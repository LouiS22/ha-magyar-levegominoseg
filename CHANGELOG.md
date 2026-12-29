# Kiadási napló

A 2.2.0 előtti változatok nem jelentek meg a GitHubon, itt csak a teljesség kedvéért szerepelnek.

## 2.4.1 (2026-12-28)

- Az integráció besorolást kapott (időjárás és riasztások, levegőminőség és pollen), a Home Assistant és a HACS új ajánlása szerint.
- A beállító ablakokban minden mező rövid magyarázatot kapott.
- A kártya szerkesztőjéből megnyitható a leírás.
- A leírásba bekerültek a Kompakt kártya képei.

A kártya és a szenzorok működése nem változott.

## 2.4.0 (2026-12-26)

### Újdonságok

- Új, választható megjelenés, a **Kompakt**: egysoros kártya, akkora, mint egy csempe. A kis kép ugyanazt a teret mutatja, mint a Városkép, a pára itt is a fokozatot követi.
- Széles helyen a szennyezők értéke és fokozata is látszik, a legrosszabb elöl. Alul az elmúlt 72 óra fokozatai futnak végig. Mindkettő kikapcsolható.
- Az „Entitás szerint” fül a Városkép mellett a Kompakt kártyát is felajánlja (Home Assistant 2026.6-tól).

### Frissítés

A meglévő kártyák megjelenése nem változik. A Kompaktot a kártya beállításaiban, a **Megjelenés** mezőben választhatod ki.

## 2.3.1 (2026-12-26)

### Változások

- A nitrogén-dioxid szenzor saját ikont kapott (`mdi:smog`) az általános molekula helyett.

## 2.3.0 (2026-12-26)

Választható a magyar és az angol nyelv.

### Újdonságok

- A nyelv az integráció beállításaiban választható. Alapból magyar, akkor is, ha a Home Assistant angolra van állítva.
- A választott nyelv érvényes a kártyára, a szenzorok nevére, a fokozatokra és a beállító ablakokra is.
- A kártyán külön is megadható a nyelv, így egy műszerfalon magyar és angol kártya is lehet.

### Frissítés

- Frissítés után indítsd újra a Home Assistantot, majd töltsd újra az oldalt.
- Ha eddig angolul jelent meg, magyarra vált. Az angolt az integráció fogaskerék ikonjával állíthatod vissza.
- A szenzorok azonosítói nem változnak, az automatizálásaidat nem kell módosítani.

## 2.2.1 (2026-12-26)

Könnyebb megtalálni a kártyát a telepítés után.

### Újdonságok

- Az integráció hozzáadása után üzenet jelzi, hogy frissíteni kell az oldalt, és hol található a kártya.
- Az „Entitás szerint” fülön a Teleki téri állomás bármelyik szenzora felajánlja a kártyát, nem csak a levegőminőségi index. Ehhez Home Assistant 2026.6 vagy újabb kell.

### Dokumentáció

- A README-be bekerült, mit tegyél, ha a kártya nem látszik a kártyaválasztóban.
- A telepítő pontosabb lépéseket ír ki a végén.

### Frissítés

Nincs teendő. Frissítés után indítsd újra a Home Assistantot, majd töltsd újra az oldalt.

## 2.2.0 (2026-12-26)

Az első nyilvános kiadás. Választható adatforrás, minden esetben a magyar levegőminőségi index hat fokozatával.

### Újdonságok

- **Három adatforrás**, az integráció fogaskerék ikonjával bármikor átállítható:
  - HungaroMet: a Teleki tér mérőállomásának mért adatai (alapbeállítás)
  - Open-Meteo: a CAMS európai modell számított értékei a Teleki tér környékére
  - Saját szenzorok a Home Assistantból, µg/m³ vagy mg/m³ mértékegységgel
- Az Open-Meteónál és a saját szenzoroknál az integráció a hivatalos magyar határértékekkel számolja a fokozatot. A PM2,5, a PM10 és a benzol 24 órás átlagból kap fokozatot, legalább 18 órányi adatból.
- A kártya kiírja, melyik forrásból származnak az adatok.
- Ha már van mért érték, de fokozat még nem számolható, a kártya „Még nincs fokozat” feliratot mutat.

### Tudnivalók

- Forrásváltáskor a levegőminőségi index entitása megmarad. Az új forrásban nem szereplő szennyezők szenzorai törlődnek.
- Az Open-Meteo modellt használ, nem mérést, ezért a fokozata eltérhet a mérőállomásétól. Csak nem kereskedelmi célra ingyenes.

## 2.1.0 (2026-12-26)

### Újdonságok

- Új megjelenés, a **Városkép**: egy tér rajza, amelyet annál sűrűbb pára takar, minél szennyezettebb a levegő. Világos témában nappal, sötétben éjszaka van.
- Az idősávon visszahúzva a rajz és a fokozatok az elmúlt 72 óra bármelyik óráját megmutatják.
- A kártya beállításaiban választani lehet a Városkép és az eredeti Részecskék megjelenés között. Az alapértelmezett a Városkép.

## 2.0.0 (2026-12-26)

### Változások

- Az integráció a mérőhálózatból kizárólag a Budapest Teleki tér állomást kérdezi le.
- Megszűnt az állomásválasztás és az országos térkép.
- A kártya magától megtalálja az adatokat, nem kell entitást megadni.

### Frissítés az 1.0.0-ról

Ha más állomást vettél fel, töröld a bejegyzését az Eszközök és szolgáltatások oldalon, majd add hozzá újra az integrációt.

## 1.0.0 (2026-12-26)

### Újdonságok

- Integráció a HungaroMet mérőállomásainak óránkénti adataival, beállító varázslóval.
- Grafikus kártya az aktuális fokozattal, 72 órás idősorral és országos térképpel.
- Telepítő parancsfájl és HACS-támogatás.
