export type Engine = 'openai' | 'perplexity' | 'gemini'

export interface MentionRateByEngine {
  engine: Engine
  rate: number
}

export interface ShareOfVoiceEntry {
  name: string
  value: number
  percentage: number
}

export interface TopDomain {
  domain: string
  count: number
}

export interface DashboardData {
  runId: number
  runLabel: string
  mentionRates: MentionRateByEngine[]
  shareOfVoice: ShareOfVoiceEntry[]
  topDomains: TopDomain[]
  totalResponses: number
}

export interface ExperimentDiff {
  engine: Engine
  rateA: number
  rateB: number
  delta: number
}

export interface BrandWithRelations {
  id: number
  name: string
  domain: string
  competitors: { id: number; name: string; domain: string }[]
  prompts: { id: number; text: string; tag: string | null }[]
}
