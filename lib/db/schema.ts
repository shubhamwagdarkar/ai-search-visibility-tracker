import {
  pgTable,
  serial,
  varchar,
  integer,
  timestamp,
  text,
} from 'drizzle-orm/pg-core'
import { relations } from 'drizzle-orm'

export const brands = pgTable('brands', {
  id: serial('id').primaryKey(),
  name: varchar('name', { length: 255 }).notNull(),
  domain: varchar('domain', { length: 255 }).notNull(),
  aliases: text('aliases'), // JSON array of other names, matched case-sensitively
  createdAt: timestamp('created_at').defaultNow().notNull(),
})

export const competitors = pgTable('competitors', {
  id: serial('id').primaryKey(),
  brandId: integer('brand_id')
    .references(() => brands.id, { onDelete: 'cascade' })
    .notNull(),
  name: varchar('name', { length: 255 }).notNull(),
  domain: varchar('domain', { length: 255 }).notNull(),
  aliases: text('aliases'), // JSON array of other names, matched case-sensitively
})

export const prompts = pgTable('prompts', {
  id: serial('id').primaryKey(),
  brandId: integer('brand_id')
    .references(() => brands.id, { onDelete: 'cascade' })
    .notNull(),
  text: text('text').notNull(),
  tag: varchar('tag', { length: 100 }), // 'comparison' | 'recommendation' | 'how-to'
})

export const runs = pgTable('runs', {
  id: serial('id').primaryKey(),
  brandId: integer('brand_id')
    .references(() => brands.id, { onDelete: 'cascade' })
    .notNull(),
  label: varchar('label', { length: 255 }).notNull(),
  note: text('note'),
  engines: text('engines').notNull().default('[]'), // JSON array
  samplesPerQuestion: integer('samples_per_question').notNull().default(3),
  status: varchar('status', { length: 50 }).notNull().default('pending'), // pending | running | done | error
  createdAt: timestamp('created_at').defaultNow().notNull(),
})

export const responses = pgTable('responses', {
  id: serial('id').primaryKey(),
  runId: integer('run_id')
    .references(() => runs.id, { onDelete: 'cascade' })
    .notNull(),
  promptId: integer('prompt_id')
    .references(() => prompts.id, { onDelete: 'cascade' })
    .notNull(),
  engine: varchar('engine', { length: 50 }).notNull(), // openai | perplexity | gemini
  sampleNo: integer('sample_no').notNull(),
  answerText: text('answer_text').notNull(),
  latencyMs: integer('latency_ms'),
})

export const mentions = pgTable('mentions', {
  id: serial('id').primaryKey(),
  responseId: integer('response_id')
    .references(() => responses.id, { onDelete: 'cascade' })
    .notNull(),
  entity: varchar('entity', { length: 255 }).notNull(),
  firstPosition: integer('first_position'),
  snippet: text('snippet'),
})

export const citations = pgTable('citations', {
  id: serial('id').primaryKey(),
  responseId: integer('response_id')
    .references(() => responses.id, { onDelete: 'cascade' })
    .notNull(),
  url: text('url').notNull(),
  domain: varchar('domain', { length: 255 }),
  rank: integer('rank'),
})

// Relations
export const brandsRelations = relations(brands, ({ many }) => ({
  competitors: many(competitors),
  prompts: many(prompts),
  runs: many(runs),
}))

export const competitorsRelations = relations(competitors, ({ one }) => ({
  brand: one(brands, { fields: [competitors.brandId], references: [brands.id] }),
}))

export const promptsRelations = relations(prompts, ({ one }) => ({
  brand: one(brands, { fields: [prompts.brandId], references: [brands.id] }),
}))

export const runsRelations = relations(runs, ({ one, many }) => ({
  brand: one(brands, { fields: [runs.brandId], references: [brands.id] }),
  responses: many(responses),
}))

export const responsesRelations = relations(responses, ({ one, many }) => ({
  run: one(runs, { fields: [responses.runId], references: [runs.id] }),
  prompt: one(prompts, { fields: [responses.promptId], references: [prompts.id] }),
  mentions: many(mentions),
  citations: many(citations),
}))

export const mentionsRelations = relations(mentions, ({ one }) => ({
  response: one(responses, { fields: [mentions.responseId], references: [responses.id] }),
}))

export const citationsRelations = relations(citations, ({ one }) => ({
  response: one(responses, { fields: [citations.responseId], references: [responses.id] }),
}))
