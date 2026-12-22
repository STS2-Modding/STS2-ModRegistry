import { describe, expect, it } from 'vitest'
import { emptyFilters, filterMods, sortMods } from '../src/lib/search'
import { releaseLink, sourceLinks, links } from '../src/lib/links'
import { latestOf, normalizeRegistry, recommendationsFor, worstSeverity } from '../src/lib/registry'
import { detectInitial, fallbackChain, formatMessage, pickLocalized, translate } from '../src/lib/i18n'
import type { Mod, Recommendation } from '../src/lib/types'

const mods: Mod[] = [
  { id: 'Zeta', name: 'Zeta Lib', category: 'library', sources: { github: { repository: 'a/b' } } },
  { id: 'alpha', name: 'Alpha Mod', category: 'gameplay', sources: { steamWorkshop: { publishedFileId: '123' } } },
  { id: 'NoName' },
  { id: 'Nx', name: 'Nexus One', category: 'gameplay', sources: { nexus: { modId: '7' } } },
]
const recs: Recommendation[] = [
  { id: 'r1', targets: [{ id: 'alpha' }], severity: 'critical' },
  { id: 'r2', targets: [{ id: 'Zeta' }, { id: 'alpha' }], severity: 'optional' },
  { id: 'r3', targets: [{ id: 'Zeta' }], severity: 'recommended' },
]
const ids = (m: Mod[]) => m.map((x) => x.id)

describe('search/filter/sort', () => {
  it('searches name and id case-insensitively', () => {
    expect(ids(filterMods(mods, recs, { ...emptyFilters(), query: 'ALPHA' }))).toEqual(['alpha'])
    expect(ids(filterMods(mods, recs, { ...emptyFilters(), query: 'noname' }))).toEqual(['NoName'])
    expect(ids(filterMods(mods, recs, { ...emptyFilters(), query: 'zeta lib' }))).toEqual(['Zeta'])
  })
  it('filters by category (missing = unclassified)', () => {
    expect(ids(filterMods(mods, recs, { ...emptyFilters(), category: 'gameplay' }))).toEqual(['alpha', 'Nx'])
    expect(ids(filterMods(mods, recs, { ...emptyFilters(), category: 'unclassified' }))).toEqual(['NoName'])
  })
  it('filters by compatibility', () => {
    expect(ids(filterMods(mods, recs, { ...emptyFilters(), compat: 'any' }))).toEqual(['Zeta', 'alpha'])
    expect(ids(filterMods(mods, recs, { ...emptyFilters(), compat: 'critical' }))).toEqual(['alpha'])
  })
  it('filters by source', () => {
    expect(ids(filterMods(mods, recs, { ...emptyFilters(), source: 'steam' }))).toEqual(['alpha'])
    expect(ids(filterMods(mods, recs, { ...emptyFilters(), source: 'nexus' }))).toEqual(['Nx'])
    expect(ids(filterMods(mods, recs, { ...emptyFilters(), source: 'github' }))).toEqual(['Zeta'])
  })
  it('sorts', () => {
    expect(ids(sortMods(mods, recs, 'name'))).toEqual(['alpha', 'Nx', 'NoName', 'Zeta'])
    expect(ids(sortMods(mods, recs, 'category'))[0]).toBe('alpha')
    expect(ids(sortMods(mods, recs, 'severity')).slice(0, 2)).toEqual(['alpha', 'Zeta'])
  })
})

describe('registry helpers', () => {
  it('normalizes bad input', () => {
    expect(normalizeRegistry(null)).toMatchObject({ mods: [], recommendations: [] })
    expect(normalizeRegistry({ mods: [{ id: 'a' }, 5, {}] }).mods).toHaveLength(1)
  })
  it('finds recommendations and worst severity', () => {
    const reg = normalizeRegistry({ mods, recommendations: recs })
    expect(recommendationsFor(reg, 'alpha')).toHaveLength(2)
    expect(worstSeverity(recommendationsFor(reg, 'alpha'))).toBe('critical')
    expect(worstSeverity([])).toBeUndefined()
  })
})

