"""End-to-end tests inside Home Assistant."""

import json
from pathlib import Path

import pytest
from pytest_homeassistant.common import MockConfigEntry

from homeassistant import config_entries
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

import custom_components.hu_levegominoseg as integration
from custom_components.hu_levegominoseg.const import (
    API_URL,
    CARD_URL,
    DOMAIN,
    STATION_ID,
    STATION_NAME,
)

from custom_components.hu_levegominoseg.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.hu_levegominoseg.open_meteo import API_URL as METEO_URL

from .conftest import load

URL = f"{API_URL}/{STATION_ID}"


async def _setup(hass, unique_id=str(STATION_ID), options=None):
    entry = MockConfigEntry(
        domain=DOMAIN, title=STATION_NAME, unique_id=unique_id, options=options or {}
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _start_flow(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


async def test_flow_creates_the_single_entry(hass, feed) -> None:
    result = await _start_flow(hass)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"language": "hu"}
    )
    assert result["step_id"] == "source_hu"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"source": "hungaromet"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == STATION_NAME

    result = await _start_flow(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_flow_recovers_from_outage(hass, feed) -> None:
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"language": "en"}
    )
    feed.clear_requests()
    feed.get(URL, status=503)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"source": "hungaromet"}
    )
    assert result["errors"] == {"base": "cannot_connect_en"}


async def test_sensors_and_only_one_url(hass, feed) -> None:
    entry = await _setup(hass)
    registry = er.async_get(hass)

    def state(key):
        entity_id = registry.async_get_entity_id("sensor", DOMAIN, f"88_{key}")
        return hass.states.get(entity_id)

    index = state("index")
    assert index.state == "good"
    assert index.attributes["dominant_pollutant"] == "pm2_5"
    assert len(index.attributes["pollutants"]["pm2_5"]["history"]) == 72
    assert state("no2").state == "19.8"
    assert state("no2").attributes["category"] == "excellent"
    assert state("pm10").state == "unknown"
    assert state("measured_at").state != "unknown"
    assert len(er.async_entries_for_config_entry(registry, entry.entry_id)) == 5
    # Más állomást soha nem kérdez le.
    assert {str(call[1]) for call in feed.mock_calls} == {URL}

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_entry_of_other_station_is_refused(hass, feed) -> None:
    entry = await _setup(hass, unique_id="39")
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert not feed.mock_calls


async def test_outage_retries(hass, feed) -> None:
    feed.clear_requests()
    feed.get(URL, status=500)
    assert (await _setup(hass)).state is ConfigEntryState.SETUP_RETRY


async def test_card_is_served(hass, feed, hass_client_no_auth) -> None:
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()
    response = await (await hass_client_no_auth()).get(CARD_URL)
    assert response.status == 200
    assert "magyar-levegominoseg-card" in await response.text()


def _scripts(hass):
    """Return the scripts of the card that every page loads."""
    return [url for url in hass.data[DATA_EXTRA_MODULE_URL].urls if DOMAIN in url]


async def test_card_follows_the_entry(hass, feed) -> None:
    entry = await _setup(hass)
    version = (await async_get_integration(hass, DOMAIN)).version
    assert _scripts(hass) == [f"{CARD_URL}?v={version}"]
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert len(_scripts(hass)) == 1
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert _scripts(hass) == []


async def test_card_loads_during_outage(hass, aioclient_mock) -> None:
    aioclient_mock.get(URL, status=500)
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert len(_scripts(hass)) == 1
    await hass.config_entries.async_remove(entry.entry_id)
    assert _scripts(hass) == []


async def _options(hass, entry, language="hu"):
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["step_id"] == "init"
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"language": language}
    )
    assert flow["step_id"] == f"source_{language}"
    return flow


def _keys(hass, entry) -> set[str]:
    entries = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    return {e.unique_id.removeprefix("88_") for e in entries} - {"index", "measured_at"}


def _index(hass):
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, "88_index")
    return hass.states.get(entity_id)


@pytest.fixture
def meteo(feed):
    """Serve the stored model values, shifted to the present."""
    payload = load("open_meteo.json")
    now = int(dt_util.utcnow().timestamp()) // 3600 * 3600
    payload["hourly"]["time"] = [now + 3600 * (i - 106) for i in range(120)]
    feed.get(METEO_URL, json=payload)
    return feed


