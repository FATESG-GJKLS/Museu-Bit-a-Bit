/**
 * @fileoverview Estado reativo imutável (Observable Store) para a interface do Museu Bit a Bit.
 * Cada atualização gera um novo snapshot congelado (Object.freeze) e notifica apenas
 * assinantes interessados nas propriedades que efetivamente mudaram.
 */

/**
 * @typedef {Object} AppState
 * @property {string} page Tela ativa ('home', 'map', 'intro', 'game', 'result', 'learn', 'guide', 'settings', 'reset', 'complete').
 * @property {string} era Tema visual cronológico da fase atual.
 * @property {boolean} busy Indica bloqueio temporário por requisição ou animação.
 * @property {boolean} loading Indica requisição HTTP em andamento para feedback visual.
 * @property {string} error Mensagem de erro de comunicação com a API (vazia quando sem erro).
 * @property {string|null} lastCommand Último comando enviado à API (para permitir retry em erro).
 * @property {boolean} large Preferência de texto ampliado.
 * @property {boolean} contrast Preferência de alto contraste.
 * @property {boolean} quiet Preferência de reduzir animações.
 * @property {boolean} speechOn Preferência de narração por voz.
 * @property {string} selection Rótulo acessível do controle focado.
 * @property {string} notice Mensagem de status auxiliar.
 */

/**
 * @template {Record<string, unknown>} T
 * @typedef {Object} ReactiveStore
 * @property {() => Readonly<T>} getState Retorna o snapshot atual congelado.
 * @property {(updater: Partial<T> | ((prev: Readonly<T>) => Partial<T>)) => Readonly<T>} setState Aplica atualização imutável.
 * @property {(listener: (next: Readonly<T>, prev: Readonly<T>, changedKeys: string[]) => void) => (() => void)} subscribe Assina mudanças gerais.
 * @property {<K extends keyof T>(key: K, listener: (value: T[K], prevValue: T[K], state: Readonly<T>) => void) => (() => void)} subscribeKey Assina mudanças de uma chave específica.
 */

(function initMuseumStore(global) {
  "use strict";

  /**
   * Cria uma instância de store reativo com snapshots imutáveis.
   * @template {Record<string, unknown>} T
   * @param {T} initialState Estado inicial.
   * @returns {ReactiveStore<T>}
   */
  function createStore(initialState) {
    /** @type {Readonly<T>} */
    let state = Object.freeze({ ...initialState });
    /** @type {Set<Function>} */
    const listeners = new Set();

    function getState() {
      return state;
    }

    function setState(updater) {
      const patch = typeof updater === "function" ? updater(state) : updater;
      if (!patch || typeof patch !== "object") return state;

      const changedKeys = [];
      for (const key of Object.keys(patch)) {
        if (!Object.is(state[key], patch[key])) {
          changedKeys.push(key);
        }
      }
      if (!changedKeys.length) return state;

      const prevState = state;
      state = Object.freeze({ ...state, ...patch });

      for (const listener of listeners) {
        listener(state, prevState, changedKeys);
      }
      return state;
    }

    function subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    }

    function subscribeKey(key, listener) {
      return subscribe((nextState, prevState, changedKeys) => {
        if (changedKeys.includes(key)) {
          listener(nextState[key], prevState[key], nextState);
        }
      });
    }

    return Object.freeze({
      getState,
      setState,
      subscribe,
      subscribeKey,
    });
  }

  global.MuseumStore = Object.freeze({ createStore });
})(window);
