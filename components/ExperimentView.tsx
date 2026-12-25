'use client'

import { useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import type { ExperimentDiff } from '@/lib/types'

interface Brand { id: number; name: string }
interface Run { id: number; label: string; brandId: number }

interface ExperimentResult {
  brand: string
  runA: { id: number; label: string }
  runB: { id: number; label: string }
  mentionRateDiffs: ExperimentDiff[]
  sovA: { name: string; value: number }[]
  sovB: { name: string; value: number }[]
}

export default function ExperimentView({
  allBrands,
  completedRuns,
}: {
  allBrands: Brand[]
  completedRuns: Run[]
}) {
  const [brandId, setBrandId] = useState(allBrands[0]?.id)
  const [runIdA, setRunIdA] = useState<number | undefined>()
  const [runIdB, setRunIdB] = useState<number | undefined>()
  const [result, setResult] = useState<ExperimentResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const runsForBrand = completedRuns.filter((r) => r.brandId === brandId)

  async function compare() {
    if (!brandId || !runIdA || !runIdB) {
      setError('Select brand and both runs.')
      return
    }
    if (runIdA === runIdB) {
      setError('Select two different runs.')
      return
    }
    setError('')
    setLoading(true)
    try {
      const res = await fetch(
        `/api/experiments?brandId=${brandId}&runIdA=${runIdA}&runIdB=${runIdB}`
      )
      if (!res.ok) throw new Error(await res.text())
      setResult(await res.json())
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setLoading(false)
    }
  }

  const sovChartData = result?.sovA.map((a) => ({
    name: a.name,
    [result.runA.label]: Math.round(a.value * 100),
    [result.runB.label]: Math.round((result.sovB.find((b) => b.name === a.name)?.value ?? 0) * 100),
  }))

  return (
    <div className="max-w-4xl space-y-6">
      {/* Controls */}
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <div className="grid grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Brand</label>
            <select
              value={brandId}
              onChange={(e) => { setBrandId(parseInt(e.target.value)); setRunIdA(undefined); setRunIdB(undefined) }}
              className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none"
            >
              {allBrands.map((b) => (
                <option key={b.id} value={b.id}>{b.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Run A (baseline)</label>
            <select
              value={runIdA ?? ''}
              onChange={(e) => setRunIdA(parseInt(e.target.value))}
              className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none"
            >
              <option value="">— select —</option>
              {runsForBrand.map((r) => (
                <option key={r.id} value={r.id}>{r.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Run B (variant)</label>
            <select
              value={runIdB ?? ''}
              onChange={(e) => setRunIdB(parseInt(e.target.value))}
              className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none"
            >
              <option value="">— select —</option>
              {runsForBrand.map((r) => (
                <option key={r.id} value={r.id}>{r.label}</option>
              ))}
            </select>
          </div>
        </div>
        {error && <p className="text-sm text-red-600 mt-3">{error}</p>}
        <button
          onClick={compare}
          disabled={loading}
          className="mt-4 bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-2 px-6 rounded-lg text-sm transition-colors disabled:opacity-50"
        >
          {loading ? 'Comparing…' : 'Compare'}
        </button>
      </div>

      {result && (
        <>
          {/* Mention rate delta cards */}
          <div>
            <h2 className="text-sm font-semibold text-gray-700 mb-3">
              Mention Rate Change ({result.runA.label} → {result.runB.label})
            </h2>
            <div className="grid grid-cols-3 gap-4">
              {result.mentionRateDiffs.map((d) => (
                <div
                  key={d.engine}
                  className="bg-white rounded-lg border border-gray-200 p-4 text-center"
                >
                  <div className="text-xs text-gray-400 capitalize mb-2">{d.engine}</div>
                  <div className="flex items-center justify-center gap-3 text-sm text-gray-600">
                    <span>{Math.round(d.rateA * 100)}%</span>
                    <span className="text-gray-300">→</span>
                    <span>{Math.round(d.rateB * 100)}%</span>
                  </div>
                  <div
                    className={`text-2xl font-bold mt-1 ${
                      d.delta > 0 ? 'text-green-600' : d.delta < 0 ? 'text-red-500' : 'text-gray-400'
                    }`}
                  >
                    {d.delta >= 0 ? '+' : ''}
                    {Math.round(d.delta * 100)}pp
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* SOV comparison */}
          <div className="bg-white rounded-lg border border-gray-200 p-6">
            <h2 className="text-sm font-semibold text-gray-700 mb-4">Share of Voice Comparison</h2>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={sovChartData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Legend />
                <Bar dataKey={result.runA.label} fill="#6366f1" radius={[3, 3, 0, 0]} />
                <Bar dataKey={result.runB.label} fill="#10b981" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </div>
  )
}
