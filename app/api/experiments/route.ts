import { NextRequest, NextResponse } from 'next/server'
import { db } from '@/lib/db/client'
import { brands, competitors, mentions, responses, runs } from '@/lib/db/schema'
import { and, eq } from 'drizzle-orm'
import type { Engine, ExperimentDiff, ShareOfVoiceEntry } from '@/lib/types'

const ENGINES: Engine[] = ['openai', 'perplexity', 'gemini']

async function getMentionRates(runId: number, brandName: string) {
  const responseList = await db.query.responses.findMany({
    where: eq(responses.runId, runId),
    with: { mentions: true },
  })

  return Object.fromEntries(
    ENGINES.map((engine) => {
      const engineResps = responseList.filter((r) => r.engine === engine)
      if (engineResps.length === 0) return [engine, 0]
      const mentioned = engineResps.filter((r) =>
        r.mentions.some((m) => m.entity.toLowerCase() === brandName.toLowerCase())
      )
      return [engine, Math.round((mentioned.length / engineResps.length) * 1000) / 1000]
    })
  )
}

async function getShareOfVoice(runId: number, brandName: string, competitorNames: string[]) {
  const responseList = await db.query.responses.findMany({
    where: eq(responses.runId, runId),
    with: { mentions: true },
  })
  const entities = [brandName, ...competitorNames]
  const allMentions = responseList.flatMap((r) => r.mentions)
  const total = allMentions.length
  return entities.map((entity) => {
    const count = allMentions.filter((m) => m.entity.toLowerCase() === entity.toLowerCase()).length
    return { name: entity, value: total > 0 ? count / total : 0, percentage: total > 0 ? (count / total) * 100 : 0 }
  })
}

export async function GET(req: NextRequest) {
  const sp = req.nextUrl.searchParams
  const brandId = sp.get('brandId')
  const runIdA = sp.get('runIdA')
  const runIdB = sp.get('runIdB')

  if (!brandId || !runIdA || !runIdB) {
    return NextResponse.json({ error: 'brandId, runIdA, runIdB required' }, { status: 400 })
  }

  const brand = await db.query.brands.findFirst({ where: eq(brands.id, parseInt(brandId)) })
  if (!brand) return NextResponse.json({ error: 'Brand not found' }, { status: 404 })

  const runA = await db.query.runs.findFirst({ where: eq(runs.id, parseInt(runIdA)) })
  const runB = await db.query.runs.findFirst({ where: eq(runs.id, parseInt(runIdB)) })
  if (!runA || !runB) return NextResponse.json({ error: 'Run not found' }, { status: 404 })

  const competitorList = await db.select().from(competitors).where(eq(competitors.brandId, brand.id))
  const competitorNames = competitorList.map((c) => c.name)

  const [ratesA, ratesB, sovA, sovB] = await Promise.all([
    getMentionRates(parseInt(runIdA), brand.name),
    getMentionRates(parseInt(runIdB), brand.name),
    getShareOfVoice(parseInt(runIdA), brand.name, competitorNames),
    getShareOfVoice(parseInt(runIdB), brand.name, competitorNames),
  ])

  const diffs: ExperimentDiff[] = ENGINES.map((engine) => ({
    engine,
    rateA: ratesA[engine] ?? 0,
    rateB: ratesB[engine] ?? 0,
    delta: Math.round(((ratesB[engine] ?? 0) - (ratesA[engine] ?? 0)) * 1000) / 1000,
  }))

  return NextResponse.json({
    brand: brand.name,
    runA: { id: runA.id, label: runA.label },
    runB: { id: runB.id, label: runB.label },
    mentionRateDiffs: diffs,
    sovA,
    sovB,
  })
}
