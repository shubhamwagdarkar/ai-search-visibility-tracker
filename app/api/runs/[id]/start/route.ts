import { NextRequest, NextResponse } from 'next/server'
import { db } from '@/lib/db/client'
import { runs } from '@/lib/db/schema'
import { eq } from 'drizzle-orm'
import { startRun } from '@/lib/runner-client'

export async function POST(_req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const runId = parseInt(id)

  const run = await db.query.runs.findFirst({ where: eq(runs.id, runId) })
  if (!run) return NextResponse.json({ error: 'Run not found' }, { status: 404 })

  const engines: string[] = JSON.parse(run.engines)
  try {
    await startRun(runId, { engines, samples_per_question: run.samplesPerQuestion })
  } catch (err) {
    // Don't leave the run stuck as "pending" when the runner never received it.
    await db.update(runs).set({ status: 'error' }).where(eq(runs.id, runId))
    return NextResponse.json(
      {
        error: `Could not reach the runner (${(err as Error).message}). Start it with: docker compose up -d db runner`,
      },
      { status: 502 }
    )
  }

  return NextResponse.json({ started: true, runId })
}
