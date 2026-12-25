import { NextRequest, NextResponse } from 'next/server'
import { db } from '@/lib/db/client'
import { runs } from '@/lib/db/schema'
import { desc, eq } from 'drizzle-orm'

export async function GET(req: NextRequest) {
  const brandId = req.nextUrl.searchParams.get('brandId')
  if (!brandId) return NextResponse.json({ error: 'brandId required' }, { status: 400 })

  const all = await db
    .select()
    .from(runs)
    .where(eq(runs.brandId, parseInt(brandId)))
    .orderBy(desc(runs.createdAt))

  return NextResponse.json(all)
}

export async function POST(req: NextRequest) {
  const body = await req.json()
  const { brandId, label, note, engines, samplesPerQuestion } = body

  if (!brandId || !label?.trim()) {
    return NextResponse.json({ error: 'brandId and label are required' }, { status: 400 })
  }

  const [run] = await db
    .insert(runs)
    .values({
      brandId,
      label: label.trim(),
      note: note ?? null,
      engines: JSON.stringify(engines ?? ['openai', 'perplexity', 'gemini']),
      samplesPerQuestion: samplesPerQuestion ?? 3,
      status: 'pending',
    })
    .returning()

  return NextResponse.json(run, { status: 201 })
}
