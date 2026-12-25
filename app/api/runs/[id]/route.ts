import { NextRequest, NextResponse } from 'next/server'
import { db } from '@/lib/db/client'
import { responses, runs } from '@/lib/db/schema'
import { eq, sql } from 'drizzle-orm'

export async function GET(_req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const runId = parseInt(id)

  const run = await db.query.runs.findFirst({ where: eq(runs.id, runId) })
  if (!run) return NextResponse.json({ error: 'Run not found' }, { status: 404 })

  // Count completed responses per engine
  const progress = await db
    .select({ engine: responses.engine, count: sql<number>`count(*)::int` })
    .from(responses)
    .where(eq(responses.runId, runId))
    .groupBy(responses.engine)

  return NextResponse.json({ ...run, progress })
}
