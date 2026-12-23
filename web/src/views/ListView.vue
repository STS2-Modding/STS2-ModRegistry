<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { registry } from '../store'
import { emptyFilters, filterMods, modDisplayName, sortMods, type SortKey } from '../lib/search'
import { classificationOf, classifiedByOf, latestOf, needsReview, recommendationsFor, versionsText, worstSeverity } from '../lib/registry'
import type { Mod } from '../lib/types'
import { label, t } from '../lib/i18n'
import SeverityBadge from '../components/SeverityBadge.vue'
import ContributeButtons from '../components/ContributeButtons.vue'

const f = reactive(emptyFilters())
const sort = ref<SortKey>('name')
const mods = computed(() => registry.value?.mods ?? [])
const recs = computed(() => registry.value?.recommendations ?? [])
const categories = computed(() => [...new Set(mods.value.map((m) => m.category ?? 'unclassified'))].sort())
const rows = computed(() => sortMods(filterMods(mods.value, recs.value, f), recs.value, sort.value))
const reset = () => Object.assign(f, emptyFilters())
const sevOf = (m: Mod) => worstSeverity(recommendationsFor(registry.value!, m))
// A thousand rows at once make the page slow to draw, so the list is shown in steps.
const STEP = 100
const limit = ref(STEP)
watch([f, sort], () => { limit.value = STEP })
const visible = computed(() => rows.value.slice(0, limit.value))
</script>

<template>
  <section>
    <div class="toolbar card">
      <label class="field grow">
        <span>{{ t('list.search') }}</span>
        <input type="search" v-model="f.query" :placeholder="t('list.search')" />
      </label>
      <label class="field">
        <span>{{ t('list.category') }}</span>
        <select v-model="f.category">
          <option value="">{{ t('list.all') }}</option>
          <option v-for="c in categories" :key="c" :value="c">{{ label('category', c) }}</option>
        </select>
      </label>
      <label class="field">
        <span>{{ t('list.compat') }}</span>
        <select v-model="f.compat">
          <option value="">{{ t('list.all') }}</option>
          <option value="any">{{ t('compat.any') }}</option>
          <option value="critical">{{ t('compat.critical') }}</option>
        </select>
      </label>
      <label class="field">
        <span>{{ t('list.source') }}</span>
        <select v-model="f.source">
          <option value="">{{ t('list.all') }}</option>
          <option value="steam">{{ t('source.steam') }}</option>
          <option value="nexus">{{ t('source.nexus') }}</option>
          <option value="github">{{ t('source.github') }}</option>
        </select>
      </label>
      <label class="field">
        <span>{{ t('list.status') }}</span>
        <select v-model="f.status">
          <option value="">{{ t('list.all') }}</option>
          <option value="confirmed">{{ t('status.confirmed') }}</option>
          <option value="inferred">{{ t('status.inferred') }}</option>
          <option value="unverified">{{ t('status.unverified') }}</option>
        </select>
      </label>
      <label class="field">
        <span>{{ t('list.sort') }}</span>
        <select v-model="sort">
          <option value="name">{{ t('sort.name') }}</option>
          <option value="category">{{ t('sort.category') }}</option>
          <option value="severity">{{ t('sort.severity') }}</option>
        </select>
      </label>
    </div>

    <p class="count" role="status">{{ t('list.count', { shown: rows.length, total: mods.length }) }}</p>

    <div v-if="rows.length === 0" class="card empty">
      <p>{{ t('list.empty') }}</p>
      <button type="button" @click="reset">{{ t('list.reset') }}</button>
    </div>
    <ul v-else class="plain mod-list">
      <li v-for="m in visible" :key="m.id" class="card mod-row">
        <div class="mod-main">
          <RouterLink class="mod-name" :to="{ name: 'mod', params: { id: m.id } }">{{ modDisplayName(m) }}</RouterLink>
          <code class="mod-id">{{ m.id }}</code>
        </div>
        <div class="chips">
          <span class="chip">{{ label('category', m.category ?? 'unclassified') }}</span>
          <span v-if="classificationOf(m) === 'confirmed'" class="chip">{{ label('sync', m.syncPolicy) }}</span>
          <span v-else class="chip chip-guess">{{ t(`status.${classificationOf(m)}`) }}<template v-if="classifiedByOf(m) === 'ai'"> · {{ t('by.ai.short') }}</template></span>
          <span v-if="needsReview(registry!).has(m.id)" class="chip chip-review">{{ t('review.chip') }}</span>
          <span v-if="versionsText(m.versions)" class="chip">{{ t('list.versions') }}: {{ versionsText(m.versions) }}</span>
          <template v-if="sevOf(m)">
            <SeverityBadge :severity="sevOf(m)" />
            <span class="chip">{{ t('list.hasRec') }}</span>
            <span v-for="l in latestOf(registry!, m)" :key="l.id" class="chip">{{ t('list.latest', l) }}</span>
          </template>
        </div>
      </li>
    </ul>
    <p v-if="rows.length > visible.length" class="more">
      <button type="button" @click="limit += STEP">{{ t('list.more', { count: Math.min(STEP, rows.length - visible.length) }) }}</button>
    </p>

    <ContributeButtons class="bottom-cta" />
  </section>
</template>
