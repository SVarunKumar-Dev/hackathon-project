import type { KavalClient } from '../api/client'
import type { AuditItem, LlmConfig, MetricsResponse } from '../api/types'

export const llmConfig: LlmConfig = {
  provider: 'openai',
  classifierModel: 'gpt-6-luna',
  chatModel: 'gpt-6.1-terra',
  keyConfigured: true,
  source: 'env',
}

export const metrics: MetricsResponse = {
  total: 7,
  byDecision: { allow: 4, block: 2, review: 1 },
  byLanguage: { tanglish: 5, english: 2 },
  maskedEntityCounts: { PAN: 2, PHONE: 1 },
  p95LatencyMs: 42,
}

export function item(overrides: Partial<AuditItem> = {}): AuditItem {
  return {
    requestId: crypto.randomUUID(),
    timestamp: '2026-12-14T08:00:00Z',
    inputMode: 'text',
    language: 'english',
    decision: 'allow',
    reasonCode: null,
    maskedMessage: 'hello',
    maskedEntities: [],
    gatewayLatencyMs: 10,
    ...overrides,
  }
}

export function fakeClient(overrides: Partial<KavalClient> = {}): KavalClient {
  return {
    getHealth: async () => ({ status: 'ok' }),
    getMetrics: async () => metrics,
    getAudit: async () => ({ items: [] }),
    getLlmConfig: async () => llmConfig,
    setLlmConfig: async (_token, update) => ({
      ...llmConfig,
      provider: update.provider,
      keyConfigured: update.provider !== 'ollama',
      source: update.apiKey ? 'dashboard' : 'env',
    }),
    ...overrides,
  }
}
