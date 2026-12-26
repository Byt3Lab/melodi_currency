const a={name:"MelodiCurrencySelect",delimiters:["[[","]]"],props:{modelValue:{type:[String,Array],default:""},isMulti:{type:Boolean,default:!1},allowAll:{type:Boolean,default:!1},allLabel:{type:String,default:"Toutes les devises"},label:{type:String,default:"Devise"},showLabel:{type:Boolean,default:!0},placeholder:{type:String,default:"S\xE9lectionner une devise..."},disabled:{type:Boolean,default:!1},searchable:{type:Boolean,default:!0},cssClass:{type:String,default:""}},data(){return{currencies:[],defaultCurrency:"XAF",loading:!1,loadError:!1,searchQuery:"",isOpen:!1,selected:this.modelValue||(this.isMulti?[]:"")}},watch:{modelValue(e){this.selected=e}},computed:{filteredCurrencies(){if(!this.searchQuery)return this.currencies;const e=this.searchQuery.toLowerCase().trim();return this.currencies.filter(s=>{const t=(s.code||"").toLowerCase(),i=(s.name||"").toLowerCase(),l=(s.symbol||"").toLowerCase();return t.includes(e)||i.includes(e)||l.includes(e)})},selectedCurrencyObjects(){if(!this.isMulti)return this.currencies.find(s=>String(s.code).toUpperCase()===String(this.selected).toUpperCase())||null;const e=(Array.isArray(this.selected)?this.selected:[]).map(s=>String(s).toUpperCase());return this.currencies.filter(s=>e.includes(String(s.code).toUpperCase()))},displayLabel(){if(!this.isMulti){if(!this.selected)return this.allowAll?this.allLabel:this.placeholder;const s=this.selectedCurrencyObjects;return s?`${s.code} (${s.symbol||s.code}) \u2014 ${s.name}`:this.placeholder}const e=Array.isArray(this.selected)?this.selected.length:0;return e===0?this.allowAll?this.allLabel:this.placeholder:`${e} devise(s) s\xE9lectionn\xE9e(s)`}},methods:{async loadCurrencies(){this.loading=!0,this.loadError=!1;try{const e=await window.melodi.api.get("/api/melodi_currency/currencies");if(e&&e.data){const s=Array.isArray(e.data.data)?e.data.data:Array.isArray(e.data)?e.data:[];this.currencies=s,e.data.default_currency&&(this.defaultCurrency=e.data.default_currency)}}catch(e){console.warn("[MelodiCurrencySelect] Erreur chargement devises",e),this.loadError=!0}finally{this.loading=!1}},toggleDropdown(){this.disabled||this.loading||(this.isOpen=!this.isOpen,this.isOpen&&(this.searchQuery=""))},closeDropdown(){this.isOpen=!1},selectSingle(e){this.selected=e,this.isOpen=!1,this.emitChange()},toggleMulti(e){const s=String(e).toUpperCase();let t=Array.isArray(this.selected)?[...this.selected]:[];const i=t.map(l=>String(l).toUpperCase()).indexOf(s);i>-1?t.splice(i,1):t.push(e),this.selected=t,this.emitChange()},removeChip(e){if(!this.isMulti)this.selected="";else{const s=String(e).toUpperCase();this.selected=(this.selected||[]).filter(t=>String(t).toUpperCase()!==s)}this.emitChange()},emitChange(){this.$emit("update:modelValue",this.selected),this.$emit("change",this.selected)}},mounted(){this.loadCurrencies()},template:`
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
            [[ c.code ]] ([[ c.symbol || c.code ]]) \u2014 [[ c.name ]]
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
            <button type="button" class="btn btn-sm btn-link p-0" @click="loadCurrencies">R\xE9essayer</button>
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
                  <strong>[[ c.code ]]</strong> \u2014 [[ c.name ]]
                  <span v-if="c.is_default" class="badge bg-primary-subtle text-primary ms-1 small">D\xE9faut</span>
                </span>
              </span>
              <img
                v-if="!isMulti && String(selected).toUpperCase() === String(c.code).toUpperCase()"
                src="/static_base_icons?name=check&fill=%23002a4e"
                style="width:14px;height:14px;"
              />
            </li>

            <li v-if="!filteredCurrencies.length" class="melodi-filter-empty">
              Aucune devise trouv\xE9e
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
  `};export{a as MelodiCurrencySelect};
//# sourceMappingURL=melodi-currency-select.js.map
