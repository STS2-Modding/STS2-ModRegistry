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
