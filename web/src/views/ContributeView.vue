<script setup lang="ts">
import ContributeButtons from '../components/ContributeButtons.vue'
import { links } from '../lib/links'
import { t } from '../lib/i18n'
</script>
<template>
  <section class="card">
    <h1>{{ t('contribute.title') }}</h1>
    <p>{{ t('contribute.intro') }}</p>
    <ContributeButtons />
    <h2>{{ t('contribute.howto') }}</h2>
    <ol>
      <li>{{ t('contribute.step1') }}</li>
      <li>{{ t('contribute.step2') }}</li>
      <li>{{ t('contribute.step3') }}</li>
      <li>{{ t('contribute.step4') }}</li>
    </ol>
    <p><a :href="links.contributing" target="_blank" rel="noopener noreferrer">{{ t('contribute.guide') }} ↗</a></p>
  </section>
</template>
