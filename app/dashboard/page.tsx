import { db } from '@/lib/db/client'
import { brands, runs } from '@/lib/db/schema'
import { and, desc, eq } from 'drizzle-orm'
import DashboardView from '@/components/DashboardView'

export const dynamic = 'force-dynamic'

export default async function DashboardPage({
  searchParams,
}: {
  searchParams: Promise<{ brandId?: string; runId?: string }>
}) {
  const sp = await searchParams
  const allBrands = await db.select().from(brands).orderBy(brands.createdAt)
  const selectedBrandId = sp.brandId ? parseInt(sp.brandId) : allBrands[0]?.id

  const allRuns = selectedBrandId
    ? await db
        .select()
        .from(runs)
        .where(and(eq(runs.brandId, selectedBrandId), eq(runs.status, 'done')))
        .orderBy(desc(runs.createdAt))
    : []

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">
          Brand mention rates, share of voice, and top cited domains.
        </p>
      </div>
      <DashboardView
        allBrands={allBrands}
        initialBrandId={selectedBrandId}
        allRuns={allRuns}
        initialRunId={sp.runId ? parseInt(sp.runId) : allRuns[0]?.id}
      />
    </div>
  )
}
