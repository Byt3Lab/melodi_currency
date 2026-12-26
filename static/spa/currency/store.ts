// @ts-nocheck
import { MelodiStore } from '/static/base/melodiJS/index.js';

const API_BASE = '/api/melodi_currency';

function unwrapData(res: any, fallback: any = []): any {
  if (!res) return fallback;
  if (typeof res === 'object' && 'data' in res && res.data !== undefined) return res.data;
  return res;
}

function extractError(err: any, fallback: string): string {
  return err?.data?.error?.message || err?.response?.error?.message || err?.message || fallback;
}

export const store = new MelodiStore({
  state: {
    activeTab: 'currencies', // currencies | rates | converter
    stats: { currencies: 0, active_currencies: 0, rates: 0, base_currency: '—' },
    currencies: [] as any[],
    currenciesTotal: 0,
    currenciesPage: 1,
    currenciesPerPage: 20,
    rates: [] as any[],
    ratesTotal: 0,
    ratesPage: 1,
    ratesPerPage: 20,
    search: '',
    conversionResult: null as any,
    loading: false,
    saving: false,
    seeding: false,
    error: null as string | null,
  },

  mutations: {
    SET_TAB(state, tab: string) {
      state.activeTab = ['currencies', 'rates', 'converter'].includes(tab) ? tab : 'currencies';
    },
    SET_STATS(state, stats: any) {
      state.stats = {
        currencies: Number(stats?.currencies || 0),
        active_currencies: Number(stats?.active_currencies || 0),
        rates: Number(stats?.rates || 0),
        base_currency: stats?.base_currency || '—',
      };
    },
    SET_CURRENCIES(state, payload: any) {
      const items = Array.isArray(payload) ? payload : payload?.items;
      state.currencies = Array.isArray(items) ? items : [];
      state.currenciesTotal = Number(Array.isArray(payload) ? state.currencies.length : (payload?.total ?? state.currencies.length));
    },
    SET_CURRENCIES_PAGE(state, page: number) {
      state.currenciesPage = Math.max(1, Number(page) || 1);
    },
    SET_CURRENCIES_PER_PAGE(state, perPage: number) {
      state.currenciesPerPage = Math.max(1, Number(perPage) || 20);
      state.currenciesPage = 1;
    },
    SET_RATES(state, payload: any) {
      const items = Array.isArray(payload) ? payload : payload?.items;
      state.rates = Array.isArray(items) ? items : [];
      state.ratesTotal = Number(Array.isArray(payload) ? state.rates.length : (payload?.total ?? state.rates.length));
    },
    SET_RATES_PAGE(state, page: number) {
      state.ratesPage = Math.max(1, Number(page) || 1);
    },
    SET_RATES_PER_PAGE(state, perPage: number) {
      state.ratesPerPage = Math.max(1, Number(perPage) || 20);
      state.ratesPage = 1;
    },
    SET_SEARCH(state, val: string) {
      state.search = val || '';
      state.currenciesPage = 1;
    },
    SET_CONVERSION(state, res: any) {
      state.conversionResult = res;
    },
    SET_LOADING(state, flag: boolean) {
      state.loading = Boolean(flag);
    },
    SET_SAVING(state, flag: boolean) {
      state.saving = Boolean(flag);
    },
    SET_SEEDING(state, flag: boolean) {
      state.seeding = Boolean(flag);
    },
    SET_ERROR(state, err: string | null) {
      state.error = err;
    },
  },

  actions: {
    async fetchAll({ state, commit }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_LOADING', true);
      commit('SET_ERROR', null);
      try {
        const cLimit = state.currenciesPerPage || 20;
        const cOffset = Math.max(0, ((state.currenciesPage || 1) - 1) * cLimit);
        const params = new URLSearchParams({ limit: String(cLimit), offset: String(cOffset) });
        if (state.search.trim()) params.set('search', state.search.trim());

        const rLimit = state.ratesPerPage || 20;
        const rOffset = Math.max(0, ((state.ratesPage || 1) - 1) * rLimit);

        const [statsRes, currRes, ratesRes] = await Promise.all([
          api.get(`${API_BASE}/stats`, { notifyOnError: false }),
          api.get(`${API_BASE}/currencies?${params.toString()}`, { notifyOnError: false }),
          api.get(`${API_BASE}/rates?limit=${rLimit}&offset=${rOffset}`, { notifyOnError: false }),
        ]);
        commit('SET_STATS', unwrapData(statsRes, {}));
        const currItems = unwrapData(currRes, []);
        const rateItems = unwrapData(ratesRes, []);
        commit('SET_CURRENCIES', { items: currItems, total: currRes?.meta?.total ?? currItems.length });
        commit('SET_RATES', { items: rateItems, total: ratesRes?.meta?.total ?? rateItems.length });
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Erreur lors du chargement des devises.'));
      } finally {
        commit('SET_LOADING', false);
      }
    },

    async fetchCurrencies({ state, commit }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_LOADING', true);
      try {
        const limit = state.currenciesPerPage || 20;
        const offset = Math.max(0, ((state.currenciesPage || 1) - 1) * limit);
        const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
        if (state.search.trim()) params.set('search', state.search.trim());
        const res = await api.get(`${API_BASE}/currencies?${params.toString()}`, { notifyOnError: false });
        const items = unwrapData(res, []);
        commit('SET_CURRENCIES', { items, total: res?.meta?.total ?? items.length });
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Erreur lors du chargement des devises.'));
      } finally {
        commit('SET_LOADING', false);
      }
    },

    async fetchRates({ state, commit }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_LOADING', true);
      try {
        const limit = state.ratesPerPage || 20;
        const offset = Math.max(0, ((state.ratesPage || 1) - 1) * limit);
        const res = await api.get(`${API_BASE}/rates?limit=${limit}&offset=${offset}`, { notifyOnError: false });
        const items = unwrapData(res, []);
        commit('SET_RATES', { items, total: res?.meta?.total ?? items.length });
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Erreur lors du chargement des taux.'));
      } finally {
        commit('SET_LOADING', false);
      }
    },

    async saveCurrency({ commit, dispatch }: any, { code, payload, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_SAVING', true);
      commit('SET_ERROR', null);
      try {
        if (code) {
          await api.put(`${API_BASE}/currencies/${encodeURIComponent(code)}`, payload, { notifyOnSuccess: successMessage });
        } else {
          await api.post(`${API_BASE}/currencies`, payload, { notifyOnSuccess: successMessage });
        }
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Enregistrement impossible.'));
        return false;
      } finally {
        commit('SET_SAVING', false);
      }
    },

    async deleteCurrency({ commit, dispatch }: any, { code, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        await api.delete(`${API_BASE}/currencies/${encodeURIComponent(code)}`, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Suppression impossible.'));
        return false;
      }
    },

    async saveRate({ commit, dispatch }: any, { payload, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_SAVING', true);
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/rates`, payload, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Enregistrement impossible.'));
        return false;
      } finally {
        commit('SET_SAVING', false);
      }
    },

    async deleteRate({ commit, dispatch }: any, { id, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        await api.delete(`${API_BASE}/rates/${encodeURIComponent(String(id))}`, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Suppression impossible.'));
        return false;
      }
    },

    async convert({ commit }: any, payload: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_ERROR', null);
      try {
        const res = await api.post(`${API_BASE}/convert`, payload, { notifyOnError: false });
        commit('SET_CONVERSION', unwrapData(res, null));
      } catch (err: any) {
        commit('SET_CONVERSION', null);
        commit('SET_ERROR', extractError(err, 'Conversion impossible.'));
      }
    },

    async seedDefaults({ commit, dispatch }: any, successMessage: string) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_SEEDING', true);
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/seed`, {}, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Initialisation impossible.'));
      } finally {
        commit('SET_SEEDING', false);
      }
    },
  },
});
