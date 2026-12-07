// @ts-nocheck
import { MelodiRouter } from '/static/base/melodiJS/index.js';

const EmptyView = { template: '<div></div>' };

export const router = new MelodiRouter({
  mode: 'hash',
  routes: [
    { path: '/', name: 'currency-root', component: EmptyView },
    { path: '/currencies', name: 'currency-list', component: EmptyView },
    { path: '/rates', name: 'currency-rates', component: EmptyView },
    { path: '/converter', name: 'currency-converter', component: EmptyView },
    { path: '*', name: 'currency-fallback', component: EmptyView },
  ],
});
