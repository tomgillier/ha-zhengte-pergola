/**
 * Pergola Light Card - carte Lovelace custom pour Home Assistant.
 *
 * Affiche: icone + titre/sous-titre (le sous-titre devient le nom de la
 * scene active si une scene est en cours), une barre de luminosite
 * horizontale, un bouton "couleur" qui ouvre le vrai selecteur de couleur
 * natif de HA (fiable, pas de roue HSV reimplementee a la main), et un
 * bouton "scene" qui ouvre un petit menu avec les scenes disponibles
 * (attribut effect_list de l'entite).
 *
 * Installation manuelle (sans HACS):
 *   1. Copier ce fichier dans <config>/www/pergola-light-card.js
 *   2. Parametres > Tableaux de bord > (3 points) > Ressources > Ajouter
 *      URL: /local/pergola-light-card.js, Type: Module JavaScript
 *   3. Ajouter une carte, type "Pergola Light Card" (ou en YAML, voir README)
 *
 * Configuration YAML minimale:
 *   type: custom:pergola-light-card
 *   entity: light.pergola_eclairage
 */

class PergolaLightCard extends HTMLElement {
  setConfig(config) {
    if (!config.entity) {
      throw new Error("Il faut préciser 'entity' (ex: light.pergola_eclairage)");
    }
    this._config = config;
    this._rendered = false;
    this._dragging = false;
  }

  set hass(hass) {
    this._hass = hass;
    this._update();
  }

  getCardSize() {
    return 2;
  }

  static getStubConfig() {
    return { entity: "light.pergola_eclairage" };
  }

  connectedCallback() {
    this._update();
  }

  _stateObj() {
    return this._hass && this._config
      ? this._hass.states[this._config.entity]
      : undefined;
  }

  _update() {
    const stateObj = this._stateObj();
    if (!this._hass || !this._config) return;

    if (!this._rendered) {
      this._buildSkeleton();
      this._rendered = true;
    }

    if (!stateObj) {
      this.querySelector(".title").textContent =
        this._config.entity + " introuvable";
      this.querySelector(".subtitle").textContent = "";
      return;
    }

    const name =
      this._config.name || stateObj.attributes.friendly_name || this._config.entity;
    const isOn = stateObj.state === "on";
    const effect = stateObj.attributes.effect;
    const subtitle = effect
      ? effect
      : isOn
      ? "Allumé"
      : "Éteint";
    const brightnessPct = isOn
      ? Math.round(((stateObj.attributes.brightness || 0) / 255) * 100)
      : 0;

    this.querySelector(".title").textContent = name;
    this.querySelector(".subtitle").textContent = subtitle;

    const icon = this.querySelector(".icon");
    icon.setAttribute("icon", this._config.icon || "mdi:string-lights");
    icon.classList.toggle("on", isOn);

    const slider = this.querySelector(".brightness-slider");
    if (!this._dragging) {
      slider.value = brightnessPct;
    }
    slider.disabled = false;

    const colorBtn = this.querySelector(".color-btn");
    colorBtn.style.color = isOn ? this._approximateColor(stateObj) : "";

    const effectBtn = this.querySelector(".effect-btn");
    effectBtn.style.display = (stateObj.attributes.effect_list || []).length
      ? ""
      : "none";
  }

  _approximateColor(stateObj) {
    const hs = stateObj.attributes.hs_color;
    if (!hs) return "";
    const [h, s] = hs;
    return `hsl(${h}, ${Math.min(s, 100)}%, 50%)`;
  }

