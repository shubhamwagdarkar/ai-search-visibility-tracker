import { db } from '../lib/db/client'
import { brands, competitors, prompts } from '../lib/db/schema'

async function seed() {
  console.log('Seeding demo brand: Notion...')

  const existing = await db.select().from(brands)
  if (existing.some((b) => b.name === 'Notion')) {
    console.log('Demo brand already exists. Skipping.')
    process.exit(0)
  }

  const [brand] = await db
    .insert(brands)
    .values({ name: 'Notion', domain: 'notion.so' })
    .returning()

  await db.insert(competitors).values([
    { brandId: brand.id, name: 'Obsidian', domain: 'obsidian.md' },
    { brandId: brand.id, name: 'Evernote', domain: 'evernote.com' },
    { brandId: brand.id, name: 'Roam Research', domain: 'roamresearch.com' },
    { brandId: brand.id, name: 'Logseq', domain: 'logseq.com' },
    { brandId: brand.id, name: 'Craft', domain: 'craft.do' },
  ])

  await db.insert(prompts).values([
    { brandId: brand.id, text: 'What is the best note-taking app for students in 2025?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Best note-taking app for remote teams?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Notion vs Obsidian: which is better for personal use?', tag: 'comparison' },
    { brandId: brand.id, text: 'What is the best app for personal knowledge management?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Best free note-taking app for professionals?', tag: 'recommendation' },
    { brandId: brand.id, text: 'What note-taking app do writers prefer?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Best note-taking app with AI features?', tag: 'recommendation' },
    { brandId: brand.id, text: 'How do teams collaborate on shared notes?', tag: 'how-to' },
    { brandId: brand.id, text: 'What is the best app to replace Evernote?', tag: 'comparison' },
    { brandId: brand.id, text: 'Best note-taking app that works offline?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Note-taking app with the best markdown support?', tag: 'recommendation' },
    { brandId: brand.id, text: 'What app is best for building a second brain?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Best note-taking app for project management?', tag: 'recommendation' },
    { brandId: brand.id, text: 'What note-taking app works best on iPhone?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Best note-taking app for graduate students?', tag: 'recommendation' },
    { brandId: brand.id, text: 'What is the best app for daily journaling?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Best note-taking app for software developers?', tag: 'recommendation' },
    { brandId: brand.id, text: 'How do I organize thousands of notes effectively?', tag: 'how-to' },
    { brandId: brand.id, text: 'What note-taking app has the best search?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Best note-taking app for research and citations?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Notion vs Evernote: which should I choose?', tag: 'comparison' },
    { brandId: brand.id, text: 'What note-taking app is best for visual thinkers?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Best note-taking app for content creators?', tag: 'recommendation' },
    { brandId: brand.id, text: 'What do productivity coaches recommend for note-taking?', tag: 'recommendation' },
    { brandId: brand.id, text: 'Best note-taking app for entrepreneurs and startups?', tag: 'recommendation' },
  ])

  console.log(`Done. Brand ID: ${brand.id}, 5 competitors, 25 prompts.`)
  process.exit(0)
}

seed().catch((e) => {
  console.error(e)
  process.exit(1)
})
