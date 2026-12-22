import { describe, expect, it } from 'vitest'
import { messages } from '../src/lib/i18n'

const placeholders = (s: string) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort()

describe('locale parity', () => {
  const en = messages['en']
  it('en exists and locales are discovered', () => {
    expect(en).toBeTruthy()
    expect(Object.keys(messages).length).toBeGreaterThanOrEqual(2)
  })
  for (const [code, m] of Object.entries(messages)) {
    it(`${code} has the same keys as en`, () => {
      expect(Object.keys(m).sort()).toEqual(Object.keys(en).sort())
    })
    it(`${code} has the same placeholders as en`, () => {
      for (const k of Object.keys(en)) expect(placeholders(m[k] ?? ''), `${code}:${k}`).toEqual(placeholders(en[k]))
    })
    it(`${code} has meta.name and no empty strings`, () => {
      expect(m['meta.name']).toBeTruthy()
      for (const v of Object.values(m)) expect(v.trim()).not.toBe('')
    })
  }
})
