import type { Mod, Recommendation } from './types'
import { recommendationsFor, severityRank, worstSeverity } from './registry'
import { sourceLinks } from './links'

export type SortKey = 'name' | 'category' | 'severity'
export interface Filters {
  query: string
  category: string // '' = all
  compat: '' | 'any' | 'critical'
  source: '' | 'steam' | 'nexus' | 'github'
}
export const emptyFilters = (): Filters => ({ query: '', category: '', compat: '', source: '' })

export function modDisplayName(m: Mod) {
  return m.name || m.id
}

export function filterMods(mods: Mod[], recs: Recommendation[], f: Filters): Mod[] {
  const q = f.query.trim().toLowerCase()
  return mods.filter((m) => {
    if (q && !`${m.name ?? ''}\n${m.id}`.toLowerCase().includes(q)) return false
    if (f.category && (m.category ?? 'unclassified') !== f.category) return false
    if (f.compat) {
      const rs = recs.filter((r) => r.targets?.some((t) => t.id === m.id))
      if (f.compat === 'any' && rs.length === 0) return false
      if (f.compat === 'critical' && !rs.some((r) => r.severity === 'critical')) return false
    }
    if (f.source && !sourceLinks(m.sources).some((l) => l.kind === f.source)) return false
    return true
  })
}

export function sortMods(mods: Mod[], recs: Recommendation[], key: SortKey): Mod[] {
  const cmpName = (a: Mod, b: Mod) => modDisplayName(a).localeCompare(modDisplayName(b), undefined, { sensitivity: 'base' })
  const sev = (m: Mod) => severityRank(worstSeverity(recs.filter((r) => r.targets?.some((t) => t.id === m.id))))
  const out = [...mods]
  if (key === 'category') out.sort((a, b) => (a.category ?? 'unclassified').localeCompare(b.category ?? 'unclassified') || cmpName(a, b))
  else if (key === 'severity') out.sort((a, b) => sev(a) - sev(b) || cmpName(a, b))
  else out.sort(cmpName)
  return out
}

export { recommendationsFor }
