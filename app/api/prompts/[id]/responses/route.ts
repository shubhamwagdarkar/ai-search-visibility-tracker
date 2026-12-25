import { NextRequest, NextResponse } from 'next/server'
import { db } from '@/lib/db/client'
import { prompts, responses } from '@/lib/db/schema'
import { and, eq } from 'drizzle-orm'

export async function GET(
  req: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params
  const promptId = parseInt(id)
  const runId = req.nextUrl.searchParams.get('runId')

  if (!runId) return NextResponse.json({ error: 'runId required' }, { status: 400 })

  const prompt = await db.query.prompts.findFirst({ where: eq(prompts.id, promptId) })
  if (!prompt) return NextResponse.json({ error: 'Prompt not found' }, { status: 404 })

  const responseList = await db.query.responses.findMany({
    where: and(eq(responses.promptId, promptId), eq(responses.runId, parseInt(runId))),
    with: { mentions: true, citations: true },
  })

  // Group by engine, pick sample_no = 1 as the primary view
  const byEngine = responseList.reduce(
    (acc, r) => {
      if (!acc[r.engine] || r.sampleNo < acc[r.engine].sampleNo) {
        acc[r.engine] = r
      }
      return acc
    },
    {} as Record<string, (typeof responseList)[0]>
  )

  return NextResponse.json({ prompt, responses: Object.values(byEngine) })
}
