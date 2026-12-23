<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { registry } from '../store'
import { classificationOf, classifiedByOf, manifestIdsOf, needsReview, recommendationsFor, sameModAs, severityRank, versionsText, workshopIdOf } from '../lib/registry'
import { label, t, tl } from '../lib/i18n'
import { modDisplayName } from '../lib/search'
import { releaseLink, sourceLinks } from '../lib/links'
import SeverityBadge from '../components/SeverityBadge.vue'
import SourceLinks from '../components/SourceLinks.vue'
import ContributeButtons from '../components/ContributeButtons.vue'

const props = defineProps<{ id: string }>()
const mod = computed(() => registry.value?.mods.find((m) => m.id === props.id))
const recs = computed(() =>
  (mod.value ? recommendationsFor(registry.value!, mod.value) : []).sort((a, b) => severityRank(a.severity) - severityRank(b.severity)),
)
const known = (id: string) => registry.value?.mods.some((m) => m.id === id)
const nameOf = (id: string) => { const m = registry.value?.mods.find((x) => x.id === id); return m ? modDisplayName(m) : id }
const sync = computed(() => mod.value?.syncPolicy)
const status = computed(() => (mod.value ? classificationOf(mod.value) : 'confirmed'))
const manifests = computed(() => (mod.value && mod.value.manifestIds !== undefined ? manifestIdsOf(mod.value) : null))
const same = computed(() => (mod.value ? sameModAs(registry.value!, mod.value) : []))
const mine = computed(() => (mod.value ? manifestIdsOf(mod.value) : []))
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
        <template v-if="manifests === null">
          <dt>{{ t('detail.id') }}</dt><dd><code>{{ mod.id }}</code></dd>
        </template>
        <template v-else>
          <dt>{{ t('detail.registryId') }}</dt><dd><code>{{ mod.id }}</code></dd>
          <dt>{{ t('detail.manifestIds') }}</dt>
          <dd>
            <span v-if="!manifests.length" class="muted">{{ t('detail.manifestUnknown') }}</span>
            <code v-for="i in manifests" :key="i" class="chip">{{ i }}</code>
            <br v-if="mod.manifestSource" /><small v-if="mod.manifestSource" class="muted">{{ t(`manifestSource.${mod.manifestSource}`) }}</small>
          </dd>
          <template v-if="manifests.length">
            <dt>{{ t('detail.manifestStatus') }}</dt>
            <dd>{{ t(`status.${mod.manifestStatus === 'confirmed' || mod.manifestStatus === 'inferred' ? mod.manifestStatus : 'unverified'}`) }}</dd>
          </template>
        </template>
        <template v-if="workshopIdOf(mod)"><dt>{{ t('detail.workshopId') }}</dt><dd><code>{{ workshopIdOf(mod) }}</code></dd></template>
        <dt>{{ t('detail.category') }}</dt><dd>{{ label('category', mod.category ?? 'unclassified') }}</dd>
        <template v-if="mod.secondaryCategories?.length">
          <dt>{{ t('detail.secondary') }}</dt>
          <dd><span v-for="c in mod.secondaryCategories" :key="c" class="chip">{{ label('category', c) }}</span></dd>
        </template>
        <dt>{{ t('detail.classification') }}</dt>
        <dd>{{ t(`status.${status}`) }}<br /><small class="muted">{{ t(`status.${status}.desc`) }}</small></dd>
        <dt>{{ t('detail.classifiedBy') }}</dt>
        <dd>{{ t(`by.${classifiedByOf(mod)}`) }}<template v-if="mod.confidence"> · {{ t(`confidence.${mod.confidence}`) }}</template></dd>
        <dt>{{ t('detail.sync') }}</dt>
        <dd v-if="status === 'confirmed'">{{ label('sync', sync) }}<br /><small class="muted">{{ t(`sync.${sync && ['shared', 'optional', 'local'].includes(sync) ? sync : 'unknown'}.desc`) }}</small></dd>
        <dd v-else>
          {{ t('sync.unconfirmed') }}<br /><small class="muted">{{ t('sync.unconfirmed.desc') }}</small>
          <template v-if="mod.suggestedSyncPolicy">
            <br /><span class="chip chip-guess">{{ t('detail.suggested') }}: {{ label('sync', mod.suggestedSyncPolicy) }}</span>
            <br /><small class="muted">{{ t('detail.suggested.desc') }}</small>
          </template>
        </dd>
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

    <section v-if="needsReview(registry!).has(mod.id)" class="card review">
      <h2>{{ t('review.chip') }}</h2>
      <p>{{ t('review.note') }}</p>
    </section>

    <section v-if="same.length" class="card">
      <h2>{{ t('detail.same') }}</h2>
      <ul class="plain">
        <li v-for="o in same" :key="o.id">
          <RouterLink :to="{ name: 'mod', params: { id: o.id } }">{{ modDisplayName(o) }}</RouterLink>
          <span class="chip">{{ t(`status.${classificationOf(o)}`) }}</span>
        </li>
      </ul>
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
          <template v-for="tg in r.targets?.filter((x) => mine.includes(x.id))" :key="tg.id">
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
          <template v-if="r.targets?.some((x) => !mine.includes(x.id))">
            <dt>{{ t('detail.combo') }}</dt>
            <dd>
              <span v-for="o in r.targets.filter((x) => !mine.includes(x.id))" :key="o.id" class="chip">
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