describe('links', () => {
  it('builds source links from validated fields only', () => {
    expect(sourceLinks({ steamWorkshop: { publishedFileId: '42' }, github: { repository: 'o/r' } }).map((l) => l.url)).toEqual([
      'https://steamcommunity.com/sharedfiles/filedetails/?id=42',
      'https://github.com/o/r',
    ])
    expect(sourceLinks({ steamWorkshop: { publishedFileId: '4x2', url: 'https://evil' } })).toEqual([])
    expect(sourceLinks({ github: { repository: 'javascript:alert(1)' } })).toEqual([])
    expect(sourceLinks({ github: { repository: '../x/y' } })).toEqual([])
    expect(sourceLinks({ nexus: { modId: '9' } })[0].url).toBe('https://www.nexusmods.com/slaythespire2/mods/9')
    expect(sourceLinks({ nexus: { modId: '9', url: 'https://www.nexusmods.com/x/mods/9' } })[0].url).toBe('https://www.nexusmods.com/x/mods/9')
    expect(sourceLinks({ nexus: { modId: 'a', url: 'http://evil.example' } })).toEqual([])
    expect(sourceLinks(undefined)).toEqual([])
  })
  it('builds GitHub contribution links', () => {
    expect(links.editRegistry).toBe('https://github.com/STS2-Modding/STS2-ModRegistry/edit/main/registry.json')
    expect(links.contributing).toBe('https://github.com/STS2-Modding/STS2-ModRegistry/blob/main/CONTRIBUTING.md')
  })
})

describe('i18n', () => {
  it('fallback chain: selected -> base -> en', () => {
    expect(fallbackChain('fr', 'ja')).toEqual(['fr', 'ja', 'en'])
    expect(fallbackChain('en', 'en')).toEqual(['en'])
  })
  it('localized registry text', () => {
    expect(pickLocalized({ ja: 'J', en: 'E' }, 'ja', 'en')).toBe('J')
    expect(pickLocalized({ ja: 'J', en: 'E' }, 'fr', 'ja')).toBe('J')
    expect(pickLocalized({ en: 'E' }, 'fr', 'ja')).toBe('E')
    expect(pickLocalized({ de: 'D' }, 'fr', 'ja')).toBe('D')
    expect(pickLocalized(undefined, 'ja')).toBe('')
  })
  it('translate falls back and substitutes', () => {
    const all = { en: { a: 'A {n}', b: 'B' }, ja: { a: 'あ {n}' } }
    expect(translate('a', 'ja', undefined, all, { n: 2 })).toBe('あ 2')
    expect(translate('b', 'ja', undefined, all)).toBe('B')
    expect(translate('zzz', 'ja', undefined, all)).toBe('zzz')
    expect(formatMessage('{x} {y}', { x: 1 })).toBe('1 {y}')
  })
  it('detects initial language', () => {
    const av = ['en', 'ja']
    expect(detectInitial(av, 'ja', ['en-US'])).toBe('ja')
    expect(detectInitial(av, null, ['ja-JP', 'en'])).toBe('ja')
    expect(detectInitial(av, null, ['fr-FR'])).toBe('en')
    expect(detectInitial(av, 'xx', undefined)).toBe('en')
  })
})

describe('release pages and latest releases', () => {
  it('links only GitHub releases pages', () => {
    expect(releaseLink('https://github.com/STS2-Modding/X/releases')).toBe('https://github.com/STS2-Modding/X/releases')
    expect(releaseLink('https://github.com/o/x/releases/tag/v1.0.0')).toBeDefined()
    for (const bad of ['http://github.com/o/x/releases', 'https://example.com/o/x/releases', 'https://github.com/o/x', 'javascript:alert(1)',
      'https://github.com/o/x/releases?a=1', 'https://github.com/o/x/releases/../../y', undefined]) expect(releaseLink(bad)).toBeUndefined()
  })
  it('lists the latest versions recommended for a MOD', () => {
    const reg = normalizeRegistry({ mods: [], recommendations: [
      { id: 'a', targets: [{ id: 'M' }], recommend: { id: 'P', name: 'P', latest: { version: '1.0.0' } } },
      { id: 'b', targets: [{ id: 'M' }], recommend: { id: 'Q' } },
    ] })
    expect(latestOf(reg, 'M')).toEqual([{ id: 'a', name: 'P', version: '1.0.0' }])
    expect(latestOf(reg, 'Other')).toEqual([])
  })
})
