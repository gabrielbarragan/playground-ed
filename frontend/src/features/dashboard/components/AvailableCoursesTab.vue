<template>
  <div class="courses-tab">
    <div v-if="loading" class="ct-state">
      <span class="spinner" /> Cargando cursos...
    </div>

    <div v-else-if="error" class="ct-state ct-error">{{ error }}</div>

    <div v-else-if="!courses.length" class="ct-state ct-empty">
      No hay cursos activos en la plataforma.
    </div>

    <div v-else class="ct-grid">
      <div
        v-for="c in courses" :key="c.id"
        class="ct-card"
        :class="{ 'ct-card--own': isOwnCourse(c) }"
      >
        <div class="ct-card-header">
          <span class="ct-card-name">{{ c.name }}</span>
          <span v-if="isOwnCourse(c)" class="ct-own-badge">Tu curso</span>
        </div>
        <span class="ct-card-code">{{ c.code }}</span>
        <p v-if="c.description" class="ct-card-desc">{{ c.description }}</p>

        <div class="ct-teachers">
          <span class="ct-teachers-label">Docente(s) a cargo</span>
          <span v-if="!c.teachers.length" class="ct-no-teacher">Sin docente asignado</span>
          <span v-else class="ct-teacher-list">
            <span v-for="t in c.teachers" :key="t.id" class="ct-teacher-chip">
              {{ t.first_name }} {{ t.last_name }}
            </span>
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/stores/useAuthStore'
import { coursesApi, type CourseWithTeachers } from '@/api/coursesApi'

const auth = useAuthStore()
const courses = ref<CourseWithTeachers[]>([])
const loading = ref(true)
const error = ref('')

function isOwnCourse(c: CourseWithTeachers): boolean {
  return c.id === auth.user?.course.id
}

onMounted(async () => {
  try {
    courses.value = await coursesApi.listAvailable()
  } catch {
    error.value = 'No se pudieron cargar los cursos.'
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.courses-tab {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.ct-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.6rem;
  color: #6c7086;
  font-size: 0.82rem;
  padding: 3rem 1rem;
}

.ct-empty, .ct-error { color: #45475a; text-align: center; }
.ct-error { color: #f38ba8; }

.ct-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1rem;
}

.ct-card {
  background: #181825;
  border: 1px solid #313244;
  border-radius: 8px;
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.ct-card--own {
  border-color: #cba6f7;
}

.ct-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.ct-card-name {
  font-size: 0.9rem;
  font-weight: 700;
  color: #cdd6f4;
}

.ct-own-badge {
  font-size: 0.65rem;
  background: #cba6f7;
  color: #11111b;
  padding: 0.1rem 0.5rem;
  border-radius: 4px;
  font-weight: 700;
  flex-shrink: 0;
}

.ct-card-code {
  font-size: 0.7rem;
  color: #6c7086;
  background: #313244;
  padding: 0.1rem 0.45rem;
  border-radius: 4px;
  align-self: flex-start;
}

.ct-card-desc {
  font-size: 0.78rem;
  color: #a6adc8;
  margin: 0;
}

.ct-teachers {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  margin-top: 0.25rem;
  padding-top: 0.6rem;
  border-top: 1px solid #313244;
}

.ct-teachers-label {
  font-size: 0.65rem;
  color: #6c7086;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  font-weight: 700;
}

.ct-no-teacher {
  font-size: 0.78rem;
  color: #45475a;
  font-style: italic;
}

.ct-teacher-list {
  display: flex;
  gap: 0.35rem;
  flex-wrap: wrap;
}

.ct-teacher-chip {
  font-size: 0.72rem;
  background: #313244;
  color: #a6adc8;
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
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
