'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'

interface Brand {
  id: number
  name: string
  domain: string
}

interface Competitor {
  name: string
  domain: string
}

interface Prompt {
  text: string
  tag: string
}

const DEMO_COMPETITORS: Competitor[] = [
  { name: 'Obsidian', domain: 'obsidian.md' },
  { name: 'Evernote', domain: 'evernote.com' },
  { name: 'Roam Research', domain: 'roamresearch.com' },
  { name: 'Logseq', domain: 'logseq.com' },
  { name: 'Craft', domain: 'craft.do' },
]

const DEMO_PROMPTS: Prompt[] = [
  { text: 'What is the best note-taking app for students in 2025?', tag: 'recommendation' },
  { text: 'Best note-taking app for remote teams?', tag: 'recommendation' },
  { text: 'Notion vs Obsidian: which is better for personal use?', tag: 'comparison' },
  { text: 'What is the best app for personal knowledge management?', tag: 'recommendation' },
  { text: 'Best free note-taking app for professionals?', tag: 'recommendation' },
  { text: 'What note-taking app do writers prefer?', tag: 'recommendation' },
  { text: 'Best note-taking app with AI features?', tag: 'recommendation' },
  { text: 'How do teams collaborate on shared notes?', tag: 'how-to' },
  { text: 'What is the best app to replace Evernote?', tag: 'comparison' },
  { text: 'Best note-taking app that works offline?', tag: 'recommendation' },
  { text: 'Note-taking app with the best markdown support?', tag: 'recommendation' },
  { text: 'What app is best for building a second brain?', tag: 'recommendation' },
  { text: 'Best note-taking app for project management?', tag: 'recommendation' },
  { text: 'What note-taking app works best on iPhone?', tag: 'recommendation' },
  { text: 'Best note-taking app for graduate students?', tag: 'recommendation' },
  { text: 'What is the best app for daily journaling?', tag: 'recommendation' },
  { text: 'Best note-taking app for software developers?', tag: 'recommendation' },
  { text: 'How do I organize thousands of notes effectively?', tag: 'how-to' },
  { text: 'What note-taking app has the best search?', tag: 'recommendation' },
  { text: 'Best note-taking app for research and citations?', tag: 'recommendation' },
  { text: 'Notion vs Evernote: which should I choose?', tag: 'comparison' },
  { text: 'What note-taking app is best for visual thinkers?', tag: 'recommendation' },
  { text: 'Best note-taking app for content creators?', tag: 'recommendation' },
  { text: 'What do productivity coaches recommend for note-taking?', tag: 'recommendation' },
  { text: 'Best note-taking app for entrepreneurs and startups?', tag: 'recommendation' },
]

