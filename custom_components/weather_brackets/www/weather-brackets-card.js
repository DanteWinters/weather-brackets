/* Weather Brackets Card — renders sensor.*_brackets from the Weather Brackets integration. */
const CARD_VERSION = "1.3.1";
const HOLD_MS = 500;
const DOUBLE_TAP_MS = 250;

const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const SHOW_MODES = ["all", "brackets", "days"];
const STUB_ENTITY = "sensor.home_brackets";

// Shown in the card picker when there is no brackets sensor yet.
const SAMPLE_DAYS = [
  { label: "Today", rows: [{ range: "18–00", icon: "mdi:weather-night-partly-cloudy", color: "#c9c2a0", temp: 21, precip: "", wind: 9 }] },
  {
    label: "Tomorrow",
    rows: [
      { range: "00–06", icon: "mdi:weather-night", color: "#d8cfa0", temp: 17, precip: "", wind: 7 },
      { range: "06–12", icon: "mdi:weather-rainy", color: "#5aa0e6", temp: 23, precip: 1.2, wind: 14 },
    ],
  },
];

// The picker preview is short: the first day with 1 bracket, the next day with 2.
function pickerDays(days) {
  return (days.length ? days : SAMPLE_DAYS).slice(0, 2).map((d, i) => ({ ...d, rows: (d.rows || []).slice(0, i + 1) }));
}

function selectDays(days, show, count) {
  if (show === "days") return days.slice(0, count);
  if (show === "brackets") {
    const out = [];
    let left = count;
    for (const d of days) {
      if (left <= 0) break;
      const rows = (d.rows || []).slice(0, left);
      if (rows.length) {
        out.push({ ...d, rows });
        left -= rows.length;
      }
    }
    return out;
  }
  return days;
}

const STYLE = `
  ha-card { background: none; border: none; box-shadow: none; padding: 0; }
  .wrap { display: flex; flex-direction: column; gap: 3px; }
  .wrap.clickable { cursor: pointer; }
  /* Days sit together as one grouped block: only the outer corners are fully rounded. */
  .day { background: rgba(0,0,0,.3); border-radius: 6px; padding: 14px 18px 8px; }
  .day:first-child { border-top-left-radius: 16px; border-top-right-radius: 16px; }
  .day:last-child { border-bottom-left-radius: 16px; border-bottom-right-radius: 16px; }
  .label { font-weight: 600; opacity: .8; margin-bottom: 4px; }
  table { width: 100%; border-collapse: collapse; }
  tr + tr { border-top: 1px solid rgba(110,150,220,.35); }
  td.range { width: 22%; padding: 10px 0; opacity: .65; }
  td.icon { width: 16%; text-align: center; }
  td.icon ha-icon { --mdc-icon-size: 34px; }
  td.temp { width: 20%; text-align: center; color: #f0883e; font-size: 1.5em; }
  td.temp .low { opacity: .55; font-size: .6em; }
  td.precip { text-align: center; color: #6fa8ff; font-size: 1.25em; }
  td.wind { width: 14%; text-align: right; font-size: 1.25em; }
  .msg { padding: 8px 0; opacity: .7; }
`;

class WeatherBracketsCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("weather-brackets-card-editor");
  }

  static getStubConfig(hass) {
    const entity = Object.keys(hass.states).find(
      (id) => id.startsWith("sensor.") && Array.isArray(hass.states[id].attributes?.days)
    );
    return { entity: entity || STUB_ENTITY, show: "all" };
  }

  setConfig(config) {
    if (!config || !config.entity) throw new Error("Choose a brackets sensor (entity)");
    const show = config.show || "all";
    if (!SHOW_MODES.includes(show)) throw new Error(`show must be one of: ${SHOW_MODES.join(", ")}`);
    const count = Number(config.count ?? 2);
    if (show !== "all" && (!Number.isInteger(count) || count < 1)) throw new Error("count must be a whole number of 1 or more");
    const cfg = { ...config, show, count };
    // Older configs: navigation_path -> tap_action navigate.
    if (cfg.navigation_path && !cfg.tap_action) {
      cfg.tap_action = { action: "navigate", navigation_path: cfg.navigation_path };
    }
    delete cfg.navigation_path;
    this._config = cfg;
    this._lastState = undefined;
    this._render();
  }

  connectedCallback() {
    // Where the card sits is only known once it is attached (see _inCardPicker).
    this._render();
  }

  // True inside "Add card" > "By card". HA's own `preview` flag is also set on dashboards in edit
  // mode, so look for the picker element instead.
  _inCardPicker() {
    if (this._picker) return true;
    for (let node = this, i = 0; node && i < 40; i++) {
      const parent = node.parentNode;
      node = parent instanceof ShadowRoot ? parent.host : parent;
      if (node?.localName === "hui-card-picker") return (this._picker = true);
    }
    return false;
  }

  set hass(hass) {
    this._hass = hass;
    const state = hass.states[this._config?.entity];
    if (state === this._lastState) return;
    this._lastState = state;
    this._render();
  }

  getCardSize() {
    if (!this._config) return 1;
    const days = this._visibleDays();
    return Math.max(1, days.reduce((n, d) => n + 1 + (d.rows?.length || 0), 0));
  }

  _visibleDays() {
    const state = this._hass?.states[this._config?.entity];
    const days = Array.isArray(state?.attributes?.days) ? state.attributes.days : [];
    if (this._inCardPicker()) return pickerDays(days);
    return selectDays(days, this._config.show, this._config.count);
  }

  _render() {
    if (!this._config || !this._hass) return;

    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card><div class="wrap"></div></ha-card>`;
      this._bindActions(this.shadowRoot.querySelector("ha-card"));
    }
    const wrap = this.shadowRoot.querySelector(".wrap");
    wrap.classList.toggle(
      "clickable",
      ["tap_action", "hold_action", "double_tap_action"].some((k) => this._hasAction(k))
    );

    const state = this._hass.states[this._config.entity];
    if (!state && !this._inCardPicker()) {
      wrap.innerHTML = `<div class="msg">Entity not found: ${esc(this._config.entity)}</div>`;
      return;
    }
    const days = this._visibleDays();
    if (!days.length) {
      wrap.innerHTML = `<div class="msg">No forecast data yet</div>`;
      return;
    }

    wrap.innerHTML = days
      .map(
        (d) => `
      <div class="day">
        <div class="label">${esc(d.label)}</div>
        <table>${(d.rows || [])
          .map(
            (r) => `
          <tr>
            <td class="range">${esc(r.range)}</td>
            <td class="icon"><ha-icon icon="${esc(r.icon)}" style="color:${esc(r.color)}"></ha-icon></td>
            <td class="temp">${r.temp !== "" && r.temp != null ? `${esc(r.temp)}°` : ""}${
              r.low !== undefined && r.low !== "" && r.low != null ? `<span class="low"> ${esc(r.low)}°</span>` : ""
            }</td>
            <td class="precip">${r.precip ? esc(r.precip) : ""}</td>
            <td class="wind">${esc(r.wind)}</td>
          </tr>`
          )
          .join("")}
        </table>
      </div>`
      )
      .join("");
  }

  _hasAction(key) {
    const a = this._config?.[key];
    return !!(a && a.action && a.action !== "none");
  }

  // Standard HA actions: the frontend handles navigate, more-info, url, perform-action, etc.
  _fire(action) {
    if (!this._hasAction(`${action}_action`)) return;
    this.dispatchEvent(
      new CustomEvent("hass-action", { bubbles: true, composed: true, detail: { config: this._config, action } })
    );
  }

  _bindActions(el) {
    let holdTimer = null;
    let held = false;
    let tapTimer = null;
    const clearHold = () => {
      clearTimeout(holdTimer);
      holdTimer = null;
    };

    el.addEventListener("pointerdown", () => {
      held = false;
      if (!this._hasAction("hold_action")) return;
      holdTimer = setTimeout(() => {
        held = true;
        this._fire("hold");
      }, HOLD_MS);
    });
    ["pointerup", "pointerleave", "pointercancel"].forEach((t) => el.addEventListener(t, clearHold));
    el.addEventListener("contextmenu", (ev) => {
      if (this._hasAction("hold_action")) ev.preventDefault();
    });

    el.addEventListener("click", () => {
      if (held) {
        held = false;
        return;
      }
      if (!this._hasAction("double_tap_action")) {
        this._fire("tap");
        return;
      }
      if (tapTimer) {
        clearTimeout(tapTimer);
        tapTimer = null;
        this._fire("double_tap");
      } else {
        tapTimer = setTimeout(() => {
          tapTimer = null;
          this._fire("tap");
        }, DOUBLE_TAP_MS);
      }
    });
  }
}

const LABELS = {
  entity: "Brackets sensor",
  show: "Show",
  count: "How many",
  tap_action: "Tap action",
  hold_action: "Hold action",
  double_tap_action: "Double tap action",
};

class WeatherBracketsCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { show: "all", ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _schema() {
    const schema = [
      {
        name: "entity",
        required: true,
        selector: { entity: { filter: { integration: "weather_brackets", domain: "sensor" } } },
      },
      {
        name: "show",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "all", label: "Everything (max)" },
              { value: "brackets", label: "Number of brackets" },
              { value: "days", label: "Number of days" },
            ],
          },
        },
      },
    ];
    if (this._config.show !== "all") {
      schema.push({ name: "count", selector: { number: { min: 1, max: 80, mode: "box" } } });
    }
    for (const name of ["tap_action", "hold_action", "double_tap_action"]) {
      schema.push({ name, selector: { ui_action: { default_action: "none" } } });
    }
    return schema;
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (s) => LABELS[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => this._changed(ev));
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.data = { count: 2, ...this._config };
    this._form.schema = this._schema();
  }

  _changed(ev) {
    ev.stopPropagation();
    const cfg = { ...this._config, ...ev.detail.value };
    if (cfg.show === "all") delete cfg.count;
    else if (!cfg.count) cfg.count = 2;
    for (const k of ["tap_action", "hold_action", "double_tap_action"]) {
      if (!cfg[k] || !cfg[k].action || cfg[k].action === "none") delete cfg[k];
    }
    this._config = cfg;
    this._render();
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: cfg }, bubbles: true, composed: true }));
  }
}

if (!customElements.get("weather-brackets-card")) customElements.define("weather-brackets-card", WeatherBracketsCard);
if (!customElements.get("weather-brackets-card-editor"))
  customElements.define("weather-brackets-card-editor", WeatherBracketsCardEditor);

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "weather-brackets-card")) {
  window.customCards.push({
    type: "weather-brackets-card",
    name: "Weather Brackets Card",
    description: "Forecast brackets from the Weather Brackets integration",
    preview: true,
  });
}
console.info(`%c WEATHER-BRACKETS-CARD %c ${CARD_VERSION} `, "background:#5aa0e6;color:#fff", "");
