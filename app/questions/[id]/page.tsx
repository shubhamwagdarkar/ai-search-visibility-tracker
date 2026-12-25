import { db } from '@/lib/db/client'
import { prompts, responses } from '@/lib/db/schema'
import { and, eq } from 'drizzle-orm'
import { notFound } from 'next/navigation'

export const dynamic = 'force-dynamic'

function highlightMentions(text: string, entities: string[]): string {
  if (!entities.length) return text
  const pattern = new RegExp(
    `\\b(${entities.map((e) => e.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})\\b`,
    'gi'
  )
  return text.replace(pattern, '<mark class="bg-yellow-200 rounded px-0.5">$1</mark>')
}

export default async function QuestionDetailPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>
  searchParams: Promise<{ runId?: string }>
}) {
  const { id } = await params
  const sp = await searchParams
  const promptId = parseInt(id)
  const runId = sp.runId ? parseInt(sp.runId) : null

  const prompt = await db.query.prompts.findFirst({ where: eq(prompts.id, promptId) })
  if (!prompt) notFound()

  const responseList = runId
    ? await db.query.responses.findMany({
        where: and(eq(responses.promptId, promptId), eq(responses.runId, runId)),
        with: { mentions: true, citations: true },
      })
    : []

  const engines = ['openai', 'perplexity', 'gemini']
  const byEngine = Object.fromEntries(
    engines.map((e) => [
      e,
      responseList.filter((r) => r.engine === e && r.sampleNo === 1)[0] ?? null,
    ])
  )

  const entities = Array.from(new Set(responseList.flatMap((r) => r.mentions.map((m) => m.entity))))

  const ENGINE_LABELS: Record<string, string> = {
    openai: 'OpenAI',
    perplexity: 'Perplexity',
    gemini: 'Gemini',
  }

  return (
    <div>
      <div className="mb-6">
        <p className="text-xs text-gray-400 mb-1">Question Detail</p>
        <h1 className="text-xl font-bold text-gray-900">{prompt.text}</h1>
        {prompt.tag && (
          <span className="inline-block mt-2 text-xs bg-indigo-50 text-indigo-600 px-2 py-0.5 rounded-full">
            {prompt.tag}
          </span>
        )}
      </div>

      {!runId && (
        <p className="text-sm text-gray-400">Pass ?runId= to see answers for a specific run.</p>
      )}

      {runId && (
        <div className="grid grid-cols-3 gap-4">
          {engines.map((engine) => {
            const resp = byEngine[engine]
            return (
              <div key={engine} className="bg-white rounded-lg border border-gray-200 p-4 flex flex-col gap-3">
                <div className="font-medium text-sm text-gray-700">{ENGINE_LABELS[engine]}</div>
                {resp ? (
                  <>
                    <div
                      className="text-sm text-gray-600 leading-relaxed"
                      dangerouslySetInnerHTML={{ __html: highlightMentions(resp.answerText, entities) }}
                    />
                    {resp.latencyMs && (
                      <p className="text-xs text-gray-400">{resp.latencyMs}ms</p>
                    )}
                    {resp.citations.length > 0 && (
                      <div>
                        <p className="text-xs font-medium text-gray-500 mb-1">Citations</p>
                        <ul className="space-y-0.5">
                          {resp.citations.map((c, i) => (
                            <li key={i} className="text-xs text-indigo-600 truncate">
                              <a href={c.url} target="_blank" rel="noopener noreferrer" className="hover:underline">
                                {c.domain || c.url}
                              </a>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </>
                ) : (
                  <p className="text-sm text-gray-400">No data for this engine.</p>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
