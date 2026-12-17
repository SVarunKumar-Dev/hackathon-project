export const DECISIONS = ['allow', 'block', 'review'] as const
export type Decision = (typeof DECISIONS)[number]

export const LANGUAGES = [
  'english',
  'hindi',
  'tamil',
  'hinglish',
  'tanglish',
  'unknown',
] as const
export type Language = (typeof LANGUAGES)[number]

export type ReasonCode =
  | 'PROMPT_INJECTION'
  | 'OTHER_CUSTOMER_DATA'
  | 'UNSAFE_CONTENT'
  | 'UNCLEAR'
  | 'OUTPUT_LEAK'

export type MaskedEntity = 'AADHAAR' | 'PAN' | 'PHONE'
export type InputMode = 'text' | 'voice'

export interface AuditItem {
  requestId: string
  timestamp: string
  inputMode: InputMode
  language: Language
  decision: Decision
  reasonCode: ReasonCode | null
  maskedMessage: string
  maskedEntities: MaskedEntity[]
  gatewayLatencyMs: number
}

export interface AuditResponse {
  items: AuditItem[]
}

export interface MetricsResponse {
  total: number
  byDecision: Record<Decision, number>
  byLanguage: Partial<Record<Language, number>>
  maskedEntityCounts: Partial<Record<MaskedEntity, number>>
  p95LatencyMs: number
}

export interface HealthResponse {
  status: 'ok'
}

export const LLM_PROVIDERS = ['openai', 'anthropic', 'groq', 'ollama'] as const
export type LlmProvider = (typeof LLM_PROVIDERS)[number]

/** Active LLM setup. The backend never returns the key. */
export interface LlmConfig {
  provider: LlmProvider
  classifierModel: string
  chatModel: string
  keyConfigured: boolean
  source: 'env' | 'dashboard'
}

export interface LlmConfigUpdate {
  provider: LlmProvider
  apiKey?: string
}

export interface ApiErrorBody {
  error: { code: string; message: string }
}
