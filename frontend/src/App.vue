<script setup lang="ts">
import { ref } from 'vue'
import { Compass, Globe, ArrowRight, Sparkles, Gauge, Smartphone, LoaderCircle, FileDown, ScanLine } from '@lucide/vue'
import { sites, request, type Audit, type Report } from './api'

function hostname(value: string) { return new URL(value).hostname }
const url = ref('')
const audit = ref<Audit>()
const report = ref<Report>()
const busy = ref('')
const error = ref('')
const categories = [
  ['performance', 'Performance'], ['accessibility', 'Barrierefreiheit'],
  ['best-practices', 'Best Practices'], ['seo', 'SEO']
]
const metrics = [
  ['first_contentful_paint', 'First Contentful Paint'],
  ['largest_contentful_paint', 'Largest Contentful Paint'],
  ['total_blocking_time', 'Total Blocking Time'],
  ['cumulative_layout_shift', 'Cumulative Layout Shift']
]
const priority = { high: 'Hoch', medium: 'Mittel', low: 'Niedrig' }
function reset() {
  audit.value = undefined
  report.value = undefined
  error.value = ''
}
function score(key: string) {
  return audit.value?.pagespeed.scores?.[key]
}
function ring(value?: number) {
  const color = value === undefined ? '#9396a6' : value >= 90 ? '#087e60' : value >= 50 ? '#ae600a' : '#c3384c'
  return { color, background: 'conic-gradient(' + color + ' ' + (value ?? 0) + '%, #e9ebf2 0)' }
}
async function run(route: 'analyze' | 'report') {
  if (busy.value) return
  if (route === 'analyze') reset()
  error.value = ''
  busy.value = route
  try {
    if (route === 'analyze') audit.value = await request<Audit>(route, url.value)
    else report.value = await request<Report>(route, url.value)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Anfrage fehlgeschlagen'
  } finally {
    busy.value = ''
  }
}
function printReport() {
  window.print()
}
</script>

