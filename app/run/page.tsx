import { db } from '@/lib/db/client'
import { brands } from '@/lib/db/schema'
import RunForm from '@/components/RunForm'

export const dynamic = 'force-dynamic'

export default async function RunPage() {
  const allBrands = await db.select().from(brands).orderBy(brands.createdAt)

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Start a Run</h1>
        <p className="mt-1 text-sm text-gray-500">
          Query AI engines across all buyer questions and collect visibility data.
        </p>
      </div>
      <RunForm brands={allBrands} />
    </div>
  )
}
