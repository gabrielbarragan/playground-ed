<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-box">
      <h2 class="modal-title">Agregar reto existente</h2>

      <input
        v-model="search"
        class="modal-search"
        placeholder="Filtrar por título..."
        autofocus
      />

      <p v-if="error" class="modal-error">{{ error }}</p>

      <div v-if="loading" class="modal-loading">Cargando retos...</div>
      <div v-else class="challenge-list">
        <div v-for="c in filtered" :key="c.id" class="challenge-row">
          <div class="challenge-info">
            <span class="challenge-title">{{ c.title }}</span>
            <span class="challenge-diff" :class="`challenge-diff--${c.difficulty}`">{{ diffLabel(c.difficulty) }}</span>
            <span class="challenge-pts">{{ c.points }}p</span>
          </div>
          <button class="btn-add-row" :disabled="addingId === c.id" @click="handleAdd(c.id)">
            <span v-if="addingId === c.id" class="spinner spinner--sm" />
            Agregar
          </button>
        </div>
        <p v-if="!filtered.length" class="modal-empty">
          {{ challenges.length ? 'Ningún reto coincide con el filtro.' : 'No hay retos disponibles para agregar.' }}
        </p>
      </div>

      <div class="modal-actions">
        <button class="btn-cancel" @click="$emit('close')">Cerrar</button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { adminApi, type AvailableChallenge, type CourseDetail } from '@/api/adminApi'

const props = defineProps<{ courseId: string }>()
const emit = defineEmits<{ close: []; added: [detail: CourseDetail] }>()

const challenges = ref<AvailableChallenge[]>([])
const loading = ref(true)
const error = ref('')
const search = ref('')
const addingId = ref<string | null>(null)

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  if (!q) return challenges.value
  return challenges.value.filter(c => c.title.toLowerCase().includes(q))
})

function diffLabel(d: string): string {
  return d === 'easy' ? 'Fácil' : d === 'medium' ? 'Media' : 'Difícil'
}

async function handleAdd(challengeId: string) {
  addingId.value = challengeId
  error.value = ''
  try {
    const updated = await adminApi.addChallengeToCourse(props.courseId, challengeId)
    challenges.value = challenges.value.filter(c => c.id !== challengeId)
    emit('added', updated)
  } catch (e: any) {
    error.value = e?.response?.data?.detail ?? 'Error al agregar el reto'
  } finally {
    addingId.value = null
  }
}

onMounted(async () => {
  try {
    const res = await adminApi.listAvailableChallenges(props.courseId)
    challenges.value = res.challenges
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: #00000080;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-box {
  background: #181825;
  border: 1px solid #313244;
  border-radius: 12px;
  padding: 1.5rem;
  min-width: 380px;
  max-width: 480px;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.modal-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: #cba6f7;
  margin: 0;
}

.modal-search {
  background: #11111b;
  border: 1px solid #313244;
  border-radius: 6px;
  color: #cdd6f4;
  padding: 0.45rem 0.7rem;
  font-family: inherit;
  font-size: 0.82rem;
}
.modal-search:focus { outline: none; border-color: #cba6f7; }

.modal-loading {
  color: #a6adc8;
  font-size: 0.85rem;
  text-align: center;
  padding: 1rem 0;
}

.challenge-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  overflow-y: auto;
  max-height: 50vh;
}

.challenge-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.5rem 0.75rem;
  background: #1e1e2e;
  border: 1px solid #313244;
  border-radius: 8px;
}

.challenge-info {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-width: 0;
}

.challenge-title {
  font-size: 0.82rem;
  color: #cdd6f4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.challenge-diff {
  font-size: 0.65rem;
  padding: 0.08rem 0.4rem;
  border-radius: 4px;
  font-weight: 700;
  flex-shrink: 0;
}
.challenge-diff--easy   { background: #a6e3a125; color: #a6e3a1; }
.challenge-diff--medium { background: #fab38725; color: #fab387; }
.challenge-diff--hard   { background: #f38ba825; color: #f38ba8; }

.challenge-pts {
  font-size: 0.7rem;
  color: #6c7086;
  flex-shrink: 0;
}

.btn-add-row {
  background: #cba6f7;
  color: #11111b;
  border: none;
  border-radius: 6px;
  padding: 0.3rem 0.7rem;
  font-family: inherit;
  font-size: 0.72rem;
  font-weight: 700;
  cursor: pointer;
  transition: opacity 0.15s;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 0.35rem;
}
.btn-add-row:hover:not(:disabled) { opacity: 0.85; }
.btn-add-row:disabled { opacity: 0.6; cursor: not-allowed; }

.modal-empty {
  color: #6c7086;
  font-size: 0.85rem;
  text-align: center;
  padding: 1rem 0;
}

.modal-error {
  color: #f38ba8;
  font-size: 0.82rem;
  margin: 0;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
}

.btn-cancel {
  padding: 0.4rem 0.9rem;
  background: #313244;
  border: none;
  border-radius: 6px;
  color: #cdd6f4;
  font-family: inherit;
  font-size: 0.82rem;
  cursor: pointer;
}
.btn-cancel:hover { background: #45475a; }

.spinner--sm {
  width: 11px;
  height: 11px;
  border: 2px solid #11111b40;
  border-top-color: #11111b;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

@keyframes spin { to { transform: rotate(360deg); } }
</style>