async def test_switch_source_and_back(hass, meteo) -> None:
    entry = await _setup(hass)
    assert _keys(hass, entry) == {"pm2_5", "pm10", "no2"}
    assert _index(hass).attributes["source"] == "hungaromet"
    entity_id = _index(hass).entity_id

    flow = await _options(hass, entry)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"source": "open_meteo"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    index = _index(hass)
    assert index.entity_id == entity_id
    assert index.state == "poor"
    assert index.attributes["source"] == "open_meteo"
    assert "magyar index" in index.attributes["attribution"]
    assert _keys(hass, entry) == {"pm2_5", "pm10", "no2", "o3", "so2", "co"}

    flow = await _options(hass, entry)
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"source": "hungaromet"}
    )
    await hass.async_block_till_done()
    assert _index(hass).state == "good"
    assert _keys(hass, entry) == {"pm2_5", "pm10", "no2"}


async def test_unreachable_source_keeps_the_old_one(hass, feed) -> None:
    entry = await _setup(hass)
    feed.get(METEO_URL, status=500)
    flow = await _options(hass, entry)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"source": "open_meteo"}
    )
    assert result["errors"] == {"base": "cannot_connect_hu"}
    assert _index(hass).attributes["source"] == "hungaromet"


UNIT = {"unit_of_measurement": "µg/m³"}


async def test_own_sensors(hass, feed) -> None:
    entry = await _setup(hass)
    own_id = _index(hass).entity_id
    hass.states.async_set("sensor.no2", "95", UNIT)
    hass.states.async_set("sensor.co", "5", {"unit_of_measurement": "mg/m³"})
    hass.states.async_set("sensor.ppb", "12", {"unit_of_measurement": "ppb"})

    flow = await _options(hass, entry)
    configure = hass.config_entries.options.async_configure
    result = await configure(flow["flow_id"], {"source": "entities"})
    assert result["step_id"] == "entities_hu"
    result = await configure(flow["flow_id"], {})
    assert result["errors"] == {"base": "no_entities_hu"}
    result = await configure(
        flow["flow_id"], {"no2": own_id, "o3": "sensor.ppb", "so2": "sensor.nincs"}
    )
    assert result["errors"] == {
        "no2": "own_entity_hu",
        "o3": "wrong_unit_hu",
        "so2": "entity_not_found_hu",
    }
    result = await configure(
        flow["flow_id"], {"no2": "sensor.no2", "co": "sensor.co"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    index = _index(hass)
    assert index.state == "moderate"
    assert index.attributes["dominant_pollutant"] == "no2"
    assert index.attributes["pollutants"]["co"]["value"] == 5000
    assert index.attributes["pollutants"]["co"]["level"] == 2
    assert _keys(hass, entry) == {"no2", "co"}


async def test_own_sensor_arriving_late(hass, feed) -> None:
    await _setup(
        hass, options={"source": "entities", "entities": {"no2": "sensor.no2"}}
    )
    assert _index(hass).state == "unknown"
    hass.states.async_set("sensor.no2", "20", UNIT)
    await hass.async_block_till_done()
    assert _index(hass).state == "excellent"


async def test_own_sensors_use_recorded_hours(recorder_mock, hass, feed) -> None:
    from datetime import timedelta

    from homeassistant.components.recorder.models import (
        StatisticData,
        StatisticMeanType,
        StatisticMetaData,
    )
    from homeassistant.components.recorder.statistics import async_import_statistics
    from pytest_homeassistant.components.recorder.common import (
        async_wait_recording_done,
    )

    hour = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    async_import_statistics(
        hass,
        StatisticMetaData(
            has_sum=False,
            mean_type=StatisticMeanType.ARITHMETIC,
            name=None,
            source="recorder",
            statistic_id="sensor.pm25",
            unit_class=None,
            unit_of_measurement="µg/m³",
        ),
        [
            StatisticData(start=hour - timedelta(hours=i), mean=60.0)
            for i in range(1, 31)
        ],
    )
    await async_wait_recording_done(hass)
    hass.states.async_set("sensor.pm25", "8", UNIT)
    await _setup(
        hass, options={"source": "entities", "entities": {"pm2_5": "sensor.pm25"}}
    )
    reading = _index(hass).attributes["pollutants"]["pm2_5"]
    # A pillanatnyi érték alacsony, a 24 órás átlag viszont (23·60+8)/24 = 57,8.
    assert reading["value"] == 8
    assert reading["level"] == 5
    assert reading["history"] == "0" * 58 + "5" * 14


async def test_hungarian_by_default_on_english_home_assistant(hass, feed) -> None:
    assert hass.config.language == "en"
    entry = await _setup(hass)
    index = _index(hass)
    assert index.name == "Budapest Teleki tér Levegőminőségi index"
    assert index.entity_id == "sensor.budapest_teleki_ter_levegominosegi_index"
    assert index.attributes["attribution"].startswith("Adatforrás")
    registry = er.async_get(hass)
    assert registry.async_get(index.entity_id).translation_key == "index_hu"

    flow = await _options(hass, entry, "en")
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"source": "hungaromet"}
    )
    await hass.async_block_till_done()
    assert _index(hass).entity_id == index.entity_id
    assert _index(hass).name == "Budapest Teleki tér Air quality index"
    assert registry.async_get(index.entity_id).translation_key == "index_en"


