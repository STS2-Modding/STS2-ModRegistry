<script setup lang="ts">
import { computed } from 'vue'
import { sourceLinks } from '../lib/links'
import { t } from '../lib/i18n'
import type { Sources } from '../lib/types'
const props = defineProps<{ sources?: Sources }>()
const items = computed(() => sourceLinks(props.sources))
</script>
<template>
  <ul class="plain inline-list">
    <li v-for="l in items" :key="l.kind">
      <a class="btn" :href="l.url" target="_blank" rel="noopener noreferrer" :aria-label="t('detail.openLink', { name: t('source.' + l.kind) })">{{ t('source.' + l.kind) }} ↗</a>
    </li>
  </ul>
</template>
