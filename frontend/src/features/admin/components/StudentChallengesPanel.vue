<template>
  <div class="scp">
    <div v-if="loadingChallenges" class="scp-loading"><span class="spinner" /> Cargando...</div>

    <template v-else-if="challenges">
      <!-- Sub-tabs -->
      <div class="subtabs">
        <button
          class="subtab" :class="{ 'subtab--active': subTab === 'solved' }"
          @click="subTab = 'solved'"
        >
          Resueltos <span class="subtab-count">{{ challenges.solved.length }}</span>
        </button>
        <button
          class="subtab" :class="{ 'subtab--active': subTab === 'pending' }"
          @click="subTab = 'pending'"
        >
          Pendientes <span class="subtab-count">{{ challenges.pending.length }}</span>
        </button>
      </div>

      <!-- Resueltos -->
      <template v-if="subTab === 'solved'">
        <div v-if="!challenges.solved.length" class="scp-empty">No ha resuelto retos aún.</div>
        <table v-else class="ch-table">
          <thead>
            <tr>
              <th>Reto</th>
              <th>Dif.</th>
              <th>Pts ganados</th>
              <th>Bonus</th>
              <th>Intento</th>
              <th>Fecha</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in challenges.solved" :key="c.challenge_id">
              <td class="cell-title">{{ c.title }}</td>
              <td><span class="diff-chip" :class="`diff--${c.difficulty}`">{{ diffLabel(c.difficulty) }}</span></td>
              <td class="cell-pts">{{ c.points_earned }} <span class="cell-max">/ {{ c.points }}</span></td>
              <td class="cell-bonus">
                <span v-if="c.bonus_points_earned" class="bonus-tag">+{{ c.bonus_points_earned }}</span>
                <span v-else class="cell-null">—</span>
              </td>
              <td class="cell-center">#{{ c.attempt_number }}</td>
              <td class="cell-date">{{ fmtDate(c.solved_at) }}</td>
            </tr>
          </tbody>
        </table>
      </template>

      <!-- Pendientes -->
      <template v-if="subTab === 'pending'">
        <div v-if="!challenges.pending.length" class="scp-empty">Ha resuelto todos los retos del curso.</div>
        <table v-else class="ch-table">
          <thead>
            <tr>
              <th>Reto</th>
              <th>Dif.</th>
              <th>Pts disponibles</th>
              <th>Intentos fallidos</th>
              <th>Tipo</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <template v-for="c in challenges.pending" :key="c.challenge_id">
              <tr>
                <td class="cell-title">{{ c.title }}</td>
                <td><span class="diff-chip" :class="`diff--${c.difficulty}`">{{ diffLabel(c.difficulty) }}</span></td>
                <td class="cell-pts">{{ c.points }}</td>
                <td class="cell-center">
                  <span :class="c.total_attempts > 3 ? 'attempts-high' : 'attempts-normal'">
                    {{ c.total_attempts }}
                  </span>
                </td>
                <td>
                  <span
                    v-if="c.requires_review"
                    class="review-chip"
                    :class="{ 'review-chip--active': c.pending_review }"
                  >Manual</span>
                  <span v-else class="auto-chip">Auto</span>
                </td>
                <td class="cell-center">
                  <button
                    v-if="c.pending_review"
                    class="btn-review"
                    @click="startReview(c.pending_review.attempt_id)"
                  >Revisar</button>
                </td>
              </tr>

              <!-- Sección inline de revisión -->
              <tr v-if="c.pending_review && reviewingId === c.pending_review.attempt_id" class="review-row">
                <td colspan="6">
                  <div class="review-box">
                    <div class="review-meta">
                      Intento #{{ c.pending_review.attempt_number }} · {{ fmtDate(c.pending_review.submitted_at) }}
                    </div>
                    <pre class="review-code">{{ c.pending_review.code }}</pre>
                    <textarea
                      v-model="feedback"
                      class="review-feedback-input"
                      rows="2"
                      placeholder="Comentario al estudiante (opcional)"
                    />
                    <p v-if="actionError" class="review-error">{{ actionError }}</p>
                    <div class="review-actions">
                      <button class="btn-cancel-review" :disabled="!!acting" @click="cancelReview">Cancelar</button>
                      <button class="btn-reject-review" :disabled="!!acting" @click="reject(c.pending_review!.attempt_id)">
                        <span v-if="acting === 'reject'" class="mini-spinner" /> Rechazar
                      </button>
                      <button class="btn-approve-review" :disabled="!!acting" @click="approve(c.pending_review!.attempt_id)">
                        <span v-if="acting === 'approve'" class="mini-spinner" /> Aprobar
                      </button>
                    </div>
                  </div>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useStudentProfileStore } from '@/stores/useStudentProfileStore'
