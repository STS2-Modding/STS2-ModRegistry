<script setup lang="ts">
import { watchEffect } from 'vue'
import { RouterLink, RouterView } from 'vue-router'
import { availableLanguages, lang, languageName, setLanguage, t } from './lib/i18n'
import { error, load, loading, registry } from './store'
import { links } from './lib/links'

watchEffect(() => {
  document.documentElement.lang = lang.value
  document.title = t('app.documentTitle')
})
</script>

<template>
  <a class="skip" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="wrap header-row">
      <div>
        <RouterLink to="/" class="brand">{{ t('app.title') }}</RouterLink>
        <p class="tagline">{{ t('app.subtitle') }}</p>
      </div>
      <nav class="nav" aria-label="main">
        <RouterLink to="/">{{ t('nav.list') }}</RouterLink>
        <RouterLink to="/contribute">{{ t('nav.contribute') }}</RouterLink>
        <label class="lang">
          <span class="sr">{{ t('lang.label') }}</span>
          <select :value="lang" @change="setLanguage(($event.target as HTMLSelectElement).value)" :aria-label="t('lang.label')">
            <option v-for="l in availableLanguages" :key="l" :value="l">{{ languageName(l) }}</option>
          </select>
        </label>
      </nav>
    </div>
  </header>
  <main id="main" class="wrap">
    <p v-if="loading && !registry" role="status">{{ t('state.loading') }}</p>
    <div v-else-if="error" class="notice" role="alert">
      {{ t('state.error', { error }) }}
      <button type="button" @click="load()">{{ t('state.retry') }}</button>
    </div>
    <RouterView v-else-if="registry" />
  </main>
  <footer class="site-footer">
    <div class="wrap">
      <p><strong>{{ t('footer.unofficial') }}</strong></p>
      <p>
        {{ t('footer.data') }}
        <template v-if="registry?.updated"> / {{ t('footer.updated', { date: registry.updated }) }}</template>
        / <a :href="links.repo" target="_blank" rel="noopener noreferrer">{{ t('footer.source') }}</a>
      </p>
    </div>
  </footer>
</template>