  _buildSkeleton() {
    this.innerHTML = `
      <ha-card>
        <div class="row">
          <ha-icon class="icon"></ha-icon>
          <div class="titles">
            <div class="title"></div>
            <div class="subtitle"></div>
          </div>
          <button class="icon-btn color-btn" title="Couleur">
            <ha-icon icon="mdi:palette"></ha-icon>
          </button>
          <button class="icon-btn effect-btn" title="Scène">
            <ha-icon icon="mdi:auto-fix"></ha-icon>
          </button>
        </div>
        <div class="slider-row">
          <input type="range" min="0" max="100" value="0" class="brightness-slider" />
        </div>
      </ha-card>
      <style>
        ha-card {
          padding: 12px 16px 16px 16px;
        }
        .row {
          display: flex;
          align-items: center;
          gap: 12px;
        }
        .icon {
          --mdc-icon-size: 24px;
          color: var(--disabled-text-color);
          flex-shrink: 0;
        }
        .icon.on {
          color: var(--state-light-active-color, #f9d71c);
        }
        .titles {
          flex: 1;
          min-width: 0;
          display: flex;
          flex-direction: column;
        }
        .title {
          font-size: 15px;
          font-weight: 500;
          color: var(--primary-text-color);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        .subtitle {
          font-size: 13px;
          color: var(--secondary-text-color);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        .icon-btn {
          border: none;
          background: none;
          cursor: pointer;
          padding: 6px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          color: var(--secondary-text-color);
          flex-shrink: 0;
        }
        .icon-btn:hover {
          background: var(--secondary-background-color);
        }
        .color-btn ha-icon {
          color: inherit;
        }
        .slider-row {
          margin-top: 12px;
        }
        .brightness-slider {
          width: 100%;
          -webkit-appearance: none;
          height: 8px;
          border-radius: 4px;
          background: var(--secondary-background-color);
          outline: none;
        }
        .brightness-slider::-webkit-slider-thumb {
          -webkit-appearance: none;
          width: 20px;
          height: 20px;
          border-radius: 50%;
          background: var(--primary-color);
          cursor: pointer;
        }
        .brightness-slider::-moz-range-thumb {
          width: 20px;
          height: 20px;
          border-radius: 50%;
          background: var(--primary-color);
          cursor: pointer;
          border: none;
        }
      </style>
    `;

    const slider = this.querySelector(".brightness-slider");
    slider.addEventListener("input", () => {
      this._dragging = true;
    });
    slider.addEventListener("change", (e) => {
      this._dragging = false;
      const pct = parseInt(e.target.value, 10);
      this._hass.callService("light", "turn_on", {
        entity_id: this._config.entity,
        brightness_pct: pct,
      });
    });

    this.querySelector(".color-btn").addEventListener("click", () => {
      this._openColorPicker();
    });

    this.querySelector(".effect-btn").addEventListener("click", (e) => {
      this._toggleEffectMenu(e.currentTarget);
    });
  }

  _openColorPicker() {
    // Reutilise la vraie fenetre "plus d'infos" native de HA, qui contient
    // deja un selecteur de couleur complet et fiable - pas besoin de
    // reimplementer une roue HSV a la main.
    const event = new CustomEvent("hass-more-info", {
      bubbles: true,
      composed: true,
      detail: { entityId: this._config.entity },
    });
    this.dispatchEvent(event);
  }

  _toggleEffectMenu(anchor) {
    const existing = this.querySelector(".effect-menu");
    if (existing) {
      existing.remove();
      return;
    }

    const stateObj = this._stateObj();
    const effects = (stateObj && stateObj.attributes.effect_list) || [];

    const menu = document.createElement("div");
    menu.className = "effect-menu";
    menu.innerHTML = `
      <style>
        .effect-menu {
          position: absolute;
          right: 16px;
          background: var(--card-background-color, white);
          border-radius: 8px;
          box-shadow: var(--ha-card-box-shadow, 0 2px 8px rgba(0,0,0,0.3));
          z-index: 10;
          max-height: 240px;
          overflow-y: auto;
          min-width: 180px;
        }
        .effect-menu button {
          display: block;
          width: 100%;
          text-align: left;
          padding: 10px 14px;
          border: none;
          background: none;
          cursor: pointer;
          font-size: 14px;
          color: var(--primary-text-color);
        }
        .effect-menu button:hover {
          background: var(--secondary-background-color);
        }
        .effect-menu button.active {
          color: var(--primary-color);
          font-weight: 500;
        }
      </style>
    `;

    const noneBtn = document.createElement("button");
    noneBtn.textContent = "Aucune (mode couleur)";
    noneBtn.addEventListener("click", () => {
      this._hass.callService("light", "turn_on", {
        entity_id: this._config.entity,
        effect: null,
      });
      menu.remove();
    });
    menu.appendChild(noneBtn);

    effects.forEach((name) => {
      const btn = document.createElement("button");
      btn.textContent = name;
      if (stateObj.attributes.effect === name) btn.classList.add("active");
      btn.addEventListener("click", () => {
        this._hass.callService("light", "turn_on", {
          entity_id: this._config.entity,
          effect: name,
        });
        menu.remove();
      });
      menu.appendChild(btn);
    });

    this.querySelector("ha-card").style.position = "relative";
    this.querySelector("ha-card").appendChild(menu);

    const closeOnClickAway = (ev) => {
      if (!menu.contains(ev.target) && ev.target !== anchor) {
        menu.remove();
        document.removeEventListener("click", closeOnClickAway, true);
      }
    };
    setTimeout(() => {
      document.addEventListener("click", closeOnClickAway, true);
    }, 0);
  }
}

customElements.define("pergola-light-card", PergolaLightCard);

window.customCards = window.customCards || [];
window.customCards.push({
  type: "pergola-light-card",
  name: "Pergola Light Card",
  description:
    "Titre/sous-titre avec icône, barre de luminosité, bouton couleur et bouton scène pour la pergola.",
});