export default function BrandSetupForm({ brands }: { brands: Brand[] }) {
  const router = useRouter()
  const [name, setName] = useState('')
  const [domain, setDomain] = useState('')
  const [competitorList, setCompetitorList] = useState<Competitor[]>([{ name: '', domain: '' }])
  const [promptList, setPromptList] = useState<Prompt[]>([{ text: '', tag: 'recommendation' }])
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  function loadDemo() {
    setName('Notion')
    setDomain('notion.so')
    setCompetitorList(DEMO_COMPETITORS)
    setPromptList(DEMO_PROMPTS)
  }

  async function handleSave() {
    if (!name.trim() || !domain.trim()) {
      setError('Brand name and domain are required.')
      return
    }
    setSaving(true)
    setError('')
    try {
      const res = await fetch('/api/brands', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name,
          domain,
          competitorList: competitorList.filter((c) => c.name.trim()),
          promptList: promptList.filter((p) => p.text.trim()),
        }),
      })
      if (!res.ok) throw new Error(await res.text())
      router.refresh()
      router.push('/run')
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Existing brands */}
      <div className="lg:col-span-1">
        <div className="bg-white rounded-lg border border-gray-200 p-4">
          <h2 className="font-semibold text-gray-900 mb-3">Existing Brands</h2>
          {brands.length === 0 ? (
            <p className="text-sm text-gray-400">No brands yet.</p>
          ) : (
            <ul className="space-y-2">
              {brands.map((b) => (
                <li key={b.id} className="text-sm text-gray-700 flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-indigo-400 inline-block" />
                  {b.name}
                  <span className="text-gray-400 text-xs">{b.domain}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* New brand form */}
      <div className="lg:col-span-2 space-y-6">
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-900">New Brand</h2>
            <button
              onClick={loadDemo}
              className="text-xs text-indigo-600 hover:text-indigo-800 underline"
            >
              Load demo (Notion)
            </button>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Brand name</label>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Notion"
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Domain</label>
              <input
                value={domain}
                onChange={(e) => setDomain(e.target.value)}
                placeholder="notion.so"
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300"
              />
            </div>
          </div>
        </div>

        {/* Competitors */}
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="font-semibold text-gray-900 mb-4">Competitors</h2>
          <div className="space-y-2">
            {competitorList.map((c, i) => (
              <div key={i} className="flex gap-2">
                <input
                  value={c.name}
                  onChange={(e) => {
                    const updated = [...competitorList]
                    updated[i] = { ...updated[i], name: e.target.value }
                    setCompetitorList(updated)
                  }}
                  placeholder="Competitor name"
                  className="flex-1 border border-gray-300 rounded px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300"
                />
                <input
                  value={c.domain}
                  onChange={(e) => {
                    const updated = [...competitorList]
                    updated[i] = { ...updated[i], domain: e.target.value }
                    setCompetitorList(updated)
                  }}
                  placeholder="domain.com"
                  className="w-36 border border-gray-300 rounded px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300"
                />
                <button
                  onClick={() => setCompetitorList(competitorList.filter((_, j) => j !== i))}
                  className="text-gray-400 hover:text-red-500 text-xs px-2"
                >
                  ✕
                </button>
              </div>
            ))}
          </div>
          <button
            onClick={() => setCompetitorList([...competitorList, { name: '', domain: '' }])}
            className="mt-3 text-sm text-indigo-600 hover:text-indigo-800"
          >
            + Add competitor
          </button>
        </div>

        {/* Prompts */}
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <h2 className="font-semibold text-gray-900 mb-4">
            Buyer Questions <span className="text-gray-400 font-normal text-sm">({promptList.filter((p) => p.text.trim()).length})</span>
          </h2>
          <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
            {promptList.map((p, i) => (
              <div key={i} className="flex gap-2">
                <input
                  value={p.text}
                  onChange={(e) => {
                    const updated = [...promptList]
                    updated[i] = { ...updated[i], text: e.target.value }
                    setPromptList(updated)
                  }}
                  placeholder="e.g. Best note-taking app for students?"
                  className="flex-1 border border-gray-300 rounded px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300"
                />
                <select
                  value={p.tag}
                  onChange={(e) => {
                    const updated = [...promptList]
                    updated[i] = { ...updated[i], tag: e.target.value }
                    setPromptList(updated)
                  }}
                  className="w-36 border border-gray-300 rounded px-2 py-1.5 text-sm text-gray-600 focus:outline-none"
                >
                  <option value="recommendation">recommendation</option>
                  <option value="comparison">comparison</option>
                  <option value="how-to">how-to</option>
                </select>
                <button
                  onClick={() => setPromptList(promptList.filter((_, j) => j !== i))}
                  className="text-gray-400 hover:text-red-500 text-xs px-2"
                >
                  ✕
                </button>
              </div>
            ))}
          </div>
          <button
            onClick={() => setPromptList([...promptList, { text: '', tag: 'recommendation' }])}
            className="mt-3 text-sm text-indigo-600 hover:text-indigo-800"
          >
            + Add question
          </button>
        </div>

        {error && <p className="text-sm text-red-600">{error}</p>}

        <button
          onClick={handleSave}
          disabled={saving}
          className="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-2.5 px-4 rounded-lg text-sm transition-colors disabled:opacity-50"
        >
          {saving ? 'Saving…' : 'Save Brand & Continue →'}
        </button>
      </div>
    </div>
  )
}