def test_both_files_hold_both_languages() -> None:
    import json
    from pathlib import Path

    folder = Path("custom_components/hu_levegominoseg/translations")
    hu, en = (json.loads((folder / f"{x}.json").read_text("utf-8")) for x in ("hu", "en"))
    for part in ("options", "selector", "entity", "exceptions"):
        assert hu[part] == en[part]
    for part in ("step", "error", "create_entry"):
        assert hu["config"][part] == en["config"][part]
    names = en["entity"]["sensor"]
    assert names["index_hu"]["state"]["extremely_poor"] == "Rendkívül szennyezett"
    assert names["index_en"]["state"]["extremely_poor"] == "Extremely poor"
    assert {k[:-3] for k in names if k.endswith("_hu")} == {
        k[:-3] for k in names if k.endswith("_en")
    }


async def test_setup_with_own_sensors_in_english(hass, feed) -> None:
    hass.states.async_set("sensor.no2", "95", UNIT)
    flow = await _start_flow(hass)
    configure = hass.config_entries.flow.async_configure
    result = await configure(flow["flow_id"], {"language": "en"})
    assert result["step_id"] == "source_en"
    result = await configure(flow["flow_id"], {"source": "entities"})
    assert result["step_id"] == "entities_en"
    result = await configure(flow["flow_id"], {})
    assert result["errors"] == {"base": "no_entities_en"}
    result = await configure(flow["flow_id"], {"no2": "sensor.no2"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == {
        "language": "en",
        "source": "entities",
        "entities": {"no2": "sensor.no2"},
    }
    await hass.async_block_till_done()
    assert _index(hass).state == "moderate"


async def test_chosen_sensors_survive_a_source_change(hass, meteo) -> None:
    chosen = {"no2": "sensor.no2"}
    entry = await _setup(hass, options={"source": "entities", "entities": chosen})
    flow = await _options(hass, entry)
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"source": "open_meteo"}
    )
    await hass.async_block_till_done()
    assert entry.options["source"] == "open_meteo"
    assert entry.options["entities"] == chosen


async def test_unusable_own_sensors(hass, feed) -> None:
    hass.states.async_set("sensor.no2", "nem szám", UNIT)
    hass.states.async_set("sensor.o3", "12", {"unit_of_measurement": "ppb"})
    await _setup(
        hass,
        options={
            "source": "entities",
            "entities": {"no2": "sensor.no2", "o3": "sensor.o3"},
        },
    )
    assert _index(hass).state == "unknown"


async def test_station_gone_retries(hass, aioclient_mock) -> None:
    aioclient_mock.get(URL, json={"data": []})
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_diagnostics(hass, feed) -> None:
    entry = await _setup(hass)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["source"] == "hungaromet"
    assert result["last_update_success"] is True
    assert result["data"]["station_id"] == STATION_ID


def test_every_field_is_explained() -> None:
    folder = Path(integration.__file__).parent / "translations"
    for name in ("hu", "en"):
        texts = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
        for flow in ("config", "options"):
            for step in texts[flow]["step"].values():
                assert step["data"].keys() == step["data_description"].keys()
