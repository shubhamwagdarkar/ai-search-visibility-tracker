import { db } from '@/lib/db/client'
import { brands } from '@/lib/db/schema'
import BrandSetupForm from '@/components/BrandSetupForm'

export const dynamic = 'force-dynamic'

export default async function SetupPage() {
  const allBrands = await db.select().from(brands).orderBy(brands.createdAt)

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Brand Setup</h1>
        <p className="mt-1 text-sm text-gray-500">
          Configure the brand, competitors, and questions to track.
        </p>
      </div>
      <BrandSetupForm brands={allBrands} />
    </div>
  )
}
