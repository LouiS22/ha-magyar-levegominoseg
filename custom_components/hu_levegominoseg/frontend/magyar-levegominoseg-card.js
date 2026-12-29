/**
 * Teleki téri levegőminőség kártya – Home Assistant
 * A hu_levegominoseg integráció része, külön telepíteni nem kell.
 */
(() => {
  "use strict";

  const TYPE = "magyar-levegominoseg-card";
  const DOMAIN = "hu_levegominoseg";
  const ORDER = ["pm2_5", "pm10", "no2", "o3", "so2", "co", "benzol"];
  const DAILY_MEAN = new Set(["pm2_5", "pm10", "benzol"]);
  const DESIGNS = ["varoskep", "reszecskek", "kompakt"];
  const HOUR = 3600000;
  const TZ = "Europe/Budapest";

  const TEXT = {
    hu: {
      levels: ["Kiváló", "Jó", "Megfelelő", "Szennyezett", "Erősen szennyezett", "Rendkívül szennyezett"],
      noData: "Nincs adat",
      unrated: "Még nincs fokozat",
      missing: "Előbb add hozzá a Teleki téri levegőminőség integrációt az Eszközök és szolgáltatások oldalon.",
      unavailable: "A mérőhálózat most nem érhető el. A kártya magától frissül, amint újra jön adat.",
      measured: "Mérés: {t}",
      stale: "Régi adat: {t}",
      allBest: "Minden szennyező a legjobb sávban van.",
      drives: "A fokozatot a {p} határozza meg.",
      dailyNote: "{p}: a szám a legutóbbi érték, a fokozat 24 órás átlagból készül.",
      sources: {
        hungaromet: "HungaroMet, nem validált adatok",
        open_meteo: "Open-Meteo, CAMS ENSEMBLE modell, számított adatok",
        entities: "Saját szenzorok",
      },
      scale: "Fokozatok a magyar index szerint.",
      modelled: "Számítás: {t}",
      reading: "Érték: {t}",
      designs: { varoskep: "Városkép", reszecskek: "Részecskék", kompakt: "Kompakt" },
      timeline: "Időpont az elmúlt 72 órában",
      strips: "Az elmúlt 72 óra fokozatai óránként",
      and: " és ",
      names: { pm2_5: "PM2,5 szálló por", pm10: "PM10 szálló por", no2: "Nitrogén-dioxid", o3: "Ózon", so2: "Kén-dioxid", co: "Szén-monoxid", benzol: "Benzol" },
      form: {
        name: "Cím", language: "Nyelv / Language", show_history: "72 órás idősor",
        show_pollutants: "Szennyezők listája", animation: "Mozgás", design: "Megjelenés", pollutants: "Megjelenített szennyezők",
      },
      help: {
        design: "Üresen hagyva a Városkép látszik.", name: "Üresen hagyva az állomás neve látszik.", language: "Üresen hagyva az integrációban választott nyelv.",
        pollutants: "Üresen hagyva minden szennyező látszik.",
      },
      cardName: "Teleki téri levegőminőség",
      cardDesc: "A Teleki tér levegőminősége a magyar index szerint, 72 órás idősorral.",
    },
    en: {
      levels: ["Excellent", "Good", "Moderate", "Poor", "Very poor", "Extremely poor"],
      noData: "No data",
      unrated: "Not rated yet",
      missing: "Add the Teleki tér air quality integration under Devices & services first.",
      unavailable: "The network can't be reached right now. The card updates by itself once data returns.",
      measured: "Measured {t}",
      stale: "Old data: {t}",
      allBest: "Every pollutant is in the best band.",
      drives: "{p} sets the category.",
      dailyNote: "{p}: the number is the latest value, the category is based on a 24-hour mean.",
      sources: {
        hungaromet: "HungaroMet, unvalidated data",
        open_meteo: "Open-Meteo, CAMS ENSEMBLE model, calculated data",
        entities: "My own sensors",
      },
      scale: "Rated on the Hungarian index.",
      modelled: "Calculated {t}",
      reading: "Value from {t}",
      designs: { varoskep: "Cityscape", reszecskek: "Particles", kompakt: "Compact" },
      timeline: "Time within the past 72 hours",
      strips: "Hourly categories over the past 72 hours",
      and: " and ",
      names: { pm2_5: "PM2.5", pm10: "PM10", no2: "Nitrogen dioxide", o3: "Ozone", so2: "Sulphur dioxide", co: "Carbon monoxide", benzol: "Benzene" },
      form: {
        name: "Title", language: "Nyelv / Language", show_history: "72-hour history",
        show_pollutants: "Pollutant list", animation: "Motion", design: "Design", pollutants: "Pollutants to show",
      },
      help: {
        design: "Leave empty to use Cityscape.", name: "Leave empty to use the station name.", language: "Leave empty to use the language chosen in the integration.",
        pollutants: "Leave empty to show every pollutant.",
      },
      cardName: "Teleki tér air quality",
      cardDesc: "Air quality at Teleki tér on the Hungarian index, with a 72-hour history.",
    },
  };
  /** A kártya saját beállítása, aztán az integrációé, végül a magyar. A HA nyelve nem számít. */
  const pickLang = (config, hass, id) =>
    // Az integráció nyelvét az entitás fordítási kulcsa árulja el, akkor is, ha épp nem elérhető.
    [config?.language, hass?.entities?.[id]?.translation_key?.split("_").at(-1)].find((l) => TEXT[l]) ?? "hu";
  // A szerkesztő űrlapja nem kapja meg a kártya beállításait, ezért megjegyezzük.
  let formLanguage = null;
  const fill = (s, v) => s.replace(/\{(\w+)\}/g, (_, k) => v[k] ?? "");
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
  const formula = (key, lang) => ({
    pm2_5: `PM<sub>${lang === "hu" ? "2,5" : "2.5"}</sub>`, pm10: "PM<sub>10</sub>", no2: "NO<sub>2</sub>",
    o3: "O<sub>3</sub>", so2: "SO<sub>2</sub>", co: "CO", benzol: lang === "hu" ? "Benzol" : "Benzene",
  })[key];

  // Három rétegben sodródó részecskék; a sűrűségük a fokozatot követi.
  const DENSITY = [0, 9, 20, 40, 70, 110, 160];
  function particles(level) {
    let seed = 7;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    return [0, 1, 2].map((layer) => {
      const count = Math.round(DENSITY[level] / 3) + (layer === 0 ? 1 : 0);
      let dots = "";
      for (let i = 0; i < count; i++) {
        const x = rnd() * 600, y = rnd() * 300, r = 2.4 + layer * 1.8 + rnd() * 2.4;
        for (const off of [0, 600]) dots += `<circle cx="${(x + off).toFixed(1)}" cy="${y.toFixed(1)}" r="${r.toFixed(1)}"/>`;
      }
      return `<svg class="p p${layer}" viewBox="0 0 1200 300" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><radialGradient id="g${layer}"><stop offset="0" class="s"/><stop offset=".35" class="s" stop-opacity=".7"/><stop offset="1" class="s" stop-opacity="0"/></radialGradient></defs><g fill="url(#g${layer})">${dots}</g></svg>`;
    }).join("");
  }

  /** Az összesített fokozat óránként: a legrosszabb szennyező dönt. */
  function overall(all) {
    const lines = Object.values(all).map((p) => p.history);
    const n = Math.max(0, ...lines.map((h) => h.length));
    return Array.from({ length: n }, (_, i) => Math.max(0, ...lines.map((h) => Number(h[i - (n - h.length)]) || 0)));
  }

  const BAR = [0, 6, 9.6, 13.2, 16.8, 20.4, 24];
  function strip(history) {
    const paths = Array(7).fill("");
    [...history].forEach((c, i) => {
      const level = Number(c) || 0;
      const h = level ? BAR[level] : 1.6;
      paths[level] += `M${i + 0.14} 24v-${h}h.72v${h}z`;
    });
    return `<svg class="strip" viewBox="0 0 ${history.length || 1} 24" preserveAspectRatio="none" aria-hidden="true">${
      paths.map((d, l) => (d ? `<path class="l${l}" d="${d}"/>` : "")).join("")}</svg>`;
  }

  const CSS = `
    :host { display: block; height: 100%; container-type: inline-size;
      --l1: #1fbfb5; --l2: #2a9c7f; --l3: #d6b400; --l4: #ee4343; --l5: #960032; --l6: #7d2181;
      --ink: var(--primary-text-color, #1c1c1c); --soft: var(--secondary-text-color, #5f6368);
      --face: var(--ha-card-background, var(--card-background-color, #fff)); }
    :host([dark]) { --l1: #50f0e6; --l2: #50ccaa; --l3: #f0e641; --l4: #ff5f5f; --l5: #d81e5b; --l6: #b04fb8; }
    ha-card { height: 100%; box-sizing: border-box; overflow: hidden; color: var(--ink); display: flex; flex-direction: column; }
    button { all: unset; box-sizing: border-box; cursor: pointer; }
    button:focus-visible, svg:focus-visible, a:focus-visible { outline: 2px solid var(--primary-color, #03a9f4); outline-offset: 2px; border-radius: 6px; }
    sub { font-size: .72em; line-height: 0; vertical-align: -.22em; }
    .msg { padding: 24px 20px; line-height: 1.5; color: var(--soft); }
    .msg b { display: block; color: var(--ink); font-weight: 600; margin-bottom: 4px; }
    .l0 { fill: color-mix(in srgb, var(--soft) 45%, transparent); }
    .l1 { fill: var(--l1); } .l2 { fill: var(--l2); } .l3 { fill: var(--l3); }
    .l4 { fill: var(--l4); } .l5 { fill: var(--l5); } .l6 { fill: var(--l6); }

    .air { position: relative; overflow: hidden; display: grid; gap: 4px 12px;
      background: linear-gradient(180deg, color-mix(in srgb, var(--tone) var(--haze), var(--face)), color-mix(in srgb, var(--tone) 5%, var(--face))); }
    .p { position: absolute; top: 0; left: 0; height: 100%; width: 200%; min-width: 1200px; pointer-events: none; }
    .s { stop-color: var(--tone); }
    .p0 { opacity: .55; animation: drift 150s linear infinite; }
    .p1 { opacity: .38; animation: drift 105s linear infinite; }
    .p2 { opacity: .24; animation: drift 70s linear infinite; }
    @keyframes drift { to { transform: translateX(-50%); } }
    .still .p { animation: none; }
    @media (prefers-reduced-motion: reduce) { .p { animation: none; } }

    .now { position: relative; padding: 18px 20px 12px; display: flex; flex-direction: column; min-width: 0; }
    .place { font-size: 16px; font-weight: 500; line-height: 1.3; }
    .when { font-size: 13px; color: var(--soft); margin-top: 2px; }
    .when.old { color: var(--error-color, #c62828); font-weight: 500; }
    .word { font-size: clamp(30px, 11cqi, 46px); font-weight: 600; letter-spacing: -.02em; line-height: 1.05; margin: 18px 0 12px; text-wrap: balance; }
    .word.long { font-size: clamp(26px, 8.4cqi, 36px); }
    .steps { display: flex; gap: 4px; align-items: flex-end; height: 14px; max-width: 220px; }
    .steps i { flex: 1; height: 5px; border-radius: 2px; background: color-mix(in srgb, var(--ink) 16%, transparent); }
    .steps i.on { height: 14px; background: var(--tone); }
    .why { font-size: 14px; line-height: 1.4; margin-top: 12px; }

    .key { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 5px; }
    .rows { padding: 10px 20px 0; position: relative; touch-action: pan-y; }
    .row { display: grid; grid-template-columns: 58px 92px minmax(0, 1fr); align-items: center; min-height: 40px; }
    .row.flat { grid-template-columns: 1fr auto auto; gap: 14px; }
    .sub { font-size: 15px; font-weight: 500; padding: 9px 0; }
    .val { font-size: 15px; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .val small { font-size: 12px; color: var(--soft); }
    .val.cat { font-size: 12.5px; white-space: normal; line-height: 1.2; padding-right: 8px; }
    .chip { font-size: 13px; color: var(--soft); }
    .strip { display: block; width: 100%; height: 24px; }
    .axis { position: relative; height: 22px; margin-left: 150px; font-size: 12px; color: var(--soft); }
    .axis span { position: absolute; top: 3px; white-space: nowrap; }
    .lines { position: absolute; left: 170px; right: 20px; top: 10px; bottom: 22px; pointer-events: none; }
    .lines i { position: absolute; top: 0; bottom: 0; border-left: 1px solid color-mix(in srgb, var(--ink) 15%, transparent); }
    .lines i.cur { border-color: var(--ink); }
    .foot { padding: 8px 20px 14px; font-size: 12px; line-height: 1.45; color: var(--soft); margin-top: auto; }
    .foot a { color: inherit; }
    .only { padding-bottom: 6px; }

    .data { display: flex; flex-direction: column; flex: 1; min-width: 0; }
    @container (min-width: 600px) {
      ha-card.split { display: grid; grid-template-columns: minmax(0, 4fr) minmax(0, 6fr); }
      .split .air { align-content: center; }
      .split .rows { padding-top: 16px; }
      .word { font-size: 46px; } .word.long { font-size: 32px; }
    }
    @container (max-width: 330px) {
      .row { grid-template-columns: 52px 80px minmax(0, 1fr); }
      .axis { margin-left: 132px; } .lines { left: 152px; }
    }`;

  // ── Városkép ──────────────────────────────────────────────────────────
  // Saját rajz egy pesti térről. Minden ház ugyanabból a magból épül, így
  // minden betöltéskor ugyanazt a várost látni.
  const CITY = (() => {
    let seed = 41;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const between = (a, b) => a + rnd() * (b - a);
    const n = (v) => Math.round(v * 10) / 10;
    const W = 1200, G = 200;

    // Távoli dombok és tornyok
    let far = `M0 ${G}V128`;
    for (let x = 0; x <= W; x += 60) far += `S${x + 20} ${n(118 - 14 * Math.sin(x / 95) - 9 * Math.sin(x / 41))} ${x + 60} ${n(122 - 14 * Math.sin((x + 60) / 95))}`;
    far += `V${G}z`;
    let towers = "";
    for (const [x, h, w] of [[118, 62, 9], [402, 50, 8], [655, 74, 10], [676, 74, 10], [905, 56, 9], [1090, 66, 9]]) {
      towers += `M${x} ${G}V${132 - h * 0.45}l${w / 2} ${-h * 0.42}l${w / 2} ${h * 0.42}V${G}z`;
    }
    let blocks = "";
    for (let x = -10; x < W;) {
      const w = between(26, 52), h = between(66, 92);
      blocks += `M${n(x)} ${G}v${n(-h)}h${n(w)}v${n(h)}z`;
      x += w + between(-4, 10);
    }

    // Bérházak: párkány, tető, kémény, ablaksorok
    let roofs = "", chimneys = "", dark = "", lit = "", trim = "", doors = "";
    const walls = ["", "", ""];
    for (let x = -14, i = 0; x < W; i++) {
      const cols = 3 + Math.floor(rnd() * 3), floors = 3 + Math.floor(rnd() * 2);
      const w = cols * 11 + 7, h = floors * 14 + 10, top = G - 12 - h, roof = between(6, 11);
      walls[i % 3] += `M${n(x)} ${G}V${top}h${w}V${G}z`;
      roofs += `M${n(x - 1.5)} ${top}l${n(roof * 0.8)} ${n(-roof)}H${n(x + w + 1.5 - roof * 0.8)}l${n(roof * 0.8)} ${n(roof)}z`;
      trim += `M${n(x - 1.5)} ${top}h${w + 3}v2h${-w - 3}z`;
      const cx = x + between(9, w - 12);
      chimneys += `M${n(cx)} ${n(top - roof + 1)}v-7h4.5v7z`;
      for (let f = 0; f < floors; f++) for (let c = 0; c < cols; c++) {
        const d = `M${n(x + 6 + c * 11)} ${n(top + 7 + f * 14)}h5.5v8h-5.5z`;
        if (rnd() < 0.42) lit += d; else dark += d;
      }
      doors += `M${n(x + w / 2 - 3.5)} ${G}v-9a3.5 3.5 0 0 1 7 0v9z`;
      x += w;
    }

    // A tér: fák, lámpák, padok
    let trunks = "", crowns = "", crowns2 = "", lamps = "", bulbs = "", benches = "";
    for (let x = 14, i = 0; x < W; x += between(30, 58), i++) {
      const s = between(0.8, 1.25), y = G - 5, px = n(x);
      trunks += `M${n(x - 1)} ${y}v${n(-15 * s)}h2v${n(15 * s)}z`;
      const blob = (dx, dy, r) => `M${n(x + dx * s - r * s)} ${n(y - dy * s)}a${n(r * s)} ${n(r * s)} 0 1 0 ${n(2 * r * s)} 0a${n(r * s)} ${n(r * s)} 0 1 0 ${n(-2 * r * s)} 0z`;
      if (i % 3 === 2) crowns2 += `M${px} ${n(y - 34 * s)}l${n(8 * s)} ${n(27 * s)}h${n(-16 * s)}z`;
      else crowns += blob(0, 22, 9) + blob(-6, 17, 6.5) + blob(6, 17, 6.5);
    }
    for (let x = 44; x < W; x += 88) {
      lamps += `M${x} ${G - 4}v-27h1.4v27z`;
      bulbs += `<circle cx="${x + 0.7}" cy="${G - 33}" r="2.6"/>`;
      benches += `M${x + 12} ${G - 5}v-5h15v5h-1.6v-3h-11.8v3z`;
    }
    const layer = (cls, d) => `<path class="${cls}" d="${d}"/>`;
    const fog = (k) => `<rect class="fog f${k}" x="0" y="-400" width="${W}" height="620"/>`;
    let stars = "";
    for (let i = 0; i < 60; i++) stars += `<circle cx="${n(rnd() * W)}" cy="${n(between(-40, 88))}" r="${n(between(0.4, 1))}"/>`;
    return `<svg class="town" viewBox="0 0 ${W} ${G}" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
      <linearGradient id="mist" x2="0" y2="1" gradientUnits="objectBoundingBox" x1="0" y1="0"><stop offset=".45" class="m" stop-opacity=".62"/><stop offset=".8" class="m"/></linearGradient>
      <g class="stars">${stars}</g><circle class="disc" cx="690" cy="34" r="15"/>
      ${layer("hill", far)}${fog(1)}${layer("far", blocks + towers)}${fog(2)}
      ${walls.map((d, i) => layer(`w${i}`, d)).join("")}${layer("roof", chimneys + roofs)}${layer("trim", trim)}
      ${layer("dark", dark)}${layer("lit", lit)}${layer("door", doors)}${fog(3)}
      <rect class="park" x="0" y="${G - 5}" width="${W}" height="8"/>
      ${layer("trunk", trunks + lamps + benches)}${layer("crown", crowns)}${layer("fir", crowns2)}<g class="bulb">${bulbs}</g>${fog(4)}</svg>`;
  })();

  // Fokozatonként az égbolt, a pára színe és sűrűsége (hátulról előre).
  const AIR = {
    day: [
      ["#dfe3e6", "#f3f4f5", "#e4e7e9", 0.45, 0.3, 0.12, 0],
      ["#9fdcf0", "#e6f7f8", "#dff5f5", 0.12, 0.04, 0, 0],
      ["#abdcd9", "#e9f6ee", "#dff0e6", 0.42, 0.24, 0.06, 0],
      ["#e6dc9a", "#f8f2d6", "#f0e7bd", 0.68, 0.5, 0.24, 0.05],
      ["#e9ab98", "#f7dccf", "#eec3b2", 0.84, 0.7, 0.46, 0.14],
      ["#cf9299", "#ecc9c6", "#dcaaaa", 0.94, 0.84, 0.64, 0.28],
      ["#b497bd", "#dcc6dc", "#c7abc9", 0.98, 0.93, 0.8, 0.42],
    ],
    night: [
      ["#1c2126", "#2a3036", "#2c3238", 0.45, 0.3, 0.12, 0],
      ["#0b1e33", "#17425a", "#1b4a60", 0.12, 0.04, 0, 0],
      ["#0c2430", "#1b4b4c", "#1f504f", 0.42, 0.24, 0.06, 0],
      ["#26220f", "#5a4d1c", "#5d5122", 0.66, 0.48, 0.24, 0.06],
      ["#33150f", "#74352a", "#743a2f", 0.82, 0.68, 0.46, 0.16],
      ["#2e0a18", "#661b35", "#692239", 0.92, 0.82, 0.62, 0.3],
      ["#210d2a", "#4d2459", "#51295c", 0.97, 0.92, 0.78, 0.42],
    ],
  };

  const CITY_CSS = `
    ha-card.city, ha-card.mini { --w0: #d9b38c; --w1: #c98f70; --w2: #e3cda4; --roof: #8d5442; --trimc: #f3e6cf; --glass: #6d7f8c; --lamp: #6d7f8c;
      --hillc: #a8c4c0; --farc: #a9b4bb; --green: #5f9a63; --firc: #3f7d5c; --wood: #5b4a3f; --lawn: #7fae72; --disc: #fff3c4; }
    :host([dark]) ha-card.city, :host([dark]) ha-card.mini { --w0: #3f3a44; --w1: #37323e; --w2: #48424b; --roof: #251f2b; --trimc: #5a5360; --glass: #232833; --lamp: #ffd27a;
      --hillc: #16303a; --farc: #1d3440; --green: #21453a; --firc: #193a33; --wood: #14181c; --lawn: #1d3a30; --disc: #f4efdc; }
    .scene { position: relative; overflow: hidden; height: 268px; background: linear-gradient(180deg, var(--sky1), var(--sky2)); transition: background .25s; }
    .town { position: absolute; inset: 0; width: 100%; height: 100%; }
    .hill { fill: var(--hillc); } .far { fill: var(--farc); }
    .w0 { fill: var(--w0); } .w1 { fill: var(--w1); } .w2 { fill: var(--w2); }
    .roof { fill: var(--roof); } .trim { fill: var(--trimc); } .dark, .door { fill: var(--glass); } .lit { fill: var(--lamp); }
    .trunk { fill: var(--wood); } .crown { fill: var(--green); } .fir { fill: var(--firc); } .park { fill: var(--lawn); }
    .bulb { fill: var(--disc); } .disc { fill: var(--disc); opacity: var(--clear); } .stars { fill: #fff; opacity: 0; }
    :host([dark]) .stars { opacity: calc(var(--clear) * .8); }
    .fog { fill: url(#mist); transition: opacity .25s; } .m { stop-color: var(--fog); }
    .f1 { opacity: var(--f1); } .f2 { opacity: var(--f2); } .f3 { opacity: var(--f3); } .f4 { opacity: var(--f4); }
    .veil { position: absolute; left: -30%; width: 160%; height: 64px; bottom: 22px; pointer-events: none; opacity: var(--f3);
      background: radial-gradient(closest-side, var(--fog), transparent) 0 0 / 320px 64px repeat-x; animation: waft 46s ease-in-out infinite alternate; }
    .veil.b { bottom: 62px; background-size: 430px 64px; animation-duration: 71s; animation-direction: alternate-reverse; }
    @keyframes waft { from { transform: translateX(-9%); } to { transform: translateX(9%); } }
    .still .veil { animation: none; }
    @media (prefers-reduced-motion: reduce) { .veil { animation: none; } }
    .scene .now { height: 100%; width: 100%; padding: 16px 20px; }
    .scene .word { margin: 8px 0 0; font-size: 40px; }
    .scene .word.long { font-size: clamp(25px, 8cqi, 32px); }
    .scene .when { color: color-mix(in srgb, var(--ink) 76%, transparent); }
    .scene .when.old { color: var(--ink); }

    .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(92px, 1fr)); gap: 14px 16px; padding: 16px 20px 4px; align-items: start; }
    .tiles.three { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .tile { display: block; min-width: 0; }
    .tile .nm { font-size: 14px; font-weight: 500; color: var(--soft); }
    .tile .big { display: block; font-size: 27px; font-weight: 600; letter-spacing: -.015em; line-height: 1.25; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .tile .big small { font-size: 12px; font-weight: 400; letter-spacing: 0; color: var(--soft); }
    .past .tile .big { visibility: hidden; }
    .tile .steps { height: 10px; gap: 3px; margin: 5px 0 6px; }
    .tile .steps i { height: 4px; } .tile .steps i.on { height: 10px; }
    .tile .lab { display: block; font-size: 13px; line-height: 1.3; min-height: 17px; }
    .roomy .lab { min-height: 34px; }
    .time { position: relative; margin: 12px 20px 0; }
    .time svg { display: block; width: 100%; height: 34px; }
    .time input { position: absolute; left: 0; top: -6px; width: 100%; height: 46px; margin: 0; opacity: 0; cursor: ew-resize; touch-action: pan-y; }
    .time .pin { position: absolute; top: -5px; height: 44px; width: 2px; margin-left: -1px; border-radius: 1px; background: var(--ink); pointer-events: none; }
    .time input:focus-visible ~ .pin { outline: 2px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
    .days { position: relative; height: 20px; font-size: 12px; color: var(--soft); }
    .days span { position: absolute; top: 4px; white-space: nowrap; }
    .days b { font-weight: 500; color: var(--ink); }
    @container (min-width: 600px) {
      ha-card.city.split { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
      .split .scene { height: 100%; min-height: 268px; }
      .split .data { justify-content: center; }
      .city .foot { margin-top: 0; }
      .scene .word.long { font-size: 30px; }
    }`;

  /** A légkör színei és a pára sűrűsége egy fokozathoz. */
  function setAir(card, dark, level) {
    const [sky1, sky2, fog, f1, f2, f3, f4] = AIR[dark ? "night" : "day"][level];
    for (const [k, v] of Object.entries({ sky1, sky2, fog, f1, f2, f3, f4, clear: Math.max(0, 1 - f1) })) card.style.setProperty(`--${k}`, v);
  }

  // ── Kompakt ───────────────────────────────────────────────────────────
  // Ugyanaz a tér, bélyegképnyi méretben: három ház, egy fa és a pára.
  const STAMP = (() => {
    const panes = (x, y, cols, rows) => {
      let d = "";
      for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) d += `M${x + i * 5} ${y + j * 6}h2.6v3.4h-2.6z`;
      return d;
    };
    const fog = (k) => `<rect class="mist f${k}" width="48" height="48"/>`;
    return `<svg class="stamp" viewBox="0 0 48 48" aria-hidden="true"><circle class="disc" cx="36" cy="11" r="4.6"/>
      <path class="far" d="M0 48V27h7v-5h8v7h6V18l2.5-9L26 18v9h7v-4h8v5h7v20z"/>${fog(2)}
      <path class="w0" d="M-1 48V29h18v19z"/><path class="w1" d="M17 48V23h16v25z"/><path class="w2" d="M33 48V31h16v17z"/>
      <path class="roof" d="M-2 29l3-4h14l3 4zM16 23l3-4h12l3 4zM32 31l3-4h15v4z"/>
      <path class="dark" d="${panes(2.4, 32, 3, 2)}${panes(19.4, 26.5, 3, 3)}${panes(35.4, 34, 3, 1)}"/>
      <path class="lit" d="${panes(7.4, 32, 1, 1)}${panes(24.4, 32.5, 1, 1)}${panes(40.4, 34, 1, 1)}"/>${fog(3)}
      <path class="park" d="M0 45h48v3H0z"/><path class="trunk" d="M37.3 40h1.4v6h-1.4z"/><circle class="crown" cx="38" cy="38.5" r="4.6"/>${fog(4)}</svg>`;
  })();
  const MINI_CSS = `
    ha-card.mini { justify-content: center; min-height: 56px; position: relative; }
    .mini .hit { display: flex; align-items: center; gap: 10px; padding: 7px 12px 7px 8px; width: 100%; min-width: 0; }
    .mini.strips .hit { padding-bottom: 12px; padding-top: 6px; }
    .stamp { flex: none; width: 40px; height: 40px; border-radius: 10px; background: linear-gradient(180deg, var(--sky1), var(--sky2)); }
    .mini.strips .stamp { width: 38px; height: 38px; }
    .mist { fill: var(--fog); }
    .who { flex: 1 1 auto; min-width: 0; }
    .who b { display: block; font-size: 16px; font-weight: 600; letter-spacing: -.01em; line-height: 1.2; }
    .who span { display: block; font-size: 12px; line-height: 1.35; color: var(--soft); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .who span.old { color: var(--error-color, #c62828); }
    .who .at { display: none; }
    .cells { display: none; flex: none; gap: 14px; }
    .cell { font-size: 14px; font-weight: 500; line-height: 1.2; font-variant-numeric: tabular-nums; }
    .cell i { display: block; font-style: normal; font-size: 11px; font-weight: 400; color: var(--soft); }
    .cell .steps { width: 44px; height: 6px; gap: 2px; margin-top: 4px; }
    .cell .steps i { height: 2px; border-radius: 1px; } .cell .steps i.on { height: 6px; }
    .line { position: absolute; left: 0; right: 0; bottom: 0; height: 7px; pointer-events: none; }
    .line .strip { height: 7px; }
    .mini .msg { padding: 8px 12px; font-size: 12px; line-height: 1.35; }
    .mini .msg b { margin: 0; }
    @container (max-width: 259px) {
      .who b.long { font-size: 13px; line-height: 1.15; } .who b.long + span:not(.old) { display: none; }
    }
    @container (min-width: 340px) and (max-width: 459px) {
      .hit:has(.cells) .who b.long { font-size: 13px; line-height: 1.15; } .hit:has(.cells) .who b.long + span:not(.old) { display: none; }
    }
    .who b.long:has(+ .old) { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    @container (min-width: 260px) { .who .at { display: inline; } }
    @container (min-width: 340px) { .cells { display: flex; } .cell:nth-child(n+4) { display: none; } .who .at { display: none; } }
    @container (min-width: 460px) { .who .at { display: inline; } }
    @container (min-width: 640px) { .cell:nth-child(n+4) { display: block; } .cells { gap: 18px; } }`;

  class MagyarLevegominosegCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
    }

    static getStubConfig() {
      return { design: DESIGNS[0] };
    }

    static getConfigForm() {
      const hass = document.querySelector("home-assistant")?.hass;
      const id = hass ? findIndex(hass) : undefined;
      const words = () => TEXT[pickLang({ language: formLanguage }, hass, id)];
      const t = words();
      const measured = hass?.states[id]?.attributes.pollutants ?? {};
      const choices = ORDER.filter((k) => measured[k]);
      return {
        schema: [
          {
            name: "design", default: DESIGNS[0],
            selector: { select: { mode: "dropdown", options: DESIGNS.map((d) => ({ value: d, label: t.designs[d] })) } },
          },
          { name: "name", selector: { text: {} } },
          {
            name: "language",
            selector: { select: { mode: "dropdown", options: [{ value: "hu", label: "Magyar" }, { value: "en", label: "English" }] } },
          },
          {
            name: "", type: "grid", schema: [
              { name: "show_pollutants", default: true, selector: { boolean: {} } },
              { name: "show_history", default: true, selector: { boolean: {} } },
              { name: "animation", default: true, selector: { boolean: {} } },
            ],
          },
          {
            name: "pollutants", selector: {
              select: { multiple: true, mode: "list", options: (choices.length ? choices : ORDER).map((k) => ({ value: k, label: t.names[k] })) },
            },
          },
        ],
        computeLabel: (field) => words().form[field.name],
        computeHelper: (field) => words().help[field.name],
      };
    }

    setConfig(config) {
      if (!config || typeof config !== "object") throw new Error("Érvénytelen beállítás");
      if (config.language && !TEXT[config.language]) {
        throw new Error(`Ismeretlen nyelv / Unknown language: ${config.language}. hu, en`);
      }
      formLanguage = config.language ?? null;
      if (config.design && !DESIGNS.includes(config.design)) {
        throw new Error(`Ismeretlen megjelenés: ${config.design}. Lehetséges: ${DESIGNS.join(", ")}`);
      }
      if (config.pollutants !== undefined && config.pollutants !== null) {
        if (!Array.isArray(config.pollutants)) throw new Error("A pollutants mező lista legyen");
        const bad = config.pollutants.filter((p) => !ORDER.includes(p));
        if (bad.length) throw new Error(`Ismeretlen szennyező: ${bad.join(", ")}. Lehetséges: ${ORDER.join(", ")}`);
      }
      this._config = { design: DESIGNS[0], show_history: true, show_pollutants: true, animation: true, ...config };
      this._key = null;
      if (this._hass) this.hass = this._hass;
    }

    getCardSize() {
      const c = this._config ?? {};
      if (c.design === "kompakt") return 1;
      return 4 + (c.show_pollutants ? 4 : 0);
    }

    getGridOptions() {
      return this._config?.design === "kompakt"
        ? { columns: 6, rows: 1, min_columns: 4, min_rows: 1, max_rows: 2 }
        : { columns: 12, min_columns: 6 };
    }

    set hass(hass) {
      this._hass = hass;
      if (!this._config) return;
      this._entity = findIndex(hass);
      const state = hass.states[this._entity];
      const key = [this._entity, state?.state, state?.last_updated, pickLang(this._config, hass, this._entity), hass.themes?.darkMode, this._staleNow(state)].join("|");
      if (key !== this._key) {
        this._key = key;
        this.toggleAttribute("dark", Boolean(hass.themes?.darkMode));
        this._render();
      }
    }

    get hass() {
      return this._hass;
    }

    _staleNow(state) {
      const at = Date.parse(state?.attributes?.measured_at ?? "");
      return Number.isFinite(at) && Date.now() - at > 4 * HOUR;
    }

    _render() {
      const lang = pickLang(this._config, this._hass, this._entity);
      const t = (this._t = TEXT[lang]);
      this._lang = lang;
      const id = this._entity;
      const state = this._hass.states[id];
      if (!state) return this._message(t.missing);
      const a = state.attributes;
      const title = this._config.name || this._stationName(id, a);
      if (state.state === "unavailable") return this._message(t.unavailable, title);

      const level = a.level || 0;
      const all = a.pollutants ?? {};
      const wanted = this._config.pollutants?.length ? this._config.pollutants : ORDER;
      const keys = this._config.show_pollutants ? ORDER.filter((k) => all[k] && wanted.includes(k)) : [];
      const at = Date.parse(a.measured_at ?? "");
      this._at = at;
      this._all = all;
      this._hours = Math.max(0, ...keys.map((k) => all[k].history.length));
      const word = level ? t.levels[level - 1] : t.noData;
      const why = level > 1 && a.dominant_pollutant
        ? fill(t.drives, { p: lang === "hu" ? formula(a.dominant_pollutant, lang).replace(/^B/, "b") : formula(a.dominant_pollutant, lang) }) : level === 1 ? t.allBest : "";
      const history = this._config.show_history && this._hours > 1;
      const daily = keys.filter((k) => DAILY_MEAN.has(k) && all[k].level).map((k) => formula(k, lang).replace(/^B/, "b"));
      const note = daily.length
        ? fill(t.dailyNote, { p: daily.length > 1 ? daily.slice(0, -1).join(", ") + t.and + daily.at(-1) : daily[0] }) : "";
      const old = this._staleNow(state);
      const source = t.sources[a.source] ? a.source : "hungaromet";
      const stamp = old ? t.stale : { open_meteo: t.modelled, entities: t.reading }[source] ?? t.measured;
      const foot = `<div class="foot">${note ? `${note}<br>` : ""}${source === "hungaromet" ? "" : `${t.scale}<br>`}${a.url ? `<a href="${esc(a.url)}" target="_blank" rel="noreferrer">${t.sources[source]}</a>` : t.sources[source]}</div>`;
      if (this._config.design === "kompakt") return this._renderMini({ id, title, level, at, old, keys, all });
      if (this._config.design === "varoskep") return this._renderCity({ id, title, level, at, old, stamp, keys, all, foot });

      this.shadowRoot.innerHTML = `<style>${CSS}</style>
        <ha-card class="${keys.length ? "split" : ""}" style="--tone:${level ? `var(--l${level})` : "var(--soft)"};--haze:${10 + level * 4}%">
          <div class="air ${this._config.animation ? "" : "still"}">
            ${particles(level)}
            <button class="now" data-more="${esc(id)}">
              <span class="place">${esc(title)}</span>
              ${Number.isFinite(at) ? `<span class="when ${old ? "old" : ""}">${fill(stamp, { t: this._time(at, old) })}</span>` : ""}
              <span class="word ${word.length > 11 ? "long" : ""}">${word}</span>
              <span class="steps" role="img" aria-label="${level}/6">${[1, 2, 3, 4, 5, 6].map((n) => `<i class="${n === level ? "on" : ""}"></i>`).join("")}</span>
              ${why ? `<span class="why">${why}</span>` : ""}
            </button>
          </div>
          <div class="data">
          ${keys.length ? `<div class="rows" ${history ? `role="group" aria-label="${t.strips}"` : ""}>
            ${history ? '<div class="lines"></div>' : ""}
            ${keys.map((k) => this._row(k, all[k], history)).join("")}
            ${history ? '<div class="axis"></div>' : ""}
          </div>` : ""}
          ${foot}
          </div>
        </ha-card>`;

      for (const el of this.shadowRoot.querySelectorAll("[data-more]")) {
        el.addEventListener("click", () => this._moreInfo(el.dataset.more));
      }
      if (history) {
        this._axis(null);
        const rows = this.shadowRoot.querySelector(".rows");
        rows.addEventListener("pointermove", (e) => this._scrub(e));
        rows.addEventListener("pointerdown", (e) => this._scrub(e));
        rows.addEventListener("pointerleave", () => this._axis(null));
      }
    }

    _renderCity({ id, title, level, at, old, stamp, keys, all, foot }) {
      const t = this._t;
      const total = overall(all), n = total.length;
      const history = this._config.show_history && n > 1 && Number.isFinite(at);
      const steps = '<span class="steps"><i></i><i></i><i></i><i></i><i></i><i></i></span>';
      const tile = (k) => {
        const v = all[k].value;
        const number = v === null || v === undefined ? "–" : `${new Intl.NumberFormat(this._lang, { maximumFractionDigits: 1 }).format(v)} <small>µg/m³</small>`;
        return `<button class="tile" data-key="${k}" data-more="${esc(this._sibling(k))}" title="${t.names[k]}">
          <span class="nm">${formula(k, this._lang)}</span><span class="big">${number}</span>${steps}<span class="lab"></span></button>`;
      };
      const data = keys.length || history;
      this.shadowRoot.innerHTML = `<style>${CSS}${CITY_CSS}</style>
        <ha-card class="city ${data ? "split" : ""} ${Math.max(level, ...total) > 4 ? "roomy" : ""}">
          <div class="scene ${this._config.animation ? "" : "still"}">
            ${CITY}<div class="veil"></div><div class="veil b"></div>
            <button class="now" data-more="${esc(id)}">
              <span class="place">${esc(title)}</span><span class="when ${old ? "old" : ""}"></span><span class="word"></span>
            </button>
          </div>
          <div class="data">
            ${keys.length ? `<div class="tiles ${keys.length > 4 ? "three" : ""}">${keys.map(tile).join("")}</div>` : ""}
            ${history ? `<div class="time">${strip(total.join(""))}
              <input type="range" min="0" max="${n - 1}" value="${n - 1}" aria-label="${t.timeline}"><div class="pin"></div><div class="days"></div></div>` : ""}
            ${foot}
          </div>
        </ha-card>`;

      const root = this.shadowRoot, card = root.querySelector("ha-card"), $ = (q) => root.querySelector(q);
      const day = (ms) => {
        const f = (o) => new Intl.DateTimeFormat(this._lang, { timeZone: TZ, ...o }).format(ms);
        return `${f({ weekday: "short" }).toLowerCase()} ${f({ day: "numeric" })}`;
      };
      const show = (index) => {
        const now = index === n - 1 || !history;
        const lv = now ? level : total[index];
        setAir(card, this.hasAttribute("dark"), lv);
        const word = lv ? t.levels[lv - 1] : t.noData, ms = at - (n - 1 - index) * HOUR;
        $(".word").textContent = word;
        $(".word").classList.toggle("long", word.length > 11);
        $(".when").textContent = !now ? `${day(ms)}, ${this._time(ms)}` : Number.isFinite(at) ? fill(stamp, { t: this._time(at, old) }) : "";
        card.classList.toggle("past", !now);
        for (const el of root.querySelectorAll(".tile")) {
          const h = all[el.dataset.key].history, l = now ? all[el.dataset.key].level || 0 : Number(h[index - (n - h.length)]) || 0;
          el.style.setProperty("--tone", l ? `var(--l${l})` : "var(--soft)");
          el.querySelectorAll(".steps i").forEach((s, i) => s.classList.toggle("on", i + 1 === l));
          el.querySelector(".lab").textContent = l ? t.levels[l - 1] : now && all[el.dataset.key].value != null ? t.unrated : t.noData;
        }
        if (!history) return;
        $(".pin").style.left = `${((index + 0.5) / n) * 100}%`;
        $("input").setAttribute("aria-valuetext", `${day(ms)}, ${this._time(ms)}: ${word}`);
      };
      show(n - 1);
      for (const el of root.querySelectorAll("[data-more]")) el.addEventListener("click", () => this._moreInfo(el.dataset.more));
      if (!history) return;

      let labels = "", last = day(at - (n - 1) * HOUR);
      for (let i = 1; i < n; i++) {
        const d = day(at - (n - 1 - i) * HOUR), x = (i / n) * 100;
        if (d !== last) labels += `<span style="${x > 78 ? "right:0" : `left:${x}%`}">${d}</span>`;
        last = d;
      }
      $(".days").innerHTML = labels;
      const input = $("input"), reset = () => { input.value = n - 1; show(n - 1); };
      input.addEventListener("input", () => show(Number(input.value)));
      // Egérrel elég fölé vinni, érintéssel húzni kell; elengedve visszaáll a jelenre.
      input.addEventListener("pointermove", (e) => {
        if (e.pointerType !== "mouse") return;
        const box = input.getBoundingClientRect();
        const i = Math.min(n - 1, Math.max(0, Math.floor(((e.clientX - box.left) / box.width) * n)));
        input.value = i;
        show(i);
      });
      for (const type of ["pointerleave", "pointerup", "pointercancel", "touchend", "blur"]) input.addEventListener(type, reset);
    }

    /** Egysoros változat: bélyegkép, fokozat, és ha elfér, a szennyezők is. */
    _renderMini({ id, title, level, at, old, keys, all }) {
      const t = this._t;
      const word = level ? t.levels[level - 1] : t.noData;
      const time = Number.isFinite(at) ? this._time(at, old) : "";
      const total = overall(all), strips = this._config.show_history && total.length > 1;
      // Szűk helyen csak három fér ki, ezért a legrosszabb áll elöl.
      const cells = [...keys].sort((a, b) => (all[b].level || 0) - (all[a].level || 0)).map((k) => {
        const { value, level: l } = all[k];
        const number = value == null ? "–" : new Intl.NumberFormat(this._lang, { maximumFractionDigits: value >= 100 ? 0 : 1 }).format(value);
        const label = l ? t.levels[l - 1] : value == null ? t.noData : t.unrated;
        return `<span class="cell" title="${t.names[k]}: ${number}${value == null ? "" : " µg/m³"}, ${label.toLowerCase()}" style="--tone:var(--l${l || 1})"><i>${formula(k, this._lang)}</i>${number}
          <span class="steps">${[1, 2, 3, 4, 5, 6].map((n) => `<i class="${n === l ? "on" : ""}"></i>`).join("")}</span></span>`;
      }).join("");
      this.shadowRoot.innerHTML = `<style>${CSS}${CITY_CSS}${MINI_CSS}</style>
        <ha-card class="mini ${strips ? "strips" : ""}">
          <button class="hit" data-more="${esc(id)}">${STAMP}
            <span class="who"><b class="${word.length > 11 ? "long" : ""}">${word}</b><span class="${old ? "old" : ""}">${
              old ? fill(t.stale, { t: time }) : `${esc(title)}${time ? `<span class="at">, ${time}</span>` : ""}`}</span></span>
            ${cells ? `<span class="cells">${cells}</span>` : ""}
          </button>
          ${strips ? `<div class="line">${strip(total.join(""))}</div>` : ""}
        </ha-card>`;
      setAir(this.shadowRoot.querySelector("ha-card"), this.hasAttribute("dark"), level);
      this.shadowRoot.querySelector(".hit").addEventListener("click", () => this._moreInfo(id));
    }

    _message(text, title) {
      const mini = this._config.design === "kompakt";
      this.shadowRoot.innerHTML = `<style>${CSS}${mini ? MINI_CSS : ""}</style><ha-card class="${mini ? "mini" : ""}"><div class="msg">${title ? `<b>${esc(title)}</b>` : ""}${esc(text)}</div></ha-card>`;
    }

    _stationName(id, attributes) {
      const device = this._hass.devices?.[this._hass.entities?.[id]?.device_id];
      return device?.name_by_user || device?.name || attributes.friendly_name || id;
    }

    _time(ms, withDay) {
      const options = { hour: "2-digit", minute: "2-digit", timeZone: TZ, hour12: false };
      if (withDay) Object.assign(options, { month: "short", day: "numeric" });
      return new Intl.DateTimeFormat(this._lang, options).format(ms);
    }

    _row(key, reading, history) {
      const number = reading.value === null || reading.value === undefined ? null
        : new Intl.NumberFormat(this._lang, { maximumFractionDigits: 1 }).format(reading.value);
      const value = number === null ? `<small>${this._t.noData}</small>` : `${number} <small>µg/m³</small>`;
      const label = reading.level ? this._t.levels[reading.level - 1] : number === null ? this._t.noData : this._t.unrated;
      const name = `<button class="sub" data-more="${esc(this._sibling(key))}" title="${this._t.names[key]}" aria-label="${this._t.names[key]}: ${label}">${formula(key, this._lang)}</button>`;
      return history
        ? `<div class="row" data-key="${key}">${name}<div class="val" data-value="${esc(value)}">${value}</div>${strip(reading.history)}</div>`
        : `<div class="row flat">${name}<div class="val">${number === null ? "" : value}</div><div class="chip"><i class="key" style="background:${reading.level ? `var(--l${reading.level})` : "var(--soft)"}"></i>${label}</div></div>`;
    }

    _sibling(key) {
      const entities = this._hass.entities ?? {};
      const device = entities[this._entity]?.device_id;
      const hit = device && Object.values(entities).find((e) => e.device_id === device && (e.translation_key ?? "").replace(/_(hu|en)$/, "") === key);
      return hit ? hit.entity_id : this._entity;
    }

    _moreInfo(entityId) {
      this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId } }));
    }

    _scrub(event) {
      const box = this.shadowRoot.querySelector(".lines").getBoundingClientRect();
      const index = Math.floor(((event.clientX - box.left) / box.width) * this._hours);
      this._axis(index >= 0 && index < this._hours ? index : null);
    }

    /** Éjfélvonalak és napnevek; index esetén az adott óra leolvasása. */
    _axis(index) {
      if (index !== null && index === this._cursor) return;
      this._cursor = index;
      const n = this._hours, root = this.shadowRoot;
      const axis = root.querySelector(".axis"), lines = root.querySelector(".lines");
      const slot = (i) => this._at - (n - 1 - i) * HOUR;
      const parts = (ms, o) => new Intl.DateTimeFormat(this._lang, { timeZone: TZ, ...o }).format(ms);
      const dayName = (ms) => `${parts(ms, { weekday: "short" }).toLowerCase()} ${parts(ms, { day: "numeric" })}`;
      let marks = "", labels = "";
      if (Number.isFinite(this._at)) {
        let last = parts(slot(0), { day: "numeric" });
        for (let i = 1; i < n; i++) {
          const day = parts(slot(i), { day: "numeric" });
          if (day !== last) {
            const x = (i / n) * 100;
            marks += `<i style="left:${x}%"></i>`;
            if (index === null) labels += `<span style="${x > 78 ? "right:0" : `left:calc(${x}% + 4px)`}">${dayName(slot(i))}</span>`;
          }
          last = day;
        }
        if (index !== null) {
          const x = ((index + 0.5) / n) * 100;
          marks += `<i class="cur" style="left:${x}%"></i>`;
          labels = `<span style="left:${x}%;transform:translateX(-${x}%);color:var(--ink)">${dayName(slot(index))}, ${this._time(slot(index))}</span>`;
        }
      }
      lines.innerHTML = marks;
      axis.innerHTML = labels;
      for (const row of root.querySelectorAll(".row[data-key]")) {
        const cell = row.querySelector(".val"), hist = this._all[row.dataset.key].history;
        const level = index === null ? 0 : Number(hist[index - (n - hist.length)]) || 0;
        cell.classList.toggle("cat", index !== null);
        if (index === null) cell.innerHTML = cell.dataset.value;
        else cell.textContent = level ? this._t.levels[level - 1] : this._t.noData;
      }
    }

  }

  function isIndex(hass, id) {
    const entry = hass.entities?.[id];
    return entry?.platform === DOMAIN && /^index(_|$)/.test(entry.translation_key ?? "");
  }

  /** Egyetlen állomás van, ezért a kártya maga találja meg az entitást. */
  function findIndex(hass) {
    const ids = Object.keys(hass.entities ?? {}).filter((id) => isIndex(hass, id) && hass.states[id]);
    return ids.find((id) => hass.states[id].state !== "unavailable") ?? ids[0];
  }

  if (!customElements.get(TYPE)) customElements.define(TYPE, MagyarLevegominosegCard);
  const t = TEXT.hu;
  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === TYPE)) {
    window.customCards.push({
      type: TYPE, name: t.cardName, description: t.cardDesc, preview: true,
      documentationURL: "https://github.com/LouiS22/ha-magyar-levegominoseg",
      // Bármelyik szenzorunkat választja valaki, ezt a kártyát ajánljuk.
      getEntitySuggestion: (hass, id) => (hass.entities?.[id]?.platform === DOMAIN
        ? ["varoskep", "kompakt"].map((design) => ({ label: t.designs[design], config: { type: `custom:${TYPE}`, design } })) : null),
    });
  }
})();
