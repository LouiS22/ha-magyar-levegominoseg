# Kiadási napló

## 1.0.0 (2026-12-31)

A Budapest Teleki tér mérőállomás levegőminősége a Home Assistantban, saját grafikus kártyával.

### Adatok

- **Három adatforrás**, bármikor átállítható:
  - HungaroMet: a mérőállomás mért adatai (alapbeállítás)
  - Open-Meteo: a CAMS európai modell számított értékei a Teleki tér környékére
  - Saját szenzorok a Home Assistantból, µg/m³ vagy mg/m³ mértékegységgel
- Mindegyik forrásnál a magyar levegőminőségi index hat fokozata látszik.
- Szenzorok az indexhez, a szennyezőkhöz és az utolsó mérés idejéhez, automatizáláshoz is.

### Kártya

- **Három megjelenés:** Városkép (alapbeállítás), Részecskék és az egysoros Kompakt.
- Az elmúlt 72 óra fokozatai idősávon.
- Világos és sötét téma, beállítás a kártya szerkesztőjében.

### Nyelv

- Magyar és angol. Alapból magyar, akkor is, ha a Home Assistant angolra van állítva.

### Ha korábban 2.x változatot használtál

A számozás újraindult: az 1.0.0 újabb, mint a 2.4.1. A HACS ezt nem ajánlja fel frissítésként, ezért a Teleki téri levegőminőség ⋮ menüjében töltsd le újra, és válaszd az 1.0.0-t. Utána indítsd újra a Home Assistantot. A szenzoraid, a kártyáid és a beállításaid megmaradnak.
