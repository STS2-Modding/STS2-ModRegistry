<script setup lang="ts">
import { computed } from 'vue'
import { label } from '../lib/i18n'
const props = defineProps<{ severity?: string }>()
const sev = computed(() => (['critical', 'recommended', 'optional'].includes(props.severity ?? '') ? props.severity : 'unknown'))
const icon = computed(() => ({ critical: '▲', recommended: '●', optional: '○', unknown: '?' })[sev.value as string])
</script>
<template>
  <span class="badge" :class="`sev-${sev}`"><span aria-hidden="true">{{ icon }}</span> {{ label('severity', severity) }}</span>
</template>
