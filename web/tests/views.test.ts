import { beforeEach, describe, expect, it } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createMemoryHistory } from 'vue-router'
import App from '../src/App.vue'
import { makeRouter } from '../src/router'
import { load, registry } from '../src/store'
import { normalizeRegistry } from '../src/lib/registry'
import { setLanguage } from '../src/lib/i18n'

const data = normalizeRegistry({
  baseLanguage: 'en',
  updated: '2026-01-01',
  mods: [
    { id: 'Alpha', name: 'Alpha Mod', category: 'gameplay', syncPolicy: 'shared', sources: { steamWorkshop: { publishedFileId: '55' } }, reason: { en: 'English reason', ja: '日本語の理由' } },
    { id: 'Beta', name: 'Beta Mod' },
  ],
  recommendations: [
    { id: 'r', targets: [{ id: 'Alpha', versions: '<=1.0' }, { id: 'Beta' }], severity: 'critical', game: '>=0.1', reason: { en: 'Desync!' },
      fixedIn: [{ id: 'Alpha', versions: '>=1.1' }],
      recommend: { id: 'Fix', name: 'Fix Patch', kind: 'patch', versions: '>=1', sources: { github: { repository: 'o/fix' } },
        latest: { version: '1.2.0', releasePage: 'https://github.com/STS2-Modding/Fix/releases', game: '>=0.115.0', targets: [{ id: 'Alpha', versions: '<=1.0' }], pluginApi: '>=0.2 <0.3' } } },
    { id: 'r2', targets: [{ id: 'Beta' }], severity: 'optional', reason: { en: 'Second' },
      recommend: { id: 'Evil', name: 'Evil Patch', kind: 'plugin', latest: { version: '2.0', releasePage: 'javascript:alert(1)' } } },
  ],
})

async function mountAt(path: string) {
  const router = makeRouter(createMemoryHistory())
  router.push(path)
  await router.isReady()
  const w = mount(App, { global: { plugins: [router] } })
  await flushPromises()
  return w
}

beforeEach(async () => {
  setLanguage('en')
  registry.value = null
  await load(async () => data)
})

describe('list view', () => {
  it('renders mods, badge and filters by search', async () => {
    const w = await mountAt('/')
    expect(w.findAll('.mod-row')).toHaveLength(2)
    expect(w.text()).toContain('Critical')
    expect(w.text()).toContain('Fix Patch 1.2.0')
    expect(w.text()).toContain('Mega Crit')
    await w.find('input[type=search]').setValue('beta')
    expect(w.findAll('.mod-row')).toHaveLength(1)
    await w.find('input[type=search]').setValue('nothing-here')
    expect(w.text()).toContain('No MODs match')
  })
  it('switches language', async () => {
    const w = await mountAt('/')
    setLanguage('ja')
    await flushPromises()
    expect(w.text()).toContain('MOD 一覧')
  })
})

describe('detail view', () => {
  it('shows info, links, recommendation and combination', async () => {
    const w = await mountAt('/mod/Alpha')
    const t = w.text()
    expect(t).toContain('English reason')
    expect(t).toContain('Desync!')
    expect(t).toContain('Fix Patch')
    expect(t).toContain('<=1.0')
    expect(t).toContain('Beta Mod')
    expect(t).toContain('Latest release')
    expect(t).toContain('1.2.0')
    expect(t).toContain('>=0.115.0')
    expect(t).toContain('>=0.2 <0.3')
    expect(t).toContain('Not needed once fixed in')
    expect(t).toContain('>=1.1')
    const hrefs = w.findAll('a[target=_blank]').map((a) => a.attributes('href'))
    expect(hrefs).toContain('https://steamcommunity.com/sharedfiles/filedetails/?id=55')
    expect(hrefs).toContain('https://github.com/o/fix')
    expect(hrefs).toContain('https://github.com/STS2-Modding/Fix/releases')
    expect(hrefs).toContain('https://github.com/STS2-Modding/STS2-ModRegistry/edit/main/registry.json')
    for (const a of w.findAll('a[target=_blank]')) expect(a.attributes('rel')).toContain('noopener')
  })
  it('never links a release page that is not a GitHub releases page', async () => {
    const w = await mountAt('/mod/Beta')
    expect(w.text()).toContain('2.0')
    const hrefs = w.findAll('a').map((a) => a.attributes('href') ?? '')
    expect(hrefs.some((h) => h.startsWith('javascript:'))).toBe(false)
  })
  it('shows the latest release in Japanese too', async () => {
    setLanguage('ja')
    const w = await mountAt('/mod/Alpha')
    expect(w.text()).toContain('最新の公開版')
    expect(w.text()).toContain('上流で修正されると不要になる版')
  })
  it('handles an unknown id and sparse mods', async () => {
    expect((await mountAt('/mod/Nope')).text()).toContain('"Nope"')
    const w = await mountAt('/mod/Beta')
    expect(w.text()).toContain('Desync!')
  })
})

