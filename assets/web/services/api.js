/**
 * @fileoverview Camada de serviços HTTP do frontend (acesso centralizado à API do museu).
 * Encapsula chamadas fetch, timeouts via AbortController e erros tipados para retry.
 */

/**
 * @typedef {Object} VisitResponse
 * @property {string} page Tela resultante.
 * @property {string} focus Comando alvo para foco acessível.
 * @property {boolean} large Texto ampliado ativo.
 * @property {boolean} contrast Alto contraste ativo.
 * @property {boolean} quiet Animações reduzidas ativas.
 * @property {string} era Tema visual cronológico.
 * @property {string} html Marcação semântica renderizada pela apresentação.
 */

/**
 * @typedef {Object} InteractionPayload
 * @property {string} event_type Tipo padronizado do evento.
 * @property {string} screen Tela atual.
 * @property {string} [action_command] Comando associado ao evento.
 * @property {number|null} [room_id] Número da sala (1..10), quando aplicável.
 * @property {boolean|null} [success] Resultado booleano, quando aplicável.
 * @property {Record<string, unknown>} [metadata] Metadados livres em JSON.
 */

(function initMuseumApi(global) {
  "use strict";

  const DEFAULT_TIMEOUT_MS = 8000;

  /** Erro estruturado para respostas HTTP ou falhas de rede. */
  class ApiError extends Error {
    /**
     * @param {string} message Mensagem amigável para o visitante.
     * @param {{ status?: number, retryable?: boolean }} [options]
     */
    constructor(message, { status = 0, retryable = true } = {}) {
      super(message);
      this.name = "ApiError";
      this.status = status;
      this.retryable = retryable;
    }
  }

  /**
   * Executa uma requisição JSON com timeout controlado.
   * @param {string} url Caminho relativo do endpoint.
   * @param {RequestInit} options Opções fetch.
   * @param {number} [timeoutMs] Limite de espera em milissegundos.
   * @returns {Promise<any>}
   */
  async function requestJson(url, options, timeoutMs = DEFAULT_TIMEOUT_MS) {
    const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timer = controller ? setTimeout(() => controller.abort(), timeoutMs) : null;

    try {
      const response = await fetch(url, {
        ...options,
        signal: controller ? controller.signal : undefined,
      });

      if (!response.ok) {
        let serverMessage = "";
        try {
          const errBody = await response.json();
          if (errBody && typeof errBody.error === "string") {
            serverMessage = errBody.error;
          }
        } catch {}

        throw new ApiError(
          serverMessage || `O servidor respondeu com erro (${response.status}).`,
          { status: response.status, retryable: response.status >= 500 || response.status === 408 },
        );
      }

      return await response.json();
    } catch (error) {
      if (error instanceof ApiError) throw error;
      if (error && error.name === "AbortError") {
        throw new ApiError("A requisição demorou demais para responder. Tente novamente.", {
          status: 408,
          retryable: true,
        });
      }
      throw new ApiError(
        "Conexão interrompida com o servidor do museu. Verifique se o iniciador está aberto e tente novamente.",
        { status: 0, retryable: true },
      );
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  /**
   * Envia um comando de navegação ou jogada para POST /visit.
   * @param {string} command Comando da visita (ex.: "", "map", "room/0", "pick/2").
   * @returns {Promise<VisitResponse>}
   */
  function sendVisitCommand(command) {
    return requestJson("/visit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(command),
    });
  }

  /**
   * Registra uma interação avulsa em POST /api/interactions sem bloquear a interface.
   * @param {InteractionPayload} payload Dados estruturados do evento.
   * @returns {Promise<void>}
   */
  function trackInteraction(payload) {
    return requestJson(
      "/api/interactions",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
      4000,
    ).catch(() => {});
  }

  /**
   * Consulta o status de saúde do servidor e banco SQLite.
   * @returns {Promise<Record<string, unknown>>}
   */
  function fetchHealth() {
    return requestJson("/api/health", { method: "GET" }, 4000);
  }

  /**
   * Consulta o resumo analítico agregado.
   * @returns {Promise<Record<string, any>>}
   */
  function fetchAnalyticsSummary() {
    return requestJson("/api/analytics/summary", { method: "GET" }, 5000);
  }

  /**
   * Consulta a lista de sessões registradas.
   * @param {number} [limit=30]
   * @returns {Promise<{ count: number, sessions: Array<Record<string, any>> }>}
   */
  function fetchSessions(limit = 30) {
    return requestJson(`/api/sessions?limit=${encodeURIComponent(limit)}`, { method: "GET" }, 5000);
  }

  /**
   * Consulta o histórico de interações com filtros opcionais.
   * @param {{ event_type?: string, room_id?: string|number, limit?: number }} [filters={}]
   * @returns {Promise<{ count: number, interactions: Array<Record<string, any>> }>}
   */
  function fetchInteractions(filters = {}) {
    const params = new URLSearchParams();
    if (filters.event_type) params.set("event_type", String(filters.event_type));
    if (filters.room_id) params.set("room_id", String(filters.room_id));
    params.set("limit", String(filters.limit || 50));
    return requestJson(`/api/interactions?${params.toString()}`, { method: "GET" }, 5000);
  }

  global.MuseumApi = Object.freeze({
    ApiError,
    sendVisitCommand,
    trackInteraction,
    fetchHealth,
    fetchAnalyticsSummary,
    fetchSessions,
    fetchInteractions,
  });
})(window);
