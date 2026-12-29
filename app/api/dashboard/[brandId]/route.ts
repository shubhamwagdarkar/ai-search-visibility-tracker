import { NextRequest, NextResponse } from 'next/server'
import { db } from '@/lib/db/client'
import { brands, citations, competitors, mentions, responses, runs } from '@/lib/db/schema'
import { and, desc, eq } from 'drizzle-orm'
import type { DashboardData, Engine, MentionRateByEngine, ShareOfVoiceEntry, TopDomain } from '@/lib/types'

const ENGINES: Engine[] = ['openai', 'perplexity', 'gemini']

export async function GET(
  req: NextRequest,
  { params }: { params: Promise<{ brandId: string }> }
) {
  const { brandId } = await params
  const brandIdNum = parseInt(brandId)
  const runIdParam = req.nextUrl.searchParams.get('runId')

  const brand = await db.query.brands.findFirst({ where: eq(brands.id, brandIdNum) })
  if (!brand) return NextResponse.json({ error: 'Brand not found' }, { status: 404 })

  const competitorList = await db
    .select()
    .from(competitors)
    .where(eq(competitors.brandId, brandIdNum))

  // Find the target run
  let run
  if (runIdParam) {
    // Only accept a run that belongs to this brand; a run from another brand would score
    // this brand's names against the wrong answers and show zeros.
    run = await db.query.runs.findFirst({
      where: and(eq(runs.id, parseInt(runIdParam)), eq(runs.brandId, brandIdNum)),
    })
  } else {
    run = await db.query.runs.findFirst({
      where: and(eq(runs.brandId, brandIdNum), eq(runs.status, 'done')),
      orderBy: desc(runs.createdAt),
    })
  }

  if (!run) return NextResponse.json({ error: 'No completed run found' }, { status: 404 })

  const responseList = await db.query.responses.findMany({
    where: eq(responses.runId, run.id),
    with: { mentions: true, citations: true },
  })

  const entities = [brand.name, ...competitorList.map((c) => c.name)]

  // --- Mention rate per engine ---
  const mentionRates: MentionRateByEngine[] = ENGINES.map((engine) => {
    const engineResps = responseList.filter((r) => r.engine === engine)
    if (engineResps.length === 0) return { engine, rate: 0 }
    const mentioned = engineResps.filter((r) =>
      r.mentions.some((m) => m.entity.toLowerCase() === brand.name.toLowerCase())
    )
    return { engine, rate: Math.round((mentioned.length / engineResps.length) * 1000) / 1000 }
  }).filter((_, i) => {
    const e = ENGINES[i]
    return responseList.some((r) => r.engine === e)
  })

  // --- Share of voice ---
  const allMentions = responseList.flatMap((r) => r.mentions)
  const totalMentions = allMentions.length
  const shareOfVoice: ShareOfVoiceEntry[] = entities.map((entity) => {
    const count = allMentions.filter((m) => m.entity.toLowerCase() === entity.toLowerCase()).length
    const value = totalMentions > 0 ? count / totalMentions : 0
    return { name: entity, value: Math.round(value * 10000) / 10000, percentage: Math.round(value * 1000) / 10 }
  })

  // --- Top cited domains ---
  const allCitations = responseList.flatMap((r) => r.citations)
  const domainCounts: Record<string, number> = {}
  for (const c of allCitations) {
    if (c.domain) domainCounts[c.domain] = (domainCounts[c.domain] ?? 0) + 1
  }
  const topDomains: TopDomain[] = Object.entries(domainCounts)
    .sort(([, a], [, b]) => b - a)
    .slice(0, 10)
    .map(([domain, count]) => ({ domain, count }))

  const data: DashboardData = {
    runId: run.id,
    runLabel: run.label,
    mentionRates,
    shareOfVoice,
    topDomains,
    totalResponses: responseList.length,
  }

  return NextResponse.json(data)
}
