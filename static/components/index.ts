// @ts-nocheck
/**
 * Registre des composants réactifs MelodiJS du module ``melodi_currency``.
 */
import { MelodiCurrencySelect } from './melodi-currency-select.js';

export const melodiCurrencyComponents = {
  'melodi-currency-select': MelodiCurrencySelect,
  MelodiCurrencySelect,
};

if (typeof window !== 'undefined') {
  window.melodi = window.melodi || {};
  if (typeof window.melodi.registerComponents === 'function') {
    window.melodi.registerComponents(melodiCurrencyComponents);
  } else {
    window.melodi.components = Object.assign(window.melodi.components || {}, melodiCurrencyComponents);
  }
}

export { MelodiCurrencySelect };
export default melodiCurrencyComponents;