describe('entries of a newer kind', () => {
  const many = normalizeRegistry({
    baseLanguage: 'en',
    mods: [
      { id: 'Old', name: 'Old Mod', category: 'content', syncPolicy: 'shared' },
      { id: 'ws-100', name: 'Aa Guessed', category: 'content', classification: 'inferred', manifestIds: ['Old'], manifestSource: 'installed', sources: { steamWorkshop: { publishedFileId: '100' } } },
      { id: 'ws-101', name: 'Unknown Id', category: 'unclassified', classification: 'unverified', manifestIds: null, sources: { steamWorkshop: { publishedFileId: '777' } } },
      ...Array.from({ length: 150 }, (_, i) => ({ id: `ws-9${i}`, name: `Filler ${i}`, classification: 'inferred', manifestIds: null, sources: { steamWorkshop: { publishedFileId: `9${i}` } } })),
    ],
    recommendations: [{ id: 'r', targets: [{ id: 'Old' }], severity: 'recommended', reason: { en: 'Use the patch' }, recommend: { id: 'Fix', name: 'Fix Patch', kind: 'patch' } }],
  })

  it('shows how sure a classification is and never a sync policy for a guess', async () => {
    registry.value = many
    const w = await mountAt('/')
    expect(w.text()).toContain('Inferred')
    expect(w.text()).toContain('Unverified')
    const guessed = w.findAll('.mod-row').find((r) => r.text().includes('Aa Guessed'))!
    expect(guessed.text()).not.toContain('Not set')
    expect(guessed.text()).toContain('Recommended')   // found by its manifest id
  })

  it('draws the list in steps', async () => {
    registry.value = many
    const w = await mountAt('/')
    expect(w.findAll('.mod-row')).toHaveLength(100)
    await w.find('.more button').trigger('click')
    expect(w.findAll('.mod-row')).toHaveLength(153)
  })

  it('searches by Workshop ID and manifest ID, and filters by how sure', async () => {
    registry.value = many
    const w = await mountAt('/')
    await w.find('input[type=search]').setValue('777')
    expect(w.findAll('.mod-row')).toHaveLength(1)
    await w.find('input[type=search]').setValue('')
    const selects = w.findAll('select')
    const status = selects.find((s) => s.text().includes('Confirmed'))!
    await status.setValue('confirmed')
    expect(w.findAll('.mod-row')).toHaveLength(1)
  })

  it('the detail page tells the registry ID from the manifest IDs and links the same MOD', async () => {
    registry.value = many
    const w = await mountAt('/mod/ws-100')
    expect(w.text()).toContain('Registry ID')
    expect(w.text()).toContain('MOD manifest ID')
    expect(w.text()).toContain('Read from files already installed')
    expect(w.text()).toContain('Other entries for the same MOD')
    expect(w.text()).toContain('Old Mod')
    expect(w.text()).toContain('Fix Patch')
    const unknown = await mountAt('/mod/ws-101')
    expect(unknown.text()).toContain('Unknown')
    expect(unknown.text()).toContain('never makes a MOD required')
  })
})

describe('entries that disagree', () => {
  const clash = normalizeRegistry({
    baseLanguage: 'en',
    mods: [
      { id: 'ws-1', name: 'One', category: 'content', classification: 'inferred', manifestIds: ['Same'], manifestStatus: 'confirmed', sources: { steamWorkshop: { publishedFileId: '1' } } },
      { id: 'ws-2', name: 'Two', category: 'audio', classification: 'inferred', manifestIds: ['Same'], manifestStatus: 'confirmed', sources: { steamWorkshop: { publishedFileId: '2' } } },
      { id: 'ws-3', name: 'Three', category: 'audio', classification: 'inferred', manifestIds: ['Alone'], manifestStatus: 'inferred', sources: { steamWorkshop: { publishedFileId: '3' } } },
    ],
    recommendations: [],
  })

  it('marks them in the list and explains it on the page', async () => {
    registry.value = clash
    const w = await mountAt('/')
    expect(w.findAll('.chip-review')).toHaveLength(2)
    const page = await mountAt('/mod/ws-1')
    expect(page.text()).toContain('Needs review')
    expect(page.text()).toContain('does not use this entry')
    const alone = await mountAt('/mod/ws-3')
    expect(alone.text()).not.toContain('Needs review')
    expect(alone.text()).toContain('How sure the manifest ID is')
  })
})

describe('an entry judged by an AI', () => {
  const ai = normalizeRegistry({
    baseLanguage: 'ja',
    mods: [{ id: 'ws-5', name: 'Judged', category: 'content', classification: 'inferred', classifiedBy: 'ai', confidence: 'medium',
      secondaryCategories: ['audio'], suggestedSyncPolicy: 'shared', manifestIds: null, reason: { ja: '新しいカードを追加する。' },
      sources: { steamWorkshop: { publishedFileId: '5' } } }],
    recommendations: [],
  })

  it('says it is an AI judgement and keeps the proposal apart from the sync policy', async () => {
    registry.value = ai
    const list = await mountAt('/')
    expect(list.text()).toContain('AI')
    const page = await mountAt('/mod/ws-5')
    expect(page.text()).toContain('Judged by an AI')
    expect(page.text()).toContain('Confidence: medium')
    expect(page.text()).toContain('Also does')
    expect(page.text()).toContain('Proposed sync policy (AI)')
    expect(page.text()).toContain('never makes the MOD required')
    expect(page.text()).toContain('新しいカードを追加する。')
    expect(page.text()).not.toContain('Shared by everyone')
  })
})
