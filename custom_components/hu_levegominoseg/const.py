"""Constants for the Hungarian air quality integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "hu_levegominoseg"

API_URL: Final = "https://legszennyezettseg.met.hu/api/terkep"
# A mérőhálózatból kizárólag ezt az egy állomást kérdezi le.
STATION_ID: Final = 88
STATION_NAME: Final = "Budapest Teleki tér"
LATITUDE: Final = 47.492104
LONGITUDE: Final = 19.087778

CONF_SOURCE: Final = "source"
CONF_ENTITIES: Final = "entities"
SOURCE_HUNGAROMET: Final = "hungaromet"
SOURCE_OPEN_METEO: Final = "open_meteo"
SOURCE_ENTITIES: Final = "entities"
SOURCES: Final = (SOURCE_HUNGAROMET, SOURCE_OPEN_METEO, SOURCE_ENTITIES)

ATTRIBUTIONS: Final[dict[str, str]] = {
    SOURCE_HUNGAROMET: (
        "Adatforrás: HungaroMet, Országos Légszennyezettségi Mérőhálózat "
        "(nem validált, tájékoztató jellegű adatok)"
    ),
    SOURCE_OPEN_METEO: (
        "Adatforrás: Open-Meteo.com, CAMS ENSEMBLE modell (számított értékek); "
        "fokozatok a magyar index szerint"
    ),
    SOURCE_ENTITIES: (
        "Adatforrás: saját szenzorok; fokozatok a magyar index szerint"
    ),
}

# A két szolgáltatás óránként közöl új adatot, ennél sűrűbben kár kérdezni.
UPDATE_INTERVALS: Final[dict[str, timedelta]] = {
    SOURCE_HUNGAROMET: timedelta(minutes=20),
    SOURCE_OPEN_METEO: timedelta(minutes=30),
    SOURCE_ENTITIES: timedelta(minutes=5),
}
HISTORY_HOURS: Final = 72

CARD_FILENAME: Final = "magyar-levegominoseg-card.js"
CARD_URL: Final = f"/{DOMAIN}/{CARD_FILENAME}"

# A hivatalos index hat fokozata, a legjobbtól a legrosszabbig.
LEVELS: Final = (
    "excellent",
    "good",
    "moderate",
    "poor",
    "very_poor",
    "extremely_poor",
)

# A szolgáltatás a fokozatot színkóddal adja meg.
LEVEL_COLORS: Final[dict[str, int]] = {
    "#50f0e6": 1,
    "#50ccaa": 2,
    "#f0e641": 3,
    "#ff5050": 4,
    "#960032": 5,
    "#7d2181": 6,
}
NO_DATA_COLOR: Final = "#6f6f6f"

POLLUTANTS: Final = ("pm2_5", "pm10", "no2", "o3", "so2", "co", "benzol")
# Amit a források eleve kínálnak; a saját szenzoroknál a választás dönt.
SOURCE_POLLUTANTS: Final[dict[str, tuple[str, ...]]] = {
    SOURCE_HUNGAROMET: ("pm2_5", "pm10", "no2"),
    SOURCE_OPEN_METEO: ("pm2_5", "pm10", "no2", "o3", "so2", "co"),
}
