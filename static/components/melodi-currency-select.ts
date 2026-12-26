// @ts-nocheck
/**
 * Composant Réutilisable MelodiJS : Sélecteur de Devise (Currency Select)
 * Conforme aux standards AGENTS.md §8.5 & §8.6.
 */
export const MelodiCurrencySelect = {
  name: 'MelodiCurrencySelect',
  delimiters: ['[[', ']]'],
  props: {
    modelValue: { type: [String, Array], default: '' },
    isMulti: { type: Boolean, default: false },
    allowAll: { type: Boolean, default: false },
    allLabel: { type: String, default: 'Toutes les devises' },
    label: { type: String, default: 'Devise' },
    showLabel: { type: Boolean, default: true },
    placeholder: { type: String, default: 'Sélectionner une devise...' },
    disabled: { type: Boolean, default: false },
    searchable: { type: Boolean, default: true },
    cssClass: { type: String, default: '' },
  },
  data() {
    return {
      currencies: [],
      defaultCurrency: 'XAF',
      loading: false,
      loadError: false,
      searchQuery: '',
      isOpen: false,
      selected: this.modelValue || (this.isMulti ? [] : ''),
    };
  },
  watch: {
    modelValue(val) {
      this.selected = val;
    },
  },
  computed: {
    filteredCurrencies() {
      if (!this.searchQuery) return this.currencies;
      const q = this.searchQuery.toLowerCase().trim();
      return this.currencies.filter((c) => {
        const code = (c.code || '').toLowerCase();
        const name = (c.name || '').toLowerCase();
        const symbol = (c.symbol || '').toLowerCase();
        return code.includes(q) || name.includes(q) || symbol.includes(q);
      });
    },
    selectedCurrencyObjects() {
      if (!this.isMulti) {
        return this.currencies.find((c) => String(c.code).toUpperCase() === String(this.selected).toUpperCase()) || null;
      }
      const selArr = (Array.isArray(this.selected) ? this.selected : []).map((x) => String(x).toUpperCase());
      return this.currencies.filter((c) => selArr.includes(String(c.code).toUpperCase()));
    },
    displayLabel() {
      if (!this.isMulti) {
        if (!this.selected) {
          return this.allowAll ? this.allLabel : this.placeholder;
        }
        const c = this.selectedCurrencyObjects;
        return c ? `${c.code} (${c.symbol || c.code}) — ${c.name}` : this.placeholder;
      }
      const count = Array.isArray(this.selected) ? this.selected.length : 0;
      if (count === 0) {
        return this.allowAll ? this.allLabel : this.placeholder;
      }
      return `${count} devise(s) sélectionnée(s)`;
    },
  },
  methods: {
    async loadCurrencies() {
      this.loading = true;
      this.loadError = false;
      try {
        const res = await window.melodi.api.get('/api/melodi_currency/currencies');
        if (res && res.data) {
          const list = Array.isArray(res.data.data) ? res.data.data : (Array.isArray(res.data) ? res.data : []);
          this.currencies = list;
          if (res.data.default_currency) {
            this.defaultCurrency = res.data.default_currency;
          }
        }
      } catch (e) {
        console.warn('[MelodiCurrencySelect] Erreur chargement devises', e);
        this.loadError = true;
      } finally {
        this.loading = false;
      }
    },
    toggleDropdown() {
      if (this.disabled || this.loading) return;
      this.isOpen = !this.isOpen;
      if (this.isOpen) {
        this.searchQuery = '';
      }
    },
    closeDropdown() {
      this.isOpen = false;
    },
    selectSingle(code) {
      this.selected = code;
      this.isOpen = false;
      this.emitChange();
    },
    toggleMulti(code) {
      const codeStr = String(code).toUpperCase();
      let arr = Array.isArray(this.selected) ? [...this.selected] : [];
      const idx = arr.map((x) => String(x).toUpperCase()).indexOf(codeStr);
      if (idx > -1) {
        arr.splice(idx, 1);
      } else {
        arr.push(code);
      }
      this.selected = arr;
      this.emitChange();
    },
    removeChip(code) {
      if (!this.isMulti) {
        this.selected = '';
      } else {
        const codeStr = String(code).toUpperCase();
        this.selected = (this.selected || []).filter((x) => String(x).toUpperCase() !== codeStr);
      }
      this.emitChange();
    },
    emitChange() {
      this.$emit('update:modelValue', this.selected);
      this.$emit('change', this.selected);
    },
  },
  mounted() {
    this.loadCurrencies();
  },
  template: `
    <div :class="['melodi-filter-component melodi-currency-select', cssClass]">
      <label v-if="showLabel" class="melodi-filter-label">
        <img src="/static_base_icons?name=payments&fill=%23002a4e" alt="" style="width:14px;height:14px;" />
        <span>[[ label ]]</span>
      </label>

      <!-- Standard HTML fallback select -->
      <div v-if="!searchable && !isMulti" class="position-relative">
        <select
          class="form-select ds-input"
          v-model="selected"
          :disabled="disabled || loading"
          @change="emitChange"
        >
          <option v-if="allowAll" value="">[[ allLabel ]]</option>
          <option v-else value="">-- [[ placeholder ]] --</option>
          <option
            v-for="c in currencies"
            :key="c.code"
            :value="c.code"
          >
            [[ c.code ]] ([[ c.symbol || c.code ]]) — [[ c.name ]]
          </option>
        </select>
      </div>

      <!-- Interactive Searchable Popover -->
      <div v-else class="position-relative">
        <button
          type="button"
          :class="['melodi-filter-trigger', isOpen ? 'is-open' : '']"
          :disabled="disabled || loading"
          @click="toggleDropdown"
        >
          <span class="d-inline-flex align-items-center gap-2 text-truncate">
            <span v-if="loading" class="spinner-border spinner-border-sm text-primary" role="status"></span>
            <span :class="{'text-muted': !selected || (Array.isArray(selected) && !selected.length)}">
              [[ displayLabel ]]
            </span>
          </span>
          <img src="/static_base_icons?name=arrow_drop_down" alt="" style="width:16px;height:16px;opacity:0.6;" />
        </button>

        <div v-if="isOpen" class="melodi-filter-popover shadow-sm">
          <div v-if="searchable" class="melodi-filter-search-box">
            <img src="/static_base_icons?name=search" class="search-icon" alt="" />
            <input
              type="text"
              class="melodi-filter-search-input"
              v-model="searchQuery"
              placeholder="Rechercher devise (EUR, FCFA, Dollar...)"
              autofocus
            />
          </div>

          <div v-if="loading" class="melodi-filter-loading">
            <span class="spinner-border spinner-border-sm text-primary"></span>
            <span>Chargement des devises...</span>
          </div>

          <div v-else-if="loadError" class="p-2 text-center text-danger small">
            <div>Erreur de chargement des devises.</div>
            <button type="button" class="btn btn-sm btn-link p-0" @click="loadCurrencies">Réessayer</button>
          </div>

          <ul v-else class="melodi-filter-options-list">
            <li
              v-if="allowAll && !isMulti"
              :class="['melodi-filter-option', !selected ? 'is-selected' : '']"
              @click="selectSingle('')"
            >
              <span>[[ allLabel ]]</span>
              <img v-if="!selected" src="/static_base_icons?name=check&fill=%23002a4e" style="width:14px;height:14px;" />
            </li>

            <li
              v-for="c in filteredCurrencies"
              :key="c.code"
              :class="[
                'melodi-filter-option',
                isMulti
                  ? ((selected || []).map((x) => String(x).toUpperCase()).includes(String(c.code).toUpperCase()) ? 'is-selected' : '')
                  : (String(selected).toUpperCase() === String(c.code).toUpperCase() ? 'is-selected' : '')
              ]"
              @click="isMulti ? toggleMulti(c.code) : selectSingle(c.code)"
            >
              <span class="d-inline-flex align-items-center gap-2">
                <input
                  v-if="isMulti"
                  type="checkbox"
                  class="form-check-input mt-0"
                  :checked="(selected || []).map((x) => String(x).toUpperCase()).includes(String(c.code).toUpperCase())"
                  @click.stop
                  @change="toggleMulti(c.code)"
                />
                <span class="badge bg-light text-dark border font-monospace py-1 px-1.5">[[ c.symbol || c.code ]]</span>
                <span>
                  <strong>[[ c.code ]]</strong> — [[ c.name ]]
                  <span v-if="c.is_default" class="badge bg-primary-subtle text-primary ms-1 small">Défaut</span>
                </span>
              </span>
              <img
                v-if="!isMulti && String(selected).toUpperCase() === String(c.code).toUpperCase()"
                src="/static_base_icons?name=check&fill=%23002a4e"
                style="width:14px;height:14px;"
              />
            </li>

            <li v-if="!filteredCurrencies.length" class="melodi-filter-empty">
              Aucune devise trouvée
            </li>
          </ul>

          <div v-if="isMulti" class="pt-2 mt-2 border-top d-flex justify-content-end">
            <button type="button" class="btn btn-sm btn-primary py-0 px-2" @click="closeDropdown">
              Terminer
            </button>
          </div>
        </div>
      </div>

      <!-- Multi-select chips -->
      <div v-if="isMulti && selectedCurrencyObjects && selectedCurrencyObjects.length" class="melodi-filter-chips">
        <span
          v-for="c in selectedCurrencyObjects"
          :key="c.code"
          class="melodi-filter-chip"
        >
          <span>[[ c.code ]] ([[ c.symbol || c.code ]])</span>
          <span class="chip-remove" @click.stop="removeChip(c.code)">&times;</span>
        </span>
      </div>
    </div>
  `
};
