import { NextRequest, NextResponse } from 'next/server'
import { db } from '@/lib/db/client'
import { brands, competitors, prompts } from '@/lib/db/schema'
import { eq } from 'drizzle-orm'

export async function GET(_req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const brandId = parseInt(id)

  const brand = await db.query.brands.findFirst({
    where: eq(brands.id, brandId),
    with: { competitors: true, prompts: true },
  })

  if (!brand) return NextResponse.json({ error: 'Brand not found' }, { status: 404 })
  return NextResponse.json(brand)
}

export async function DELETE(_req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const brandId = parseInt(id)
  await db.delete(brands).where(eq(brands.id, brandId))
  return NextResponse.json({ deleted: true })
}
