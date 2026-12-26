import{createApp as o}from"/static/base/melodiJS/index.js";import{store as c}from"./store.js";import{router as i}from"./router.js";function n(){const s=document.getElementById("melodi-currency-i18n");if(!s)return{};try{return JSON.parse(s.textContent||"{}")}catch{return{}}}function b(s,t){const a=window._url;if(typeof a=="function")return a("icons",t?{name:s,fill:t}:{name:s});const l=new URLSearchParams({name:s});return t&&l.set("fill",t),`/static_base_icons?${l.toString()}`}function r(){if(!document.getElementById("melodi-currency-app"))return;const t=n();let a=null;const l=o({store:c,router:i,data(){return{labels:t,modalType:null,editingCode:null,currForm:{code:"",name:"",symbol:"",decimal_places:2,symbol_position:"after",is_base:!1,is_active:!0},rateForm:{from_currency:"EUR",to_currency:"XAF",rate:"655.957",is_active:!0},convForm:{amount:"100",from_currency:"EUR",to_currency:"XAF"}}},template:`
      <div>
        <!-- En-t\xEAte Mobile-First -->
        <div class="d-flex flex-column flex-md-row justify-content-between align-items-stretch align-items-md-center gap-3 mb-3">
          <div>
            <h1 class="h4 fw-bold mb-1">[[ labels.title ]]</h1>
            <p class="text-muted small mb-0">[[ labels.subtitle ]]</p>
          </div>
          <div class="d-flex flex-column flex-sm-row gap-2">
            <button type="button" class="ds-btn ds-btn-outline ds-btn-sm" :disabled="$store.state.seeding" @click="onSeed">
              <img :src="icon('auto_fix_high')" alt="" width="16" height="16">
              <span>[[ labels.seedDefaults ]]</span>
            </button>
            <button type="button" class="ds-btn ds-btn-secondary ds-btn-sm" :disabled="$store.state.loading" @click="$store.dispatch('fetchAll')">
              <img :src="icon('refresh')" alt="" width="16" height="16">
              <span>[[ labels.refresh ]]</span>
            </button>
            <button type="button" class="ds-btn ds-btn-primary ds-btn-sm" @click="openNewModal">
              <img :src="icon('add', 'white')" alt="" width="16" height="16">
              <span>[[ $store.state.activeTab === 'rates' ? labels.newRate : labels.newCurrency ]]</span>
            </button>
          </div>
        </div>

        <div v-if="$store.state.error" class="ds-alert ds-alert-danger mb-3 d-flex justify-content-between align-items-center">
          <span>[[ $store.state.error ]]</span>
          <button type="button" class="ds-close-btn" @click="$store.commit('SET_ERROR', null)">\u2715</button>
        </div>

        <!-- KPIs -->
        <div class="row g-2 g-md-3 mb-3">
          <div class="col-6 col-md-3">
            <div class="curr-kpi-card">
              <div class="curr-kpi-icon"><img :src="icon('payments', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="curr-kpi-value">[[ $store.state.stats.currencies ]]</div>
                <div class="curr-kpi-label">[[ labels.kpiCurrencies ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="curr-kpi-card">
              <div class="curr-kpi-icon"><img :src="icon('check_circle', '#10b981')" alt="" width="20" height="20"></div>
              <div>
                <div class="curr-kpi-value">[[ $store.state.stats.active_currencies ]]</div>
                <div class="curr-kpi-label">[[ labels.kpiActive ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="curr-kpi-card">
              <div class="curr-kpi-icon"><img :src="icon('trending_up', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="curr-kpi-value">[[ $store.state.stats.rates ]]</div>
                <div class="curr-kpi-label">[[ labels.kpiRates ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="curr-kpi-card">
              <div class="curr-kpi-icon"><img :src="icon('star', '#f59e0b')" alt="" width="20" height="20"></div>
              <div>
                <div class="curr-kpi-value">[[ $store.state.stats.base_currency ]]</div>
                <div class="curr-kpi-label">[[ labels.kpiBase ]]</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Onglets & Recherche -->
        <div class="ds-card p-3 mb-3">
          <div class="curr-tabs-scroll mb-3">
            <button type="button" class="ds-btn ds-btn-sm curr-tab-btn"
                    :class="$store.state.activeTab === 'currencies' ? 'ds-btn-primary' : 'ds-btn-secondary'"
                    @click="setTab('currencies')">[[ labels.tabCurrencies ]]</button>
            <button type="button" class="ds-btn ds-btn-sm curr-tab-btn"
                    :class="$store.state.activeTab === 'rates' ? 'ds-btn-primary' : 'ds-btn-secondary'"
                    @click="setTab('rates')">[[ labels.tabRates ]]</button>
            <button type="button" class="ds-btn ds-btn-sm curr-tab-btn"
                    :class="$store.state.activeTab === 'converter' ? 'ds-btn-primary' : 'ds-btn-secondary'"
                    @click="setTab('converter')">[[ labels.tabConverter ]]</button>
          </div>
          <div v-if="$store.state.activeTab === 'currencies'">
            <input type="search" class="ds-input w-100" :value="$store.state.search"
                   :placeholder="labels.searchPlaceholder" @input="onSearch($event.target.value)" />
          </div>
        </div>

        <!-- Chargement -->
        <div v-if="$store.state.loading" class="ds-card p-3">
          <div class="ds-skeleton-line mb-2" style="height: 44px;"></div>
          <div class="ds-skeleton-line" style="height: 44px;"></div>
        </div>

        <!-- Onglet DEVISES -->
        <div v-else-if="$store.state.activeTab === 'currencies'">
          <div v-if="$store.state.currencies.length === 0" class="ds-card p-4 text-center">
            <h2 class="h6 fw-bold mb-1">[[ labels.emptyTitle ]]</h2>
            <p class="text-muted small mb-0">[[ labels.emptyDesc ]]</p>
          </div>
          <div v-else class="ds-card p-0 overflow-hidden">
            <div class="table-responsive">
              <table class="ds-table w-100 mb-0">
                <thead>
                  <tr>
                    <th>[[ labels.colCode ]]</th>
                    <th>[[ labels.colName ]]</th>
                    <th>[[ labels.colSymbol ]]</th>
                    <th class="d-none d-sm-table-cell">[[ labels.colDecimals ]]</th>
                    <th class="d-none d-md-table-cell">[[ labels.colSource ]]</th>
                    <th>[[ labels.colStatus ]]</th>
                    <th class="text-end">[[ labels.colActions ]]</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="c in $store.state.currencies" :key="c.code">
                    <td>
                      <span class="ds-badge ds-badge-neutral curr-code-chip">[[ c.code ]]</span>
                      <span v-if="c.is_base" class="ds-badge ds-badge-primary ms-1">[[ labels.badgeBase ]]</span>
                    </td>
                    <td class="fw-semibold">[[ c.name ]]</td>
                    <td>[[ c.symbol ]]</td>
                    <td class="d-none d-sm-table-cell">[[ c.decimal_places ]]</td>
                    <td class="d-none d-md-table-cell">
                      <span class="ds-badge ds-badge-info ds-badge-pill">[[ c.source_module ]]</span>
                    </td>
                    <td>
                      <span class="ds-badge ds-badge-pill" :class="c.is_active ? 'ds-badge-success' : 'ds-badge-neutral'">
                        [[ c.is_active ? labels.statusActive : labels.statusInactive ]]
                      </span>
                    </td>
                    <td class="text-end text-nowrap">
                      <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="openEditCurrency(c)">
                        <img :src="icon('edit')" alt="" width="16" height="16">
                      </button>
                      <button v-if="!c.is_base" type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDeleteCurrency(c.code)">
                        <img :src="icon('delete', '#dc2626')" alt="" width="16" height="16">
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="px-3 pb-3">
              <ds-pagination
                :page="$store.state.currenciesPage"
                :per-page="$store.state.currenciesPerPage"
                :total="$store.state.currenciesTotal"
                @page-change="onCurrenciesPageChange($event.detail.page)"
                @per-page-change="onCurrenciesPerPageChange($event.detail.perPage)"
              ></ds-pagination>
            </div>
          </div>
        </div>

        <!-- Onglet TAUX DE CHANGE -->
        <div v-else-if="$store.state.activeTab === 'rates'">
          <div v-if="$store.state.rates.length === 0" class="ds-card p-4 text-center">
            <h2 class="h6 fw-bold mb-1">[[ labels.emptyTitle ]]</h2>
            <p class="text-muted small mb-0">[[ labels.emptyDesc ]]</p>
          </div>
          <div v-else class="ds-card p-0 overflow-hidden">
            <div class="table-responsive">
              <table class="ds-table w-100 mb-0">
                <thead>
                  <tr>
                    <th>[[ labels.colPair ]]</th>
                    <th>[[ labels.colRate ]]</th>
                    <th class="d-none d-md-table-cell">[[ labels.colSource ]]</th>
                    <th class="text-end">[[ labels.colActions ]]</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="r in $store.state.rates" :key="r.id">
                    <td>
                      <span class="ds-badge ds-badge-neutral curr-code-chip">[[ r.from_currency ]]</span>
                      <span class="mx-1">\u2192</span>
                      <span class="ds-badge ds-badge-neutral curr-code-chip">[[ r.to_currency ]]</span>
                    </td>
                    <td class="fw-semibold">[[ r.rate ]]</td>
                    <td class="d-none d-md-table-cell">
                      <span class="ds-badge ds-badge-info ds-badge-pill">[[ r.source_module ]]</span>
                    </td>
                    <td class="text-end text-nowrap">
                      <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDeleteRate(r.id)">
                        <img :src="icon('delete', '#dc2626')" alt="" width="16" height="16">
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="px-3 pb-3">
              <ds-pagination
                :page="$store.state.ratesPage"
                :per-page="$store.state.ratesPerPage"
                :total="$store.state.ratesTotal"
                @page-change="onRatesPageChange($event.detail.page)"
                @per-page-change="onRatesPerPageChange($event.detail.perPage)"
              ></ds-pagination>
            </div>
          </div>
        </div>

        <!-- Onglet CONVERTISSEUR -->
        <div v-else class="ds-card p-3 p-md-4">
          <form @submit.prevent="onConvert" class="row g-3 align-items-end">
            <div class="col-12 col-md-4">
              <label class="ds-label mb-1">[[ labels.fieldAmount ]]</label>
              <input type="number" step="any" class="ds-input w-100" v-model="convForm.amount" required />
            </div>
            <div class="col-6 col-md-3">
              <label class="ds-label mb-1">[[ labels.fieldFrom ]]</label>
              <select class="ds-input w-100" v-model="convForm.from_currency">
                <option v-for="c in $store.state.currencies" :key="c.code" :value="c.code">[[ c.code ]] \u2014 [[ c.symbol ]]</option>
              </select>
            </div>
            <div class="col-6 col-md-3">
              <label class="ds-label mb-1">[[ labels.fieldTo ]]</label>
              <select class="ds-input w-100" v-model="convForm.to_currency">
                <option v-for="c in $store.state.currencies" :key="c.code" :value="c.code">[[ c.code ]] \u2014 [[ c.symbol ]]</option>
              </select>
            </div>
            <div class="col-12 col-md-2">
              <button type="submit" class="ds-btn ds-btn-primary w-100">[[ labels.convertBtn ]]</button>
            </div>
          </form>

          <div v-if="$store.state.conversionResult" class="curr-result-box mt-4">
            <div class="small text-muted mb-1">[[ labels.resultLabel ]] ([[ $store.state.conversionResult.method ]])</div>
            <div class="h4 fw-bold mb-1">
              [[ $store.state.conversionResult.converted_amount ]] [[ $store.state.conversionResult.to_currency ]]
            </div>
            <div class="small text-muted">
              1 [[ $store.state.conversionResult.from_currency ]] = [[ $store.state.conversionResult.rate ]] [[ $store.state.conversionResult.to_currency ]]
            </div>
          </div>
        </div>

        <!-- Modale -->
        <div v-if="modalType" class="curr-modal-backdrop" @click.self="modalType = null">
          <div class="curr-modal-dialog">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h2 class="h5 fw-bold mb-0">
                [[ modalType === 'rate' ? labels.newRate : (editingCode ? labels.edit : labels.newCurrency) ]]
              </h2>
              <button type="button" class="ds-close-btn" @click="modalType = null">\u2715</button>
            </div>

            <form v-if="modalType === 'currency'" @submit.prevent="submitCurrency" class="row g-3">
              <div class="col-12 col-sm-5">
                <label class="ds-label mb-1">[[ labels.fieldCode ]] *</label>
                <input type="text" class="ds-input w-100" v-model="currForm.code" :disabled="Boolean(editingCode)" maxlength="3" required />
              </div>
              <div class="col-12 col-sm-7">
                <label class="ds-label mb-1">[[ labels.fieldName ]] *</label>
                <input type="text" class="ds-input w-100" v-model="currForm.name" required />
              </div>
              <div class="col-6 col-sm-4">
                <label class="ds-label mb-1">[[ labels.fieldSymbol ]] *</label>
                <input type="text" class="ds-input w-100" v-model="currForm.symbol" maxlength="12" required />
              </div>
              <div class="col-6 col-sm-4">
                <label class="ds-label mb-1">[[ labels.fieldDecimals ]]</label>
                <input type="number" min="0" max="6" class="ds-input w-100" v-model="currForm.decimal_places" />
              </div>
              <div class="col-12 col-sm-4">
                <label class="ds-label mb-1">[[ labels.fieldPosition ]]</label>
                <select class="ds-input w-100" v-model="currForm.symbol_position">
                  <option value="after">[[ labels.posAfter ]]</option>
                  <option value="before">[[ labels.posBefore ]]</option>
                </select>
              </div>
              <div class="col-12 d-flex flex-wrap gap-3">
                <label class="d-flex align-items-center gap-2 small mb-0">
                  <input type="checkbox" v-model="currForm.is_base" /> [[ labels.fieldIsBase ]]
                </label>
                <label class="d-flex align-items-center gap-2 small mb-0">
                  <input type="checkbox" v-model="currForm.is_active" /> [[ labels.fieldActive ]]
                </label>
              </div>
              <div class="col-12 d-flex flex-column-reverse flex-sm-row justify-content-end gap-2 mt-3">
                <button type="button" class="ds-btn ds-btn-secondary" @click="modalType = null">[[ labels.cancel ]]</button>
                <button type="submit" class="ds-btn ds-btn-primary" :disabled="$store.state.saving">[[ labels.save ]]</button>
              </div>
            </form>

            <form v-else @submit.prevent="submitRate" class="row g-3">
              <div class="col-6">
                <label class="ds-label mb-1">[[ labels.fieldFrom ]] *</label>
                <select class="ds-input w-100" v-model="rateForm.from_currency" required>
                  <option v-for="c in $store.state.currencies" :key="c.code" :value="c.code">[[ c.code ]]</option>
                </select>
              </div>
              <div class="col-6">
                <label class="ds-label mb-1">[[ labels.fieldTo ]] *</label>
                <select class="ds-input w-100" v-model="rateForm.to_currency" required>
                  <option v-for="c in $store.state.currencies" :key="c.code" :value="c.code">[[ c.code ]]</option>
                </select>
              </div>
              <div class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldRate ]] *</label>
                <input type="number" step="any" class="ds-input w-100" v-model="rateForm.rate" required />
              </div>
              <div class="col-12 d-flex flex-column-reverse flex-sm-row justify-content-end gap-2 mt-3">
                <button type="button" class="ds-btn ds-btn-secondary" @click="modalType = null">[[ labels.cancel ]]</button>
                <button type="submit" class="ds-btn ds-btn-primary" :disabled="$store.state.saving">[[ labels.save ]]</button>
              </div>
            </form>
          </div>
        </div>
      </div>
    `,methods:{icon(e,d){return b(e,d)},setTab(e){this.$store.commit("SET_TAB",e),this.$router.push("/"+e)},onSearch(e){this.$store.commit("SET_SEARCH",e),a&&clearTimeout(a),a=setTimeout(()=>this.$store.dispatch("fetchCurrencies"),250)},onCurrenciesPageChange(e){this.$store.commit("SET_CURRENCIES_PAGE",e),this.$store.dispatch("fetchCurrencies")},onCurrenciesPerPageChange(e){this.$store.commit("SET_CURRENCIES_PER_PAGE",e),this.$store.dispatch("fetchCurrencies")},onRatesPageChange(e){this.$store.commit("SET_RATES_PAGE",e),this.$store.dispatch("fetchRates")},onRatesPerPageChange(e){this.$store.commit("SET_RATES_PER_PAGE",e),this.$store.dispatch("fetchRates")},openNewModal(){if(this.$store.state.activeTab==="rates"){this.modalType="rate";return}this.editingCode=null,this.currForm={code:"",name:"",symbol:"",decimal_places:2,symbol_position:"after",is_base:!1,is_active:!0},this.modalType="currency"},openEditCurrency(e){this.editingCode=e.code,this.currForm={code:e.code,name:e.name,symbol:e.symbol,decimal_places:e.decimal_places,symbol_position:e.symbol_position||"after",is_base:!!e.is_base,is_active:e.is_active!==!1},this.modalType="currency"},async submitCurrency(){await this.$store.dispatch("saveCurrency",{code:this.editingCode,payload:this.currForm,successMessage:this.labels.savedSuccess})&&(this.modalType=null)},async submitRate(){await this.$store.dispatch("saveRate",{payload:this.rateForm,successMessage:this.labels.savedSuccess})&&(this.modalType=null)},async onDeleteCurrency(e){window.confirm(this.labels.deleteConfirm||"Confirmer ?")&&await this.$store.dispatch("deleteCurrency",{code:e,successMessage:this.labels.deletedSuccess})},async onDeleteRate(e){window.confirm(this.labels.deleteConfirm||"Confirmer ?")&&await this.$store.dispatch("deleteRate",{id:e,successMessage:this.labels.deletedSuccess})},async onConvert(){await this.$store.dispatch("convert",this.convForm)},async onSeed(){window.confirm(this.labels.seedConfirm||"Initialiser ?")&&await this.$store.dispatch("seedDefaults",this.labels.seedSuccess)}},mounted(){const e=(window.location.hash||"").replace(/^#\/?/,"").split("?")[0];["currencies","rates","converter"].includes(e)&&this.$store.commit("SET_TAB",e),this.$store.dispatch("fetchAll")}});l.use(c),l.use(i),l.mount("#melodi-currency-app")}document.readyState==="loading"?document.addEventListener("DOMContentLoaded",r):r();
//# sourceMappingURL=app.js.map
