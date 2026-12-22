<script setup lang="ts">
import { links } from '../lib/links'
import { t } from '../lib/i18n'
</script>
<template>
  <div class="cta">
    <a class="btn primary" :href="links.editRegistry" target="_blank" rel="noopener noreferrer">+ {{ t('contribute.add') }}</a>
    <a class="btn" :href="links.editRegistry" target="_blank" rel="noopener noreferrer">✎ {{ t('contribute.fix') }}</a>
  </div>
</template>