import { storeToRefs } from 'pinia'
import { challengesApi } from '@/api/challengesApi'

const store = useStudentProfileStore()
const { challenges, loadingChallenges } = storeToRefs(store)
const subTab = ref<'solved' | 'pending'>('solved')

const reviewingId = ref<string | null>(null)
const feedback = ref('')
const acting = ref<'approve' | 'reject' | null>(null)
const actionError = ref('')

onMounted(() => store.loadChallenges())

function diffLabel(d: string) {
  return d === 'easy' ? 'Fácil' : d === 'medium' ? 'Media' : 'Difícil'
}

function fmtDate(iso: string) {
  return new Date(iso).toLocaleDateString('es-AR', { day: '2-digit', month: 'short', year: 'numeric' })
}

function startReview(attemptId: string) {
  reviewingId.value = attemptId
  feedback.value = ''
  actionError.value = ''
}

function cancelReview() {
  reviewingId.value = null
}

function errorMessage(e: unknown): string {
  const msg = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail
  return msg ?? 'No se pudo completar la acción. Intentá de nuevo.'
}

async function approve(attemptId: string) {
  acting.value = 'approve'
  actionError.value = ''
  try {
    await challengesApi.approveSubmission(attemptId, feedback.value)
    await afterReview()
  } catch (e) {
    actionError.value = errorMessage(e)
  } finally {
    acting.value = null
  }
}

async function reject(attemptId: string) {
  acting.value = 'reject'
  actionError.value = ''
  try {
    await challengesApi.rejectSubmission(attemptId, feedback.value)
    await afterReview()
  } catch (e) {
    actionError.value = errorMessage(e)
  } finally {
    acting.value = null
  }
}

async function afterReview() {
  reviewingId.value = null
  await Promise.all([store.loadChallenges(true), store.loadSummary()])
}
</script>

