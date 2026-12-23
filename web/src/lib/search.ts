import type { Mod, Recommendation } from './types'
import { classificationOf, manifestIdsOf, recommendationsFor, severityRank, workshopIdOf, worstSeverity } from './registry'
import { sourceLinks } from './links'

export type SortKey = 'name' | 'category' | 'severity'
export interface Filters {
  query: string
  category: string // '' = all
  compat: '' | 'any' | 'critical'
  source: '' | 'steam' | 'nexus' | 'github'
  status: '' | 'confirmed' | 'inferred' | 'unverified'
}
export const emptyFilters = (): Filters => ({ query: '', category: '', compat: '', source: '', status: '' })

export function modDisplayName(m: Mod) {
  return m.name || m.id
}

export function filterMods(mods: Mod[], recs: Recommendation[], f: Filters): Mod[] {
  const q = f.query.trim().toLowerCase()
  return mods.filter((m) => {
    if (q && !`${m.name ?? ''}\n${m.id}\n${manifestIdsOf(m).join('\n')}\n${workshopIdOf(m) ?? ''}`.toLowerCase().includes(q)) return false
    if (f.status && classificationOf(m) !== f.status) return false
    if (f.category && (m.category ?? 'unclassified') !== f.category) return false
    if (f.compat) {
      const ids = manifestIdsOf(m)
      const rs = recs.filter((r) => r.targets?.some((t) => ids.includes(t.id)))
      if (f.compat === 'any' && rs.length === 0) return false
      if (f.compat === 'critical' && !rs.some((r) => r.severity === 'critical')) return false
    }
    if (f.source && !sourceLinks(m.sources).some((l) => l.kind === f.source)) return false
    return true
  })
}

export function sortMods(mods: Mod[], recs: Recommendation[], key: SortKey): Mod[] {
  const cmpName = (a: Mod, b: Mod) => modDisplayName(a).localeCompare(modDisplayName(b), undefined, { sensitivity: 'base' })
  const sev = (m: Mod) => {
    const ids = manifestIdsOf(m)
    return severityRank(worstSeverity(recs.filter((r) => r.targets?.some((t) => ids.includes(t.id)))))
  }
  const out = [...mods]
  if (key === 'category') out.sort((a, b) => (a.category ?? 'unclassified').localeCompare(b.category ?? 'unclassified') || cmpName(a, b))
  else if (key === 'severity') out.sort((a, b) => sev(a) - sev(b) || cmpName(a, b))
  else out.sort(cmpName)
  return out
}

export { recommendationsFor }
