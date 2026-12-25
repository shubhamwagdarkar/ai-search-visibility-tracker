import { db } from '@/lib/db/client'
import { brands, runs } from '@/lib/db/schema'
import { and, desc, eq } from 'drizzle-orm'
import ExperimentView from '@/components/ExperimentView'

export const dynamic = 'force-dynamic'

export default async function ExperimentsPage() {
  const allBrands = await db.select().from(brands).orderBy(brands.createdAt)

  const completedRuns = await db
    .select()
    .from(runs)
    .where(eq(runs.status, 'done'))
    .orderBy(desc(runs.createdAt))

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Experiment Comparison</h1>
        <p className="mt-1 text-sm text-gray-500">
          Compare two labeled runs to measure how visibility changed between experiments.
        </p>
      </div>
      <ExperimentView allBrands={allBrands} completedRuns={completedRuns} />
    </div>
  )
}