<style scoped>
.scp { display: flex; flex-direction: column; gap: 1rem; }
.scp-loading { display: flex; align-items: center; gap: 0.5rem; color: #6c7086; font-size: 0.85rem; padding: 1rem; }
.scp-empty { font-size: 0.85rem; color: #6c7086; padding: 0.5rem 0; }

.subtabs { display: flex; gap: 0.25rem; border-bottom: 1px solid #313244; padding-bottom: 0.5rem; }
.subtab {
  background: none; border: none; color: #6c7086; font-size: 0.85rem;
  cursor: pointer; padding: 0.3rem 0.7rem; border-radius: 6px; display: flex; align-items: center; gap: 0.4rem;
}
.subtab:hover { color: #cdd6f4; background: #313244; }
.subtab--active { color: #cba6f7; background: rgba(203,166,247,0.1); }

.subtab-count {
  font-size: 0.72rem; background: #313244; color: #6c7086;
  padding: 0.1rem 0.4rem; border-radius: 999px;
}

.ch-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
.ch-table th {
  text-align: left; padding: 0.3rem 0.5rem;
  color: #6c7086; font-weight: 500; border-bottom: 1px solid #313244;
}
.ch-table td { padding: 0.4rem 0.5rem; border-bottom: 1px solid #1e1e2e; color: #cdd6f4; }

.cell-title { max-width: 160px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cell-pts { font-weight: 600; color: #a6e3a1; }
.cell-max { font-weight: 400; color: #6c7086; font-size: 0.75rem; }
.cell-center { text-align: center; }
.cell-date { color: #6c7086; white-space: nowrap; font-size: 0.78rem; }
.cell-bonus { color: #f9e2af; }
.cell-null { color: #45475a; }

.bonus-tag { font-size: 0.78rem; color: #f9e2af; }

.diff-chip {
  font-size: 0.72rem; font-weight: 600; padding: 0.1rem 0.4rem; border-radius: 4px;
}
.diff--easy { background: rgba(166,227,161,0.15); color: #a6e3a1; }
.diff--medium { background: rgba(249,226,175,0.15); color: #f9e2af; }
.diff--hard { background: rgba(243,139,168,0.15); color: #f38ba8; }

.attempts-high { color: #f38ba8; font-weight: 700; }
.attempts-normal { color: #cdd6f4; }

.review-chip {
  font-size: 0.72rem; padding: 0.1rem 0.4rem; border-radius: 4px;
  background: rgba(203,166,247,0.15); color: #cba6f7;
}
.review-chip--active {
  background: rgba(249,226,175,0.2); color: #f9e2af; font-weight: 700;
}
.auto-chip {
  font-size: 0.72rem; padding: 0.1rem 0.4rem; border-radius: 4px;
  background: rgba(137,180,250,0.15); color: #89b4fa;
}

.btn-review {
  background: #313244; border: none; border-radius: 6px; color: #cdd6f4;
  padding: 0.3rem 0.75rem; font-size: 0.75rem; cursor: pointer; font-family: inherit;
  white-space: nowrap;
}
.btn-review:hover { background: #45475a; }

.review-row td { padding: 0; border-bottom: 1px solid #1e1e2e; }

.review-box {
  display: flex; flex-direction: column; gap: 0.6rem;
  padding: 0.85rem 1rem; background: #11111b; border-radius: 8px; margin: 0.4rem 0;
}

.review-meta { font-size: 0.72rem; color: #6c7086; }

.review-code {
  margin: 0; padding: 0.75rem; background: #181825; border-radius: 6px;
  font-family: 'JetBrains Mono', monospace; font-size: 0.78rem; color: #cdd6f4;
  white-space: pre-wrap; word-break: break-all; max-height: 240px; overflow-y: auto;
}

.review-feedback-input {
  background: #181825; border: 1px solid #313244; border-radius: 6px;
  color: #cdd6f4; padding: 0.5rem 0.75rem; font-family: inherit; font-size: 0.82rem;
  resize: vertical; outline: none; width: 100%; box-sizing: border-box;
}
.review-feedback-input:focus { border-color: #cba6f7; }

.review-error { color: #f38ba8; font-size: 0.78rem; margin: 0; }

.review-actions { display: flex; gap: 0.5rem; justify-content: flex-end; align-items: center; }

.btn-cancel-review {
  background: transparent; border: 1px solid #313244; border-radius: 6px;
  color: #6c7086; padding: 0.4rem 0.9rem; font-size: 0.82rem; cursor: pointer; font-family: inherit;
}
.btn-reject-review {
  background: #3a1e1e; border: 1px solid #f38ba840; border-radius: 6px;
  color: #f38ba8; padding: 0.4rem 1rem; font-size: 0.82rem; cursor: pointer;
  font-family: inherit; display: flex; align-items: center; gap: 0.4rem;
}
.btn-reject-review:hover:not(:disabled) { background: #4a2020; }
.btn-reject-review:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-approve-review {
  background: #1e3a1e; border: 1px solid #a6e3a140; border-radius: 6px;
  color: #a6e3a1; padding: 0.4rem 1rem; font-size: 0.82rem; cursor: pointer;
  font-family: inherit; display: flex; align-items: center; gap: 0.4rem;
}
.btn-approve-review:hover:not(:disabled) { background: #254a25; }
.btn-approve-review:disabled { opacity: 0.5; cursor: not-allowed; }

.mini-spinner {
  display: inline-block; width: 11px; height: 11px;
  border: 2px solid #45475a; border-top-color: currentColor;
  border-radius: 50%; animation: spin 0.7s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
</style>
