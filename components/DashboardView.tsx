'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import type { DashboardData } from '@/lib/types'

const ENGINE_LABELS: Record<string, string> = { openai: 'OpenAI', perplexity: 'Perplexity', gemini: 'Gemini' }

interface Brand { id: number; name: string }
interface Run { id: number; label: string; createdAt: string | Date }

const ENGINE_COLORS: Record<string, string> = {
  openai: '#10b981',
  perplexity: '#6366f1',
  gemini: '#f59e0b',
}

const SOV_COLORS = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4']

export default function DashboardView({
  allBrands,
  initialBrandId,
  allRuns,
  initialRunId,
}: {
  allBrands: Brand[]
  initialBrandId?: number
  allRuns: Run[]
  initialRunId?: number
}) {
  const router = useRouter()
  const [brandId, setBrandId] = useState(initialBrandId)
  const [runId, setRunId] = useState(initialRunId)

  // The run list comes from the server for one brand. When the brand changes, reload the page
  // for that brand so the run list (and default run) belong to it, instead of keeping a run
  // from the previous brand.
  useEffect(() => {
    setBrandId(initialBrandId)
    setRunId(initialRunId)
  }, [initialBrandId, initialRunId])

  function selectBrand(id: number) {
    setData(null)
    setBrandId(id)
    setRunId(undefined)
    router.push(`/dashboard?brandId=${id}`)
  }

  function selectRun(id: number) {
    setRunId(id)
    router.replace(`/dashboard?brandId=${brandId}&runId=${id}`)
  }
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!brandId) return
    if (runId && !allRuns.some((r) => r.id === runId)) return
    setLoading(true)
    setError('')
    const url = `/api/dashboard/${brandId}${runId ? `?runId=${runId}` : ''}`
    fetch(url)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.statusText)))
      .then(setData)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false))
  }, [brandId, runId, allRuns])

  return (
    <div className="space-y-6">
      {/* Controls */}
      <div className="flex gap-4">
        <select
          value={brandId}
          onChange={(e) => selectBrand(parseInt(e.target.value))}
          className="border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300"
        >
          {allBrands.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name}
            </option>
          ))}
        </select>
        <select
          value={runId}
          onChange={(e) => selectRun(parseInt(e.target.value))}
          className="border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none"
        >
          {allRuns.length === 0 && <option value="">No completed runs</option>}
          {allRuns.map((r) => (
            <option key={r.id} value={r.id}>
              {r.label}
            </option>
          ))}
        </select>
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}
      {loading && <p className="text-sm text-gray-400">Loading…</p>}

      {data && (
        <>
          {/* Mention rate cards */}
          <div>
            <h2 className="text-sm font-semibold text-gray-700 mb-3">Mention Rate by Engine</h2>
            <div className="grid grid-cols-3 gap-4">
              {data.mentionRates.map((m) => (
                <div
                  key={m.engine}
                  className="bg-white rounded-lg border border-gray-200 p-4 text-center"
                >
                  <div
                    className="text-3xl font-bold"
                    style={{ color: ENGINE_COLORS[m.engine] ?? '#6366f1' }}
                  >
                    {Math.round(m.rate * 100)}%
                  </div>
                  <div className="text-xs text-gray-500 mt-1">{ENGINE_LABELS[m.engine] ?? m.engine}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Share of voice */}
          <div className="bg-white rounded-lg border border-gray-200 p-6">
            <h2 className="text-sm font-semibold text-gray-700 mb-4">Share of Voice</h2>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={data.shareOfVoice} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis tickFormatter={(v) => `${Math.round(v * 100)}%`} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v: number) => `${Math.round(v * 100)}%`} />
                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                  {data.shareOfVoice.map((_, i) => (
                    <Cell key={i} fill={SOV_COLORS[i % SOV_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Top cited domains */}
          <div className="bg-white rounded-lg border border-gray-200 p-6">
            <h2 className="text-sm font-semibold text-gray-700 mb-4">Top Cited Domains</h2>
            {data.topDomains.length === 0 ? (
              <p className="text-sm text-gray-400">No citations found in this run.</p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-gray-500 border-b border-gray-100">
                    <th className="pb-2 font-medium">Domain</th>
                    <th className="pb-2 font-medium text-right">Citations</th>
                  </tr>
                </thead>
                <tbody>
                  {data.topDomains.map((d, i) => (
                    <tr key={d.domain} className="border-b border-gray-50">
                      <td className="py-1.5 text-gray-700">{d.domain}</td>
                      <td className="py-1.5 text-right text-gray-500">{d.count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          <p className="text-xs text-gray-400 text-right">
            Run: <strong>{data.runLabel}</strong> · {data.totalResponses} total responses
          </p>
        </>
      )}
    </div>
  )
}
