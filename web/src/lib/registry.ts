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

export function recommendationsFor(reg: Registry, modId: string): Recommendation[] {
  return reg.recommendations.filter((r) => r.targets?.some((t) => t.id === modId))
}

/** The newest published version of each patch or plugin recommended for this MOD, for the list. */
export function latestOf(reg: Registry, modId: string): { id: string; name: string; version: string }[] {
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
