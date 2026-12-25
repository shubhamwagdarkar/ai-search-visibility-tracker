const RUNNER_URL = process.env.RUNNER_URL ?? 'http://localhost:8000'
const RUNNER_TOKEN = process.env.RUNNER_TOKEN ?? ''

function authHeaders(): Record<string, string> {
  return RUNNER_TOKEN ? { Authorization: `Bearer ${RUNNER_TOKEN}` } : {}
}

export interface StartRunPayload {
  engines: string[]
  samples_per_question: number
}

export interface RunnerStatus {
  status: string
  progress: Record<string, { completed: number; total: number }>
}

export async function startRun(runId: number, payload: StartRunPayload): Promise<void> {
  const res = await fetch(`${RUNNER_URL}/runs/${runId}/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify(payload),
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`Runner error: ${res.status} ${text}`)
  }
}

export async function getRunnerStatus(runId: number): Promise<RunnerStatus> {
  const res = await fetch(`${RUNNER_URL}/runs/${runId}/status`, { headers: authHeaders() })
  if (!res.ok) throw new Error(`Runner status error: ${res.status}`)
  return res.json()
}

export async function checkRunnerHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${RUNNER_URL}/health`, { signal: AbortSignal.timeout(3000) })
    return res.ok
  } catch {
    return false
  }
}
