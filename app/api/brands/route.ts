import { NextRequest, NextResponse } from 'next/server'
import { db } from '@/lib/db/client'
import { brands, competitors, prompts } from '@/lib/db/schema'
import { eq } from 'drizzle-orm'

export async function GET() {
  const all = await db.select().from(brands).orderBy(brands.createdAt)
  return NextResponse.json(all)
}

export async function POST(req: NextRequest) {
  const body = await req.json()
  const { name, domain, competitorList, promptList } = body

  if (!name?.trim() || !domain?.trim()) {
    return NextResponse.json({ error: 'name and domain are required' }, { status: 400 })
  }

  const [brand] = await db.insert(brands).values({ name: name.trim(), domain: domain.trim() }).returning()

  if (competitorList?.length) {
    await db.insert(competitors).values(
      competitorList.map((c: { name: string; domain: string }) => ({
        brandId: brand.id,
        name: c.name.trim(),
        domain: c.domain.trim(),
      }))
    )
  }

  if (promptList?.length) {
    await db.insert(prompts).values(
      promptList.map((p: { text: string; tag?: string }) => ({
        brandId: brand.id,
        text: p.text.trim(),
        tag: p.tag ?? null,
      }))
    )
  }

  return NextResponse.json(brand, { status: 201 })
}
