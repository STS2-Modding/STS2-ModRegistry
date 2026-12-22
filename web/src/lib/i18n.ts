import { computed, ref } from 'vue'

type Messages = Record<string, string>
const modules = import.meta.glob<Messages>('../locales/*.json', { eager: true, import: 'default' })

/** language code -> messages, discovered from src/locales/<lang>.json */
export const messages: Record<string, Messages> = {}
for (const [path, m] of Object.entries(modules)) {
  const code = path.match(/([^/]+)\.json$/)![1]
  messages[code] = m
}
export const availableLanguages = Object.keys(messages).sort()
export const FALLBACK = 'en'
const STORAGE_KEY = 'sts2reg.lang'

/** Registry baseLanguage (set after the registry loads). */
export const baseLanguage = ref<string | undefined>()

/** selected -> baseLanguage -> en */
export function fallbackChain(lang: string | undefined, base: string | undefined): string[] {
  return [...new Set([lang, base, FALLBACK].filter((x): x is string => !!x))]
}

export function pickLocalized(text: Record<string, string> | undefined, lang: string, base?: string): string {
  if (!text || typeof text !== 'object') return ''
  for (const l of fallbackChain(lang, base)) {
    const v = text[l]
    if (typeof v === 'string' && v) return v
  }
  // also accept regional variants (ja-JP -> ja) and finally any text
  const short = lang.split('-')[0]
  if (typeof text[short] === 'string' && text[short]) return text[short]
  return Object.values(text).find((v) => typeof v === 'string' && v) ?? ''
}

export function formatMessage(s: string, params?: Record<string, string | number>): string {
  return s.replace(/\{(\w+)\}/g, (m, k) => (params && k in params ? String(params[k]) : m))
}

export function translate(key: string, lang: string, base: string | undefined, all: Record<string, Messages>, params?: Record<string, string | number>): string {
  for (const l of fallbackChain(lang, base)) {
    const v = all[l]?.[key]
    if (typeof v === 'string') return formatMessage(v, params)
  }
  return key
}

export function detectInitial(available: string[], stored: string | null | undefined, nav: readonly string[] | string | undefined): string {
  if (stored && available.includes(stored)) return stored
  const list = Array.isArray(nav) ? nav : nav ? [nav as string] : []
  for (const n of list) {
    const l = n.toLowerCase()
    const hit = available.find((a) => a.toLowerCase() === l) ?? available.find((a) => a.toLowerCase() === l.split('-')[0])
    if (hit) return hit
  }
  return available.includes(FALLBACK) ? FALLBACK : available[0]
}

function safeGet(): string | null {
  try { return localStorage.getItem(STORAGE_KEY) } catch { return null }
}

export const lang = ref(detectInitial(availableLanguages, safeGet(), typeof navigator !== 'undefined' ? (navigator.languages?.length ? navigator.languages : navigator.language) : undefined))

export function setLanguage(l: string) {
  if (!availableLanguages.includes(l)) return
  lang.value = l
  try { localStorage.setItem(STORAGE_KEY, l) } catch { /* ignore */ }
}

export function t(key: string, params?: Record<string, string | number>): string {
  return translate(key, lang.value, baseLanguage.value, messages, params)
}
export const tl = (text: Record<string, string> | undefined) => pickLocalized(text, lang.value, baseLanguage.value)

/** Label for an enum-like registry value (category, kind...), falling back to the raw value. */
export function label(prefix: string, value: string | undefined): string {
  if (!value) return t(`${prefix}.unknown`)
  const k = `${prefix}.${value}`
  const r = t(k)
  return r === k ? value : r
}
export const languageName = (code: string) => messages[code]?.['meta.name'] ?? code
export const currentLang = computed(() => lang.value)
