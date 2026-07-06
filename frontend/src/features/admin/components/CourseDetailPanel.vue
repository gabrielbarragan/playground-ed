<template>
  <div class="cdp">
    <button class="cdp-back" @click="$emit('back')">← Volver a Cursos</button>

    <div v-if="loading" class="cdp-state">
      <span class="spinner" /> Cargando curso...
    </div>

    <div v-else-if="error" class="cdp-state cdp-error">{{ error }}</div>

    <template v-else-if="detail">
      <div class="cdp-title-row">
        <h2 class="cdp-course-name">{{ detail.course.name }}</h2>
        <span class="cdp-course-code">{{ detail.course.code }}</span>
        <span class="cdp-status" :class="detail.course.is_active ? 'cdp-status--active' : 'cdp-status--inactive'">
          {{ detail.course.is_active ? 'Activo' : 'Inactivo' }}
        </span>
      </div>
      <p v-if="detail.course.description" class="cdp-desc">{{ detail.course.description }}</p>

      <div class="cdp-stats">
        <div class="cdp-stat-card">
          <span class="cdp-stat-val">{{ detail.total_students }}</span>
          <span class="cdp-stat-lbl">Estudiantes</span>
        </div>
        <div class="cdp-stat-card">
          <span class="cdp-stat-val">{{ detail.challenges.length }}</span>
          <span class="cdp-stat-lbl">Retos</span>
        </div>
        <div class="cdp-stat-card">
          <span class="cdp-stat-val">{{ detail.quizzes.length }}</span>
          <span class="cdp-stat-lbl">Evaluaciones</span>
        </div>
      </div>

      <!-- Retos -->
      <div class="cdp-section">
        <div class="cdp-section-header">
          <h3 class="cdp-section-title">Retos</h3>
          <button class="cdp-btn-add" @click="showAddModal = true">+ Agregar reto existente</button>
        </div>

        <div v-if="!detail.challenges.length" class="cdp-empty">
          Este curso no tiene retos asignados todavía.
        </div>

        <table v-else class="cdp-table">
          <thead>
            <tr>
              <th>Título</th>
              <th>Dificultad</th>
              <th>Puntos</th>
              <th>Aprobados</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in detail.challenges" :key="c.id">
              <td>{{ c.title }}</td>
              <td><span class="cdp-diff" :class="`cdp-diff--${c.difficulty}`">{{ diffLabel(c.difficulty) }}</span></td>
              <td>{{ c.points }}</td>
              <td>
                <span v-if="detail.total_students === 0" class="cdp-ratio-empty">0 estudiantes matriculados en el curso</span>
                <span v-else>{{ c.passed_count }}/{{ detail.total_students }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Evaluaciones -->
      <div class="cdp-section">
        <h3 class="cdp-section-title">Evaluaciones</h3>

        <div v-if="!detail.quizzes.length" class="cdp-empty">
          Este curso no tiene evaluaciones asignadas todavía.
        </div>

        <table v-else class="cdp-table">
          <thead>
            <tr>
              <th>Título</th>
              <th>Puntaje mínimo</th>
              <th>Respondieron</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="q in detail.quizzes" :key="q.id">
              <td>{{ q.title }}</td>
              <td>{{ q.passing_score }}</td>
              <td>
                <span v-if="detail.total_students === 0" class="cdp-ratio-empty">0 estudiantes matriculados en el curso</span>
                <span v-else>{{ q.attempts_count }}/{{ detail.total_students }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <AddChallengeToCourseModal
      v-if="showAddModal && detail"
      :course-id="courseId"
      @close="showAddModal = false"
      @added="handleAdded"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { adminApi, type CourseDetail } from '@/api/adminApi'
import AddChallengeToCourseModal from './AddChallengeToCourseModal.vue'

const props = defineProps<{ courseId: string }>()
defineEmits<{ back: [] }>()

const detail = ref<CourseDetail | null>(null)
const loading = ref(true)
const error = ref('')
const showAddModal = ref(false)

async function load() {
  loading.value = true
  error.value = ''
  try {
    detail.value = await adminApi.getCourseDetail(props.courseId)
  } catch {
    error.value = 'No se pudo cargar el detalle del curso.'
  } finally {
    loading.value = false
  }
}

function handleAdded(updated: CourseDetail) {
  detail.value = updated
  showAddModal.value = false
}

function diffLabel(d: string): string {
  return d === 'easy' ? 'Fácil' : d === 'medium' ? 'Media' : 'Difícil'
}

watch(() => props.courseId, load, { immediate: true })
</script>

<style scoped>
.cdp {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.cdp-back {
  align-self: flex-start;
  background: transparent;
  border: none;
  color: #6c7086;
  font-family: inherit;
  font-size: 0.82rem;
  cursor: pointer;
  padding: 0;
  transition: color 0.15s;
}
.cdp-back:hover { color: #cba6f7; }

.cdp-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.6rem;
  color: #6c7086;
  font-size: 0.85rem;
  padding: 3rem 1rem;
}

.cdp-error { color: #f38ba8; }

.cdp-title-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
}

.cdp-course-name {
  font-size: 1.1rem;
  font-weight: 700;
  color: #cdd6f4;
  margin: 0;
}

.cdp-course-code {
  font-size: 0.75rem;
  background: #313244;
  color: #a6adc8;
  padding: 0.15rem 0.55rem;
  border-radius: 4px;
}

.cdp-status {
  font-size: 0.72rem;
  padding: 0.15rem 0.55rem;
  border-radius: 4px;
  font-weight: 700;
}
.cdp-status--active { background: #a6e3a125; color: #a6e3a1; }
.cdp-status--inactive { background: #f38ba825; color: #f38ba8; }

.cdp-desc {
  color: #a6adc8;
  font-size: 0.85rem;
  margin: -0.5rem 0 0;
}

.cdp-stats {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
}

.cdp-stat-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.2rem;
  background: #181825;
  border: 1px solid #313244;
  border-radius: 8px;
  padding: 0.85rem 1.5rem;
  min-width: 110px;
}

.cdp-stat-val {
  font-size: 1.4rem;
  font-weight: 700;
  color: #cba6f7;
}

.cdp-stat-lbl {
  font-size: 0.72rem;
  color: #6c7086;
}

.cdp-section {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.cdp-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.cdp-section-title {
  font-size: 0.9rem;
  font-weight: 700;
  color: #cdd6f4;
  margin: 0;
}

.cdp-btn-add {
  background: #cba6f7;
  color: #11111b;
  border: none;
  border-radius: 6px;
  padding: 0.35rem 0.8rem;
  font-family: inherit;
  font-size: 0.75rem;
  font-weight: 700;
  cursor: pointer;
  transition: opacity 0.15s;
}
.cdp-btn-add:hover { opacity: 0.85; }

.cdp-empty {
  color: #45475a;
  font-size: 0.82rem;
  padding: 1rem;
  text-align: center;
  background: #181825;
  border: 1px solid #313244;
  border-radius: 8px;
}

.cdp-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.82rem;
}

.cdp-table th {
  text-align: left;
  color: #6c7086;
  font-weight: 600;
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding: 0.5rem 0.75rem;
  border-bottom: 1px solid #313244;
}

.cdp-table td {
  padding: 0.55rem 0.75rem;
  color: #cdd6f4;
  border-bottom: 1px solid #1e1e2e;
}

.cdp-diff {
  font-size: 0.68rem;
  padding: 0.1rem 0.45rem;
  border-radius: 4px;
  font-weight: 700;
}
.cdp-diff--easy   { background: #a6e3a125; color: #a6e3a1; }
.cdp-diff--medium { background: #fab38725; color: #fab387; }
.cdp-diff--hard   { background: #f38ba825; color: #f38ba8; }

.cdp-ratio-empty {
  color: #45475a;
  font-size: 0.75rem;
  font-style: italic;
}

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
