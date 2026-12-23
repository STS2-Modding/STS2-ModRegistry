import type { Mod, Recommendation, Registry } from './types'

/** Normalise untrusted JSON into a Registry; tolerates missing optional fields. */
export function normalizeRegistry(raw: unknown): Registry {
  const r = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>
  const arr = <T>(v: unknown): T[] => (Array.isArray(v) ? (v as T[]) : [])
  return {
    schema: typeof r.schema === 'number' ? r.schema : undefined,
    updated: typeof r.updated === 'string' ? r.updated : undefined,
    baseLanguage: typeof r.baseLanguage === 'string' ? r.baseLanguage : undefined,
    mods: arr<Mod>(r.mods).filter((m) => m && typeof m.id === 'string'),
    recommendations: arr<Recommendation>(r.recommendations).filter((x) => x && typeof x.id === 'string'),
  }
}

export async function loadRegistry(url = './registry.json'): Promise<Registry> {
  const res = await fetch(url, { cache: 'no-cache' })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return normalizeRegistry(await res.json())
}

/** The MOD ids recommendations refer to: the manifest ids. An older entry's own id is one; a newer entry says them. */
export function manifestIdsOf(m: Mod): string[] {
  if (m.manifestIds === undefined) return [m.id]
  return Array.isArray(m.manifestIds) ? m.manifestIds : []
}

const idsOf = (target: Mod | string): string[] => (typeof target === 'string' ? [target] : manifestIdsOf(target))

export function recommendationsFor(reg: Registry, target: Mod | string): Recommendation[] {
  const ids = idsOf(target)
  return reg.recommendations.filter((r) => r.targets?.some((t) => ids.includes(t.id)))
}

const RANK = { confirmed: 0, inferred: 1, unverified: 2 } as const
const rankOf = (v: unknown, fallback: keyof typeof RANK): number => RANK[(typeof v === 'string' && v in RANK ? v : fallback) as keyof typeof RANK]

/** How sure a finding by manifest id is: the less sure of the category and the manifest ids (0 confirmed, 1 inferred, 2 not). */
export function sureness(m: Mod): number {
  return Math.max(rankOf(m.classification, 'confirmed'), rankOf(m.manifestStatus, m.manifestIds === undefined ? 'confirmed' : 'unverified'))
}

const reviewCache = new WeakMap<Registry, Set<string>>()

/** Entries that contradict each other: the most certain entries for one manifest id disagree about the category or the
 *  policy. The order of the file never settles that, so readers (DPS too) give no answer for them. */
export function needsReview(reg: Registry): Set<string> {
  const cached = reviewCache.get(reg)
  if (cached) return cached
  const groups = new Map<string, Mod[]>()
  for (const m of reg.mods) for (const id of manifestIdsOf(m)) {
    const key = id.toLowerCase()
    groups.set(key, [...(groups.get(key) ?? []), m])
  }
  const flagged = new Set<string>()
  for (const mods of groups.values()) {
    const top = Math.min(...mods.map(sureness))
    const best = mods.filter((m) => sureness(m) === top)
    if (new Set(best.map((m) => `${m.category ?? 'unclassified'}|${m.syncPolicy ?? ''}`)).size > 1) best.forEach((m) => flagged.add(m.id))
  }
  reviewCache.set(reg, flagged)
  return flagged
}

export const classificationOf = (m: Mod): 'confirmed' | 'inferred' | 'unverified' =>
  m.classification === 'inferred' || m.classification === 'unverified' ? m.classification : 'confirmed'

/** Who judged the category. A confirmed entry without the field was checked by a person; any other was a rule-based guess. */
export const classifiedByOf = (m: Mod): 'human' | 'ai' | 'rules' =>
  m.classifiedBy === 'ai' || m.classifiedBy === 'rules' || m.classifiedBy === 'human' ? m.classifiedBy : classificationOf(m) === 'confirmed' ? 'human' : 'rules'

export const workshopIdOf = (m: Mod): string | undefined => m.sources?.steamWorkshop?.publishedFileId

/** Other entries for the same MOD: they share a manifest id (another place it is distributed from). */
export function sameModAs(reg: Registry, m: Mod): Mod[] {
  const ids = manifestIdsOf(m)
  if (!ids.length) return []
  return reg.mods.filter((o) => o !== m && manifestIdsOf(o).some((id) => ids.includes(id)))
}

/** The newest published version of each patch or plugin recommended for this MOD, for the list. */
export function latestOf(reg: Registry, modId: Mod | string): { id: string; name: string; version: string }[] {
  return recommendationsFor(reg, modId).flatMap((r) => {
    const version = r.recommend?.latest?.version
    return version ? [{ id: r.id, name: r.recommend?.name || r.recommend?.id || r.id, version }] : []
  })
}

const SEV_ORDER: Record<string, number> = { critical: 0, recommended: 1, optional: 2 }
export const severityRank = (s?: string) => SEV_ORDER[s ?? ''] ?? 3

export function worstSeverity(recs: Recommendation[]): string | undefined {
  return [...recs].sort((a, b) => severityRank(a.severity) - severityRank(b.severity))[0]?.severity
}

export function versionsText(v: string | string[] | undefined): string {
  if (Array.isArray(v)) return v.join(', ')
  return typeof v === 'string' ? v : ''
}
