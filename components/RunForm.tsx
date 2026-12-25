'use client'

import { useState, useEffect, useRef } from 'react'

interface Brand {
  id: number
  name: string
}

type RunStatus = 'idle' | 'creating' | 'running' | 'done' | 'error'

interface Progress {
  engine: string
  completed: number
  total: number
}

export default function RunForm({ brands }: { brands: Brand[] }) {
  const [brandId, setBrandId] = useState(brands[0]?.id ?? 0)
  const [label, setLabel] = useState('')
  const [note, setNote] = useState('')
  const [engines, setEngines] = useState(['openai', 'perplexity', 'gemini'])
  const [samples, setSamples] = useState(3)
  const [status, setStatus] = useState<RunStatus>('idle')
  const [runId, setRunId] = useState<number | null>(null)
  const [progress, setProgress] = useState<Progress[]>([])
  const [error, setError] = useState('')
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  function toggleEngine(engine: string) {
    setEngines((prev) =>
      prev.includes(engine) ? prev.filter((e) => e !== engine) : [...prev, engine]
    )
  }

  async function handleStart() {
    if (!brandId || !label.trim()) {
      setError('Select a brand and enter a run label.')
      return
    }
    if (engines.length === 0) {
      setError('Select at least one engine.')
      return
    }
    setError('')
    setStatus('creating')

    try {
      // Create run
      const createRes = await fetch('/api/runs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ brandId, label: label.trim(), note, engines, samplesPerQuestion: samples }),
      })
      if (!createRes.ok) throw new Error(await createRes.text())
      const run = await createRes.json()
      setRunId(run.id)

      // Start run
      const startRes = await fetch(`/api/runs/${run.id}/start`, { method: 'POST' })
      if (!startRes.ok) throw new Error(await startRes.text())

      setStatus('running')
    } catch (e) {
      setError((e as Error).message)
      setStatus('error')
    }
  }

  // Poll for status while running
  useEffect(() => {
    if (status !== 'running' || runId === null) return

    pollRef.current = setInterval(async () => {
      try {
        const res = await fetch(`/api/runs/${runId}`)
        const data = await res.json()

        const prog: Progress[] = (data.progress ?? []).map(
          (p: { engine: string; count: number }) => ({
            engine: p.engine,
            completed: p.count,
            total: data.samplesPerQuestion * 25, // approx
          })
        )
        setProgress(prog)

        if (data.status === 'done') {
          setStatus('done')
          clearInterval(pollRef.current!)
        } else if (data.status === 'error') {
          setStatus('error')
          setError('Run encountered an error. Check runner logs.')
          clearInterval(pollRef.current!)
        }
      } catch {
        // ignore transient polling errors
      }
    }, 2500)

    return () => clearInterval(pollRef.current!)
  }, [status, runId])

  const ENGINE_LABELS: Record<string, string> = {
    openai: 'OpenAI',
    perplexity: 'Perplexity',
    gemini: 'Gemini',
  }

  return (
    <div className="max-w-2xl space-y-6">
      {/* Config */}
      <div className="bg-white rounded-lg border border-gray-200 p-6 space-y-4">
        <div>
          <label className="block text-xs font-medium text-gray-600 mb-1">Brand</label>
          <select
            value={brandId}
            onChange={(e) => setBrandId(parseInt(e.target.value))}
            className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300"
          >
            {brands.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name}
              </option>
            ))}
          </select>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Run label</label>
            <input
              value={label}
              onChange={(e) => setLabel(e.target.value)}
              placeholder="e.g. baseline"
              className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Samples / question</label>
            <select
              value={samples}
              onChange={(e) => setSamples(parseInt(e.target.value))}
              className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none"
            >
              {[1, 2, 3, 5].map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-600 mb-1">Note (optional)</label>
          <input
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="e.g. After publishing FAQ page"
            className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-600 mb-2">Engines</label>
          <div className="flex gap-3">
            {Object.entries(ENGINE_LABELS).map(([key, label]) => (
              <label key={key} className="flex items-center gap-1.5 text-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={engines.includes(key)}
                  onChange={() => toggleEngine(key)}
                  className="accent-indigo-600"
                />
                {label}
              </label>
            ))}
          </div>
        </div>
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}

      {/* Start button */}
      {(status === 'idle' || status === 'error') && (
        <button
          onClick={handleStart}
          className="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-2.5 rounded-lg text-sm transition-colors"
        >
          Start Run
        </button>
      )}

      {/* Progress */}
      {(status === 'creating' || status === 'running') && (
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <p className="text-sm font-medium text-gray-700 mb-4">
            {status === 'creating' ? 'Starting run…' : 'Running queries…'}
          </p>
          {progress.length > 0 ? (
            <div className="space-y-3">
              {progress.map((p) => (
                <div key={p.engine}>
                  <div className="flex justify-between text-xs text-gray-500 mb-1">
                    <span>{ENGINE_LABELS[p.engine] ?? p.engine}</span>
                    <span>
                      {p.completed} / {p.total}
                    </span>
                  </div>
                  <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className="h-2 bg-indigo-500 rounded-full transition-all"
                      style={{ width: `${p.total > 0 ? (p.completed / p.total) * 100 : 0}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="flex gap-1">
              {[0, 1, 2].map((i) => (
                <div
                  key={i}
                  className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce"
                  style={{ animationDelay: `${i * 0.15}s` }}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {status === 'done' && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-4 text-sm text-green-800">
          Run complete. <a href="/dashboard" className="underline font-medium">View dashboard →</a>
        </div>
      )}
    </div>
  )
}
