<template>
  <div class="snippets-tab">
    <div v-if="store.snippets.length" class="st-toolbar">
      <input v-model="search" class="st-input" placeholder="Buscar por título o tag..." />
      <select v-model="sortBy" class="st-select">
        <option value="created_desc">Más reciente</option>
        <option value="updated_desc">Última edición</option>
        <option value="title_asc">Título A-Z</option>
      </select>
    </div>

    <div v-if="languageOptions.length > 1" class="st-chips">
      <button
        v-for="lang in languageOptions" :key="lang"
        class="st-chip" :class="{ 'st-chip--active': filterLanguage === lang }"
        @click="filterLanguage = filterLanguage === lang ? '' : lang"
      >{{ lang }}</button>
    </div>

    <div v-if="store.loading" class="st-state">
      <span class="spinner" /> Cargando...
    </div>

    <div v-else-if="!store.snippets.length" class="st-state st-empty">
      No tenés snippets guardados. Guardalos desde el Playground con el botón <strong>Guardar</strong>.
    </div>

    <div v-else-if="!filtered.length" class="st-state st-empty">
      No hay snippets que coincidan con la búsqueda o el filtro.
    </div>

    <div v-else class="st-grid">
      <div v-for="s in filtered" :key="s.id" class="st-card">
        <div class="st-card-header">
          <span class="st-card-title">{{ s.title }}</span>
          <span class="st-card-lang">{{ s.language }}</span>
        </div>
        <div class="st-card-meta">
          <span v-if="s.tags.length" class="st-tags">
            <span v-for="tag in s.tags" :key="tag" class="tag">{{ tag }}</span>
          </span>
          <span class="st-card-date">Editado {{ formatDate(s.updated_at) }}</span>
        </div>
        <pre class="st-code">{{ expandedId === s.id ? s.code : preview(s.code) }}</pre>
        <div class="st-card-actions">
          <button class="st-btn-link" @click="toggleExpand(s.id)">
            {{ expandedId === s.id ? 'Ver menos' : 'Ver código completo' }}
          </button>
          <button class="st-btn-open" @click="openInPlayground(s)">Abrir en Playground</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useSnippetsStore } from '@/stores/useSnippetsStore'
import { usePlaygroundStore } from '@/stores/usePlaygroundStore'
import type { Snippet } from '@/types/snippets'

const store = useSnippetsStore()
const playground = usePlaygroundStore()
const router = useRouter()

const search = ref('')
const sortBy = ref<'created_desc' | 'updated_desc' | 'title_asc'>('created_desc')
const filterLanguage = ref('')
const expandedId = ref<string | null>(null)

const languageOptions = computed(() => {
  return [...new Set(store.snippets.map(s => s.language))].sort()
})

const filtered = computed(() => {
  let list = store.snippets

  if (filterLanguage.value) {
    list = list.filter(s => s.language === filterLanguage.value)
  }

  const q = search.value.trim().toLowerCase()
  if (q) {
    list = list.filter(s =>
      s.title.toLowerCase().includes(q) || s.tags.some(t => t.toLowerCase().includes(q)),
    )
  }

  const sorted = [...list]
  if (sortBy.value === 'created_desc') sorted.sort((a, b) => b.created_at.localeCompare(a.created_at))
  else if (sortBy.value === 'updated_desc') sorted.sort((a, b) => b.updated_at.localeCompare(a.updated_at))
  else sorted.sort((a, b) => a.title.localeCompare(b.title))
  return sorted
})

function preview(code: string): string {
  return code.split('\n').slice(0, 3).join('\n')
}

function toggleExpand(id: string) {
  expandedId.value = expandedId.value === id ? null : id
}

function openInPlayground(s: Snippet) {
  const code = store.load(s)
  playground.code = code
  router.push({ name: 'playground' })
}

function formatDate(iso: string): string {
  const d = new Date(iso)
  return d.toLocaleDateString('es-AR', { day: '2-digit', month: 'short', year: 'numeric' })
}

onMounted(() => {
  if (!store.snippets.length) store.fetch()
})
</script>

<style scoped>
.snippets-tab {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.st-toolbar {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
}

.st-input {
  flex: 1;
  min-width: 200px;
  background: #181825;
  border: 1px solid #313244;
  border-radius: 6px;
  color: #cdd6f4;
  padding: 0.45rem 0.7rem;
  font-family: inherit;
  font-size: 0.82rem;
}

.st-input:focus { outline: none; border-color: #cba6f7; }

.st-select {
  background: #181825;
  border: 1px solid #313244;
  border-radius: 6px;
  color: #cdd6f4;
  padding: 0.45rem 0.6rem;
  font-family: inherit;
  font-size: 0.8rem;
  cursor: pointer;
}

.st-chips {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.st-chip {
  background: #181825;
  border: 1px solid #313244;
  border-radius: 20px;
  color: #6c7086;
  padding: 0.25rem 0.75rem;
  font-family: inherit;
  font-size: 0.72rem;
  cursor: pointer;
  transition: color 0.15s, border-color 0.15s;
}

.st-chip:hover { color: #a6adc8; }
.st-chip--active { color: #cba6f7; border-color: #cba6f7; }

.st-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.6rem;
  color: #6c7086;
  font-size: 0.82rem;
  padding: 3rem 1rem;
}

.st-empty { color: #45475a; text-align: center; }
.st-empty strong { color: #6c7086; }

.st-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 1rem;
}

.st-card {
  background: #181825;
  border: 1px solid #313244;
  border-radius: 8px;
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.st-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.st-card-title {
  font-size: 0.85rem;
  font-weight: 700;
  color: #cdd6f4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.st-card-lang {
  font-size: 0.65rem;
  background: #313244;
  color: #a6adc8;
  padding: 0.1rem 0.45rem;
  border-radius: 4px;
  flex-shrink: 0;
}

.st-card-meta {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.st-tags {
  display: flex;
  gap: 0.3rem;
  flex-wrap: wrap;
}

.tag {
  font-size: 0.65rem;
  background: #313244;
  color: #a6adc8;
  padding: 0.08rem 0.4rem;
  border-radius: 4px;
}

.st-card-date {
  font-size: 0.68rem;
  color: #45475a;
  margin-left: auto;
  white-space: nowrap;
}

.st-code {
  background: #11111b;
  border: 1px solid #313244;
  border-radius: 6px;
  padding: 0.6rem 0.75rem;
  font-size: 0.75rem;
  color: #a6adc8;
  overflow-x: auto;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 320px;
  overflow-y: auto;
  margin: 0;
}

.st-card-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.st-btn-link {
  background: transparent;
  border: none;
  color: #6c7086;
  font-size: 0.72rem;
  cursor: pointer;
  padding: 0;
  transition: color 0.15s;
}

.st-btn-link:hover { color: #a6adc8; }

.st-btn-open {
  background: #cba6f7;
  color: #11111b;
  border: none;
  border-radius: 6px;
  padding: 0.4rem 0.8rem;
  font-family: inherit;
  font-size: 0.72rem;
  font-weight: 700;
  cursor: pointer;
  transition: opacity 0.15s;
}

.st-btn-open:hover { opacity: 0.85; }

.spinner {
  width: 16px;
  height: 16px;
  border: 2px solid #313244;
  border-top-color: #cba6f7;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

@keyframes spin { to { transform: rotate(360deg); } }
</style>