<template>
  <header>
    <div class="wrap flex items-center justify-between">
      <div class="flex items-center gap-2 text-xl font-bold tracking-tight">
        <Compass class="logo" :size="36"/> SitePilot <span class="tag">AI</span>
      </div>
      <button v-if="audit" class="secondary" @click="printReport"><FileDown :size="16"/> Drucken / PDF</button>
      <span v-else class="flex items-center gap-2 text-sm"><Smartphone :size="16"/> Mobile Analyse</span>
    </div>
  </header>
  <main class="wrap">
    <div class="eyebrow">Website Audit</div>
    <h1>{{ audit ? hostname(audit.url) : 'Wie gut ist deine Website?' }}</h1>
    <form class="flex flex-col gap-3 sm:flex-row" @submit.prevent="run('analyze')">
    <div
      v-if="!audit"
      class="flex flex-wrap items-center gap-2 mt-4"
    >
    <span class="text-sm text-slate-500">Beispiele</span>

      <button
        v-for="site in sites"
        :key="site"
        type="button"
        class="secondary"
        :disabled="!!busy"
        @click="url = site; reset()"
      >
        {{ hostname(site) }}
      </button>
    </div>
      <label class="flex items-center gap-3 grow min-w-0">
        <Globe :size="20"/>
        <input
          v-model="url"
          type="text"
          inputmode="url"
          placeholder="www.bestcommunication.at"
          aria-label="Website URL"
          class="w-full min-w-0 outline-none text-slate-800"
          :disabled="!!busy"
          required
          @input="reset"
        />
      </label>
      <button :disabled="!!busy">
        {{ audit ? 'Erneut analysieren' : 'Analyse starten' }} <ArrowRight :size="17"/>
      </button>
    </form>
    <p v-if="busy" role="status" class="flex gap-2 items-center my-5">
      <LoaderCircle class="animate-spin" :size="18"/>
      {{ busy === 'report' ? 'Gemini erstellt den Bericht …' : 'Website und mobile Ladezeiten werden geprüft …' }}
    </p>
    <p v-if="error" role="alert" class="notice">{{ error }}</p>
    <section v-if="!audit && !busy" class="intro">
      <ScanLine :size="48" color="#5c4cce"/>
      <h2>Analysiere eine öffentliche Website</h2>
      <p>Gib eine Website ein und erhalte eine technische Analyse mit KI gestützten Verbesserungsvorschlägen.</p>
    </section>
    <template v-if="audit">
      <div class="flex justify-between items-center mt-8 mb-4">
        <h2 class="flex items-center gap-2"><Gauge :size="21"/> Lighthouse</h2>
        <span class="text-sm">Mobil · 0 bis 100</span>
      </div>
      <p v-if="audit.pagespeed.error" class="notice">{{ audit.pagespeed.error }}</p>
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <section v-for="[key, label] in categories" :key="key" class="score">
          <div class="ring" :style="ring(score(key))"><strong>{{ score(key) ?? '–' }}</strong></div>
          {{ label }}
        </section>
      </div>
      <div class="grid md:grid-cols-2 gap-4 my-4">
        <section>
          <h2>Ladezeiten und Stabilität</h2>
          <div v-for="[key, label] in metrics" :key="key" class="row">
            {{ label }} <b>{{ audit.pagespeed.metrics?.[key] ?? '–' }}</b>
          </div>
        </section>
        <section>
          <h2>Seitenstruktur</h2>
          <div class="row">Seitentitel <b>{{ audit.data.title || 'Fehlt' }}</b></div>
          <div class="row">Meta Description <b>{{ audit.data.meta_description ? 'Vorhanden' : 'Fehlt' }}</b></div>
          <div class="row">H1 Überschriften <b>{{ audit.data.h1_count }}</b></div>
          <div class="row">Bilder ohne Alt Attribut <b>{{ audit.data.images_without_alt }} von {{ audit.data.image_count }}</b></div>
        </section>
      </div>
      <section class="ai">
        <h2 class="flex gap-2 items-center"><Sparkles :size="20"/> Empfehlungen von Gemini</h2>
        <template v-if="report">
          <p class="my-3">{{ report.summary }}</p>
          <p v-for="s in report.strengths" :key="s" class="text-emerald-800">✓ {{ s }}</p>
          <article v-for="(r,i) in report.recommendations" :key="i">
            <span class="tag" :class="r.priority">{{ priority[r.priority] }}</span> {{ r.category }}
            <h3>{{ r.problem }}</h3>
            <p>{{ r.impact }}</p>
            <p class="mt-2"><b>Maßnahme</b> {{ r.solution }}</p>
          </article>
        </template>
        <div v-else class="flex flex-wrap justify-between items-center gap-3 mt-2">
          <p>Der Agent prüft die Seite erneut. Messwerte können abweichen.</p>
          <button :disabled="!!busy" @click="run('report')">Bericht erstellen</button>
        </div>
      </section>
      <section class="mt-4">
        <h2>Befunde der HTML Prüfung ({{ audit.issues.length }})</h2>
        <p v-if="!audit.issues.length" class="mt-2">Die geprüften Regeln haben keine Probleme gemeldet.</p>
        <div v-for="(issue,i) in audit.issues" :key="i" class="row">
          <span>{{ issue.category }} · {{ issue.message }}</span>
          <span class="tag" :class="issue.severity">{{ priority[issue.severity] }}</span>
        </div>
        <h3>Defekte interne Links ({{ audit.broken_links.length }})</h3>
        <p class="text-sm">Stichprobe von bis zu zehn Links. Gezählt werden nur HTTP 404 und 410.</p>
        <div v-for="link in audit.broken_links" :key="link.url" class="row">
          <span>{{ link.url }}</span> <b>{{ link.status }}</b>
        </div>
      </section>
    </template>
  </main>
</template>
