<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { registry } from '../store'
import { recommendationsFor, severityRank, versionsText } from '../lib/registry'
import { label, t, tl } from '../lib/i18n'
import { modDisplayName } from '../lib/search'
import { releaseLink, sourceLinks } from '../lib/links'
import SeverityBadge from '../components/SeverityBadge.vue'
import SourceLinks from '../components/SourceLinks.vue'
import ContributeButtons from '../components/ContributeButtons.vue'

const props = defineProps<{ id: string }>()
const mod = computed(() => registry.value?.mods.find((m) => m.id === props.id))
const recs = computed(() =>
  recommendationsFor(registry.value!, props.id).sort((a, b) => severityRank(a.severity) - severityRank(b.severity)),
)
const known = (id: string) => registry.value?.mods.some((m) => m.id === id)
const nameOf = (id: string) => { const m = registry.value?.mods.find((x) => x.id === id); return m ? modDisplayName(m) : id }
const sync = computed(() => mod.value?.syncPolicy)
</script>

<template>
  <section v-if="!mod" class="card">
    <p>{{ t('detail.notFound', { id }) }}</p>
    <RouterLink to="/">← {{ t('detail.back') }}</RouterLink>
  </section>
  <article v-else>
    <RouterLink to="/" class="back">← {{ t('detail.back') }}</RouterLink>
    <h1 class="title">{{ modDisplayName(mod) }}</h1>

    <section class="card">
      <h2>{{ t('detail.basic') }}</h2>
      <dl class="kv">
        <dt>{{ t('detail.id') }}</dt><dd><code>{{ mod.id }}</code></dd>
        <dt>{{ t('detail.category') }}</dt><dd>{{ label('category', mod.category ?? 'unclassified') }}</dd>
        <dt>{{ t('detail.sync') }}</dt>
        <dd>{{ label('sync', sync) }}<br /><small class="muted">{{ t(`sync.${sync && ['shared', 'optional', 'local'].includes(sync) ? sync : 'unknown'}.desc`) }}</small></dd>
        <dt>{{ t('detail.versions') }}</dt><dd>{{ versionsText(mod.versions) || t('detail.none') }}</dd>
        <dt>{{ t('detail.verified') }}</dt>
        <dd>
          <span v-if="!mod.verifiedGame?.length">{{ t('detail.none') }}</span>
          <span v-for="v in mod.verifiedGame" :key="v" class="chip">{{ v }}</span>
        </dd>
      </dl>
    </section>

    <section class="card">
      <h2>{{ t('detail.reason') }}</h2>
      <p>{{ tl(mod.reason) || t('detail.noReason') }}</p>
    </section>

    <section class="card">
      <h2>{{ t('detail.sources') }}</h2>
      <SourceLinks v-if="sourceLinks(mod.sources).length" :sources="mod.sources" />
      <p v-else class="muted">{{ t('detail.noSources') }}</p>
    </section>

    <section class="card">
      <h2>{{ t('detail.issues') }}</h2>
      <p v-if="!recs.length" class="muted">{{ t('detail.noIssues') }}</p>
      <div v-for="r in recs" :key="r.id" class="rec" :class="`sev-border-${r.severity}`">
        <div class="rec-head">
          <SeverityBadge :severity="r.severity" />
          <strong>{{ label('kind', r.recommend?.kind) }}: {{ r.recommend?.name || r.recommend?.id || r.id }}</strong>
        </div>
        <p>{{ tl(r.reason) }}</p>
        <dl class="kv small">
          <template v-for="tg in r.targets?.filter((x) => x.id === id)" :key="tg.id">
            <template v-if="tg.versions"><dt>{{ t('detail.appliesTo') }}</dt><dd><code>{{ tg.versions }}</code></dd></template>
          </template>
          <template v-if="r.game"><dt>{{ t('detail.gameVersions') }}</dt><dd><code>{{ r.game }}</code></dd></template>
          <template v-if="r.recommend?.versions"><dt>{{ t('detail.recVersions') }}</dt><dd><code>{{ r.recommend.versions }}</code></dd></template>
          <template v-if="r.recommend?.latest?.version">
            <dt>{{ t('detail.latest') }}</dt><dd><code>{{ r.recommend.latest.version }}</code></dd>
            <template v-if="r.recommend.latest.game"><dt>{{ t('detail.latestGame') }}</dt><dd><code>{{ r.recommend.latest.game }}</code></dd></template>
            <template v-if="r.recommend.latest.targets?.length">
              <dt>{{ t('detail.latestTargets') }}</dt>
              <dd><span v-for="x in r.recommend.latest.targets" :key="x.id" class="chip">{{ nameOf(x.id) }}<code v-if="x.versions"> {{ x.versions }}</code></span></dd>
            </template>
            <template v-if="r.recommend.latest.pluginApi"><dt>{{ t('detail.pluginApi') }}</dt><dd><code>{{ r.recommend.latest.pluginApi }}</code></dd></template>
            <template v-if="releaseLink(r.recommend.latest.releasePage)">
              <dt>{{ t('detail.releasePage') }}</dt>
              <dd>
                <a :href="releaseLink(r.recommend.latest.releasePage)" target="_blank" rel="noopener noreferrer"
                   :aria-label="t('detail.openRelease', { name: r.recommend.name || r.recommend.id || r.id })">{{ releaseLink(r.recommend.latest.releasePage) }}</a>
              </dd>
            </template>
          </template>
          <template v-if="r.fixedIn?.length">
            <dt>{{ t('detail.fixedIn') }}</dt>
            <dd>
              <span v-for="x in r.fixedIn" :key="x.id" class="chip">{{ nameOf(x.id) }}<code v-if="x.versions"> {{ x.versions }}</code></span>
              <br /><small class="muted">{{ t('detail.fixedInNote') }}</small>
            </dd>
          </template>
          <template v-if="r.targets?.some((x) => x.id !== id)">
            <dt>{{ t('detail.combo') }}</dt>
            <dd>
              <span v-for="o in r.targets.filter((x) => x.id !== id)" :key="o.id" class="chip">
                <RouterLink v-if="known(o.id)" :to="{ name: 'mod', params: { id: o.id } }">{{ nameOf(o.id) }}</RouterLink>
                <template v-else>{{ o.id }}</template>
                <code v-if="o.versions"> {{ o.versions }}</code>
              </span>
            </dd>
          </template>
        </dl>
        <SourceLinks :sources="r.recommend?.sources" />
      </div>
    </section>

    <ContributeButtons />
  </article>
</template>
