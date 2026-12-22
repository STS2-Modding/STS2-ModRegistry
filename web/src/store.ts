import { ref, shallowRef } from 'vue'
import { loadRegistry } from './lib/registry'
import type { Registry } from './lib/types'
import { baseLanguage } from './lib/i18n'

export const registry = shallowRef<Registry | null>(null)
export const loading = ref(false)
export const error = ref('')

export async function load(loader: () => Promise<Registry> = loadRegistry) {
  loading.value = true
  error.value = ''
  try {
    registry.value = await loader()
    baseLanguage.value = registry.value.baseLanguage
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
  }
}
