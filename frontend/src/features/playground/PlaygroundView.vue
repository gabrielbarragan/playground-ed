<template>
  <div
    class="playground-layout"
    :class="{ 'is-dragging': isDragging }"
    @keydown.ctrl.enter.prevent="handleRun"
    @keydown.meta.enter.prevent="handleRun"
  >
    <!-- Header -->
    <header class="playground-header">
      <div class="header-left">
        <svg class="logo-icon" width="20" height="20" viewBox="0 0 24 24" fill="none">
          <path
            d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 14H9V8h2v8zm4 0h-2V8h2v8z"
            fill="#cba6f7"
          />
        </svg>
        <span class="header-title">FANAMA Python Playground</span>
        <span v-if="store.serverVersion" class="header-version">{{ store.serverVersion }}</span>
      </div>

      <div class="header-right">
        <span class="shortcut-hint">
          <kbd>Ctrl</kbd><span>+</span><kbd>Enter</kbd> para ejecutar
        </span>
        <div class="health-dot-wrapper">
          <span class="health-dot" :class="store.serverHealth ? 'dot--ok' : 'dot--down'" />
          <span class="health-label" :class="store.serverHealth ? 'label--ok' : 'label--down'">
            {{ store.serverHealth ? 'Servidor OK' : 'Desconectado' }}
          </span>
        </div>
        <div v-if="auth.user" class="user-menu">
          <div class="badge-wrapper" ref="badgeWrapperRef">
            <button class="badge-btn" @click="showBadgePicker = !showBadgePicker" title="Elegir insignia">
              {{ selectedBadge }}
            </button>
            <div v-if="showBadgePicker" class="badge-picker">
              <button
                v-for="badge in BADGES"
                :key="badge.emoji"
                class="badge-option"
                :class="{ 'badge-option--active': badge.emoji === selectedBadge }"
                :title="badge.label"
                @click="selectBadge(badge.emoji)"
              >{{ badge.emoji }}</button>
            </div>
          </div>
          <RouterLink to="/dashboard" class="user-name-link">{{ auth.user.first_name }} {{ auth.user.last_name }}</RouterLink>
          <RouterLink to="/dashboard" class="btn-header-link" data-tour="link-dashboard">Dashboard</RouterLink>
          <RouterLink v-if="auth.isAdmin" to="/admin" class="btn-header-link">Docente</RouterLink>
          <RouterLink v-if="auth.isSuperAdmin" to="/superadmin" class="btn-header-link">Superadmin</RouterLink>
          <RouterLink to="/quizzes" class="btn-header-link" data-tour="link-quizzes">Evaluaciones</RouterLink>
          <button class="btn-logout" @click="handleLogout">Salir</button>
        </div>
      </div>
    </header>

    <!-- Body -->
    <main class="playground-body">
      <!-- Challenges panel (left) -->
      <ChallengesPanel
        v-if="showChallengesPanel"
        :active-id="challengeStore.activeChallenge?.id ?? null"
        @close="showChallengesPanel = false"
        @select="onChallengeSelect"
      />

      <!-- Editor + output workspace: takes the space left over after the
           challenges panel, so editorSize/output percentages are relative
           to it instead of the full body width (avoids the pair overflowing
           past the viewport when the challenges panel is open). -->
      <div ref="bodyRef" class="workspace">
      <!-- Editor pane -->
      <section class="pane" :style="editorPaneStyle">
        <!-- Student snippet view banner -->
        <div v-if="store.viewingStudentSnippet" class="snippet-view-banner">
          <div class="snippet-view-info">
            <span class="snippet-view-label">Viendo snippet:</span>
            <span class="snippet-view-title">{{ store.viewingStudentSnippet.snippetTitle }}</span>
            <span class="snippet-view-sep">—</span>
            <span class="snippet-view-student">{{ store.viewingStudentSnippet.studentName }}</span>
          </div>
          <button class="snippet-view-close" @click="closeStudentSnippetView">Cerrar vista</button>
        </div>
        <MonacoEditor v-model="store.code" :read-only="!!store.viewingStudentSnippet" @run="handleRun" />
        <div class="editor-toolbar">
          <button
            class="btn-run"
            :class="{ 'btn-run--loading': store.status === 'running' }"
            :disabled="store.status === 'running' || !store.serverHealth"
            @click="handleRun"
          >
            <span v-if="store.status !== 'running'" class="btn-run__content">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor">
                <polygon points="5 3 19 12 5 21 5 3" />
              </svg>
              Ejecutar
            </span>
            <span v-else class="btn-run__content">
              <span class="spinner" />
              Ejecutando...
            </span>
          </button>

          <button
            v-if="store.status === 'running'"
            class="btn-stop"
            @click="store.stopExecution()"
          >
            <svg width="11" height="11" viewBox="0 0 24 24" fill="currentColor">
              <rect x="3" y="3" width="18" height="18" rx="2" />
            </svg>
            Detener
          </button>

          <button v-else class="btn-secondary" @click="store.resetTerminal()">
            Limpiar
          </button>

          <span v-if="!store.serverHealth" class="toolbar-warning">
            El servidor no está disponible
          </span>

          <template v-if="auth.isAuthenticated && !store.viewingStudentSnippet">
            <div class="toolbar-divider" />
            <button
              v-if="snippets.activeSnippet"
              class="btn-update"
              :title="`Actualizar '${snippets.activeSnippet.title}'`"
              @click="handleUpdateSnippet"
            >
              <svg width="11" height="11" viewBox="0 0 24 24" fill="currentColor">
                <path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/>
                <polyline points="17 21 17 13 7 13 7 21" fill="none" stroke="#1e1e2e" stroke-width="2"/>
                <polyline points="7 3 7 8 15 8" fill="none" stroke="#1e1e2e" stroke-width="2"/>
              </svg>
              Actualizar
            </button>
            <button class="btn-secondary" @click="showSaveModal = true">
              Guardar
            </button>
            <button class="btn-secondary btn-snippets" @click="openSnippetsPanel">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6z" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>
                <polyline points="14 2 14 8 20 8" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>
              </svg>
              Mis Snippets
              <span v-if="snippets.activeSnippet" class="active-dot" />
            </button>
            <div class="toolbar-divider" />
            <button
              class="btn-secondary btn-challenges"
              :class="{ 'btn-challenges--active': showChallengesPanel }"
              @click="showChallengesPanel = !showChallengesPanel"
            >
              Retos
              <span v-if="challengeStore.activeChallenge" class="active-dot" />
            </button>
            <button
              class="btn-secondary"
              @click="showAchievementsPanel = true"
              title="Ver mis logros del sandbox"
            >
              🏆 Logros
            </button>
            <button
              v-if="challengeStore.activeChallenge"
              class="btn-submit"
              :class="{
                'btn-submit--passed': challengeStore.activeStatus === 'passed',
                'btn-submit--pending': challengeStore.activeStatus === 'pending_review',
              }"
              :disabled="challengeStore.submitting || !challengeStore.canSubmit"
              @click="handleSubmit"
            >
              <span v-if="challengeStore.submitting" class="spinner" />
              <span v-else-if="challengeStore.activeStatus === 'passed'">Resuelto ✓</span>
              <span v-else-if="challengeStore.activeStatus === 'pending_review'">En revisión ⏳</span>
              <span v-else>Enviar</span>
            </button>
          </template>
        </div>
      </section>

      <!-- Resizable divider -->
      <div
        class="pane-divider"
        :class="{ 'pane-divider--dragging': isDragging }"
        @mousedown.prevent="startDrag"
        @touchstart.prevent="startDragTouch"
        @dblclick="resetSize"
      >
        <div class="divider-handle">
          <span class="divider-dot" />
          <span class="divider-dot" />
          <span class="divider-dot" />
        </div>
      </div>

      <!-- Output pane (splits vertically when a challenge is open) -->
      <section ref="rightPaneRef" class="pane pane--right" :style="outputPaneStyle">
        <template v-if="challengeStore.activeChallenge">
          <div class="ch-desc-pane" :style="{ height: `${descSize}%` }">
            <ChallengeDescription
              :challenge="challengeStore.activeChallenge"
              :last-attempt="challengeStore.lastAttempt"
              :status="challengeStore.activeStatus"
            />
          </div>
          <div
            class="ch-v-divider"
            :class="{ 'ch-v-divider--dragging': isVertDragging }"
            @mousedown.prevent="startVertDrag"
          />
        </template>
        <div class="ch-terminal-pane">
          <div class="output-tabs">
            <button
              class="output-tab"
              :class="{ 'output-tab--active': outputMode === 'terminal' }"
              @click="outputMode = 'terminal'"
            >
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="4 17 10 11 4 5" />
                <line x1="12" y1="19" x2="20" y2="19" />
              </svg>
              Terminal
            </button>
            <button
              class="output-tab"
              :class="{ 'output-tab--active': outputMode === 'canvas' }"
              @click="outputMode = 'canvas'"
            >
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="3" width="18" height="18" rx="2" />
                <polyline points="21 15 16 10 5 21" />
              </svg>
              Canvas
              <span v-if="hasGfxOutput" class="gfx-dot" />
            </button>
          </div>
          <TerminalOutput v-show="outputMode === 'terminal'" :status="store.status" />
          <CanvasRenderer v-show="outputMode === 'canvas'" ref="canvasRef" />
        </div>
      </section>
      </div>
    </main>

    <SaveSnippetModal
      v-if="showSaveModal"
      :code="store.code"
      @close="showSaveModal = false"
      @saved="showSaveModal = false"
    />

    <SnippetsPanel
      v-if="showSnippetsPanel"
      @close="showSnippetsPanel = false"
      @load="handleSnippetLoad"
    />

    <AchievementsPanel
      v-if="showAchievementsPanel"
      @close="showAchievementsPanel = false"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { usePlaygroundStore } from '@/stores/usePlaygroundStore'
import { useAuthStore } from '@/stores/useAuthStore'
import { useSnippetsStore } from '@/stores/useSnippetsStore'
import { badgesApi, type Badge } from '@/api/badgesApi'
import { useChallengesStore } from '@/stores/useChallengesStore'
import { studentProfileApi } from '@/api/studentProfileApi'
import MonacoEditor from './components/MonacoEditor.vue'
import TerminalOutput from './components/TerminalOutput.vue'
import CanvasRenderer from './components/CanvasRenderer.vue'
import SaveSnippetModal from './components/SaveSnippetModal.vue'
import SnippetsPanel from './components/SnippetsPanel.vue'
import ChallengesPanel from './components/ChallengesPanel.vue'
import ChallengeDescription from './components/ChallengeDescription.vue'
import AchievementsPanel from './components/AchievementsPanel.vue'
import { useTour } from '@/composables/useTour'
import { studentTourSteps } from '@/tours/studentTour'

const store = usePlaygroundStore()
const auth = useAuthStore()
const snippets = useSnippetsStore()
const challengeStore = useChallengesStore()
const router = useRouter()
const route = useRoute()
const { shouldShowTour, startTour } = useTour()

const showSaveModal = ref(false)
const showSnippetsPanel = ref(false)
const showChallengesPanel = ref(false)
const showAchievementsPanel = ref(false)

// ── Canvas / Terminal tabs ──────────────────────────────────
const outputMode = ref<'terminal' | 'canvas'>('terminal')
const hasGfxOutput = ref(false)
const canvasRef = ref<InstanceType<typeof CanvasRenderer> | null>(null)

store.onGfxMessage((msg) => {
  hasGfxOutput.value = true
  if (msg.data.cmd === 'init') {
    outputMode.value = 'canvas'
    canvasRef.value?.reset()
  }
  canvasRef.value?.handleGfxCommand(msg.data)
})

// ── Challenge mode ──────────────────────────────────────────
const rightPaneRef = ref<HTMLElement | null>(null)
const descSize = ref(45)    // % of right pane taken by description
const isVertDragging = ref(false)

async function onChallengeSelect(id: string) {
  await challengeStore.openChallenge(id)
  const sc = challengeStore.activeChallenge?.starter_code
  if (sc) store.code = sc
}

async function handleSubmit() {
  if (challengeStore.submitting) return
  store.resetTerminal()
  await challengeStore.submit(store.code)
}

function startVertDrag(e: MouseEvent) {
  isVertDragging.value = true
  const startY = e.clientY
  const startSize = descSize.value

  function onMove(ev: MouseEvent) {
    if (!rightPaneRef.value) return
    const rect = rightPaneRef.value.getBoundingClientRect()
    const delta = ev.clientY - startY
    descSize.value = Math.min(80, Math.max(20, startSize + (delta / rect.height) * 100))
  }

  function onUp() {
    isVertDragging.value = false
    document.removeEventListener('mousemove', onMove)
    document.removeEventListener('mouseup', onUp)
  }

  document.addEventListener('mousemove', onMove)
  document.addEventListener('mouseup', onUp)
}

// ── Badge picker ───────────────────────────────────────────
const BADGES = ref<Badge[]>([])
const showBadgePicker = ref(false)
const badgeWrapperRef = ref<HTMLElement | null>(null)

const selectedBadge = computed(() => auth.user?.badge ?? '🐍')

async function selectBadge(emoji: string) {
  showBadgePicker.value = false
  await auth.setBadge(emoji)
}

function onDocumentClick(e: MouseEvent) {
  if (badgeWrapperRef.value && !badgeWrapperRef.value.contains(e.target as Node)) {
    showBadgePicker.value = false
  }
}

function handleLogout() {
  auth.logout()
  router.push('/login')
}

function closeStudentSnippetView() {
  store.clearStudentSnippetView()
}

async function openSnippetsPanel() {
  showSnippetsPanel.value = true
  await snippets.fetch()
}

function handleSnippetLoad(code: string) {
  store.code = code
}

async function handleUpdateSnippet() {
  await snippets.update(store.code)
}

// ── Resize logic ──────────────────────────────────────────
const bodyRef = ref<HTMLElement | null>(null)
const isDragging = ref(false)
const isMobile = ref(false)

// Tamaño del panel del editor en porcentaje (20–80)
const editorSize = ref(50)

const MIN_SIZE = 20
const MAX_SIZE = 80

const editorPaneStyle = computed(() =>
  isMobile.value
    ? { height: `${editorSize.value}%`, width: '100%' }
    : { width: `${editorSize.value}%`, height: '100%' },
)

const outputPaneStyle = computed(() =>
  isMobile.value
    ? { height: `${100 - editorSize.value}%`, width: '100%' }
    : { width: `${100 - editorSize.value}%`, height: '100%' },
)

function clamp(value: number): number {
  return Math.min(MAX_SIZE, Math.max(MIN_SIZE, value))
}

function startDrag(e: MouseEvent) {
  isDragging.value = true
  const startPos = isMobile.value ? e.clientY : e.clientX
  const startSize = editorSize.value

  function onMove(e: MouseEvent) {
    if (!bodyRef.value) return
    const rect = bodyRef.value.getBoundingClientRect()
    const totalSize = isMobile.value ? rect.height : rect.width
    const delta = (isMobile.value ? e.clientY : e.clientX) - startPos
    editorSize.value = clamp(startSize + (delta / totalSize) * 100)
  }

  function onUp() {
    isDragging.value = false
    document.removeEventListener('mousemove', onMove)
    document.removeEventListener('mouseup', onUp)
  }

  document.addEventListener('mousemove', onMove)
  document.addEventListener('mouseup', onUp)
}

function startDragTouch(e: TouchEvent) {
  isDragging.value = true
  const touch = e.touches[0]!
  const startPos = isMobile.value ? touch.clientY : touch.clientX
  const startSize = editorSize.value

  function onMove(e: TouchEvent) {
    if (!bodyRef.value) return
    const t = e.touches[0]!
    const rect = bodyRef.value.getBoundingClientRect()
    const totalSize = isMobile.value ? rect.height : rect.width
    const delta = (isMobile.value ? t.clientY : t.clientX) - startPos
    editorSize.value = clamp(startSize + (delta / totalSize) * 100)
  }

  function onEnd() {
    isDragging.value = false
    document.removeEventListener('touchmove', onMove)
    document.removeEventListener('touchend', onEnd)
  }

  document.addEventListener('touchmove', onMove, { passive: true })
  document.addEventListener('touchend', onEnd)
}

function resetSize() {
  editorSize.value = 50
}

// ── Mobile detection ──────────────────────────────────────
function checkMobile() {
  isMobile.value = window.innerWidth <= 768
}

// ── Playground logic ──────────────────────────────────────
function handleRun() {
  if (store.status === 'running' || !store.serverHealth) return
  hasGfxOutput.value = false
  canvasRef.value?.reset()
  store.executeCode()
}

onMounted(async () => {
  checkMobile()
  window.addEventListener('resize', checkMobile)
  document.addEventListener('click', onDocumentClick)
  await Promise.all([
    store.checkHealth(),
    store.fetchVersion(),
    badgesApi.list().then(data => { BADGES.value = data }),
  ])

  const snippetId = route.query.viewSnippet as string | undefined
  const studentId = route.query.studentId as string | undefined
  if (snippetId && studentId) {
    try {
      const [snippetData, summaryData] = await Promise.all([
        studentProfileApi.getSnippetDetail(studentId, snippetId),
        studentProfileApi.getSummary(studentId),
      ])
      const studentName = `${summaryData.user.first_name} ${summaryData.user.last_name}`
      store.setStudentSnippetView(snippetData.title, studentName, snippetData.code)
    } catch { /* snippet or student not found */ }
    router.replace({ query: {} })
  }

  if (!auth.isAdmin && shouldShowTour('student')) {
    setTimeout(() => startTour(studentTourSteps, 'student'), 600)
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', checkMobile)
  document.removeEventListener('click', onDocumentClick)
})
</script>

<style scoped>
/* ── Student snippet view banner ──────────────────────────── */
.snippet-view-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.45rem 1rem;
  background: #2a2040;
  border-bottom: 1px solid #cba6f750;
  flex-shrink: 0;
}
.snippet-view-info {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.78rem;
  min-width: 0;
  overflow: hidden;
}
.snippet-view-label { color: #6c7086; flex-shrink: 0; }
.snippet-view-title { color: #cba6f7; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.snippet-view-sep { color: #45475a; flex-shrink: 0; }
.snippet-view-student { color: #a6adc8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.snippet-view-close {
  background: transparent;
  border: 1px solid #cba6f750;
  color: #cba6f7;
  border-radius: 6px;
  padding: 0.25rem 0.65rem;
  font-size: 0.72rem;
  font-family: inherit;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
}
.snippet-view-close:hover { background: #cba6f720; border-color: #cba6f7; }

/* ── Layout ──────────────────────────────────────────────── */
.playground-layout {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
  outline: none;
}

/* Bloquea selección de texto en toda la app mientras se arrastra */
.is-dragging {
  user-select: none;
}

.is-dragging * {
  pointer-events: none;
}

.is-dragging .pane-divider {
  pointer-events: all;
}

/* ── Header ──────────────────────────────────────────────── */
.playground-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 1rem;
  height: 48px;
  background: #181825;
  border-bottom: 1px solid #313244;
  flex-shrink: 0;
  gap: 1rem;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.logo-icon { flex-shrink: 0; }

.header-title {
  font-weight: 700;
  font-size: 0.9rem;
  color: #cdd6f4;
  white-space: nowrap;
}

.header-version {
  font-size: 0.7rem;
  color: #45475a;
  background: #313244;
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.shortcut-hint {
  display: flex;
  align-items: center;
  gap: 0.2rem;
  font-size: 0.72rem;
  color: #6c7086;
}

.shortcut-hint kbd {
  display: inline-flex;
  align-items: center;
  padding: 0.1rem 0.35rem;
  background: #313244;
  border: 1px solid #45475a;
  border-radius: 3px;
  font-family: inherit;
  font-size: 0.68rem;
  color: #a6adc8;
  line-height: 1.4;
}

.health-dot-wrapper {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.health-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}

.dot--ok  { background: #a6e3a1; box-shadow: 0 0 6px #a6e3a180; }
.dot--down { background: #f38ba8; box-shadow: 0 0 6px #f38ba880; }

.health-label { font-size: 0.75rem; }
.label--ok   { color: #a6e3a1; }
.label--down { color: #f38ba8; }

/* ── Body ────────────────────────────────────────────────── */
.playground-body {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

/* Ocupa el espacio restante tras el panel de retos (ancho fijo 280px);
   sin esto, editorSize/outputSize se calculan sobre el ancho total del
   body y el par de paneles se desborda 280px fuera de la ventana cuando
   el panel de retos está abierto. */
.workspace {
  display: flex;
  flex: 1;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

.pane {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  flex-shrink: 0;
}

/* ── Divider ─────────────────────────────────────────────── */
.pane-divider {
  position: relative;
  width: 5px;
  flex-shrink: 0;
  background: #313244;
  cursor: col-resize;
  transition: background 0.15s;
  z-index: 10;
  display: flex;
  align-items: center;
  justify-content: center;
}

.pane-divider:hover,
.pane-divider--dragging {
  background: #585b70;
}

.pane-divider--dragging {
  background: #cba6f7;
}

/* Área de clic extendida sin agrandar visualmente */
.pane-divider::before {
  content: '';
  position: absolute;
  inset: 0 -4px;
}

.divider-handle {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  opacity: 0;
  transition: opacity 0.15s;
}

.pane-divider:hover .divider-handle,
.pane-divider--dragging .divider-handle {
  opacity: 1;
}

.divider-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: #cdd6f4;
}

/* ── Toolbar ─────────────────────────────────────────────── */
.editor-toolbar {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.75rem;
  background: #181825;
  border-top: 1px solid #313244;
  flex-shrink: 0;
}

.btn-run {
  display: inline-flex;
  align-items: center;
  padding: 0.42rem 1.1rem;
  background: #cba6f7;
  color: #1e1e2e;
  border: none;
  border-radius: 6px;
  font-weight: 700;
  font-size: 0.82rem;
  font-family: inherit;
  cursor: pointer;
  transition: background 0.15s, transform 0.1s;
  user-select: none;
}

.btn-run:hover:not(:disabled) {
  background: #d4b4ff;
  transform: translateY(-1px);
}

.btn-run:active:not(:disabled) {
  transform: translateY(0);
}

.btn-run:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  transform: none;
}

.btn-run--loading {
  background: #45475a;
  color: #cdd6f4;
}

.btn-run__content {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.spinner {
  width: 11px;
  height: 11px;
  border: 2px solid #6c7086;
  border-top-color: #cdd6f4;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
  flex-shrink: 0;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.btn-secondary {
  padding: 0.42rem 0.8rem;
  background: transparent;
  color: #6c7086;
  border: 1px solid #313244;
  border-radius: 6px;
  font-size: 0.82rem;
  font-family: inherit;
  cursor: pointer;
  transition: border-color 0.15s, color 0.15s;
  user-select: none;
}

.btn-secondary:hover:not(:disabled) {
  border-color: #585b70;
  color: #a6adc8;
}

.btn-secondary:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.btn-stop {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.42rem 0.9rem;
  background: #3a1e1e;
  color: #f38ba8;
  border: 1px solid #f38ba840;
  border-radius: 6px;
  font-size: 0.82rem;
  font-family: inherit;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s;
  user-select: none;
}

.btn-stop:hover {
  background: #4a2020;
  border-color: #f38ba880;
}

.toolbar-warning {
  margin-left: auto;
  font-size: 0.72rem;
  color: #f38ba8;
}

/* ── Snippets toolbar ────────────────────────────────────── */
.toolbar-divider {
  width: 1px;
  height: 18px;
  background: #313244;
  margin: 0 0.25rem;
  flex-shrink: 0;
}

.btn-update {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.42rem 0.85rem;
  background: #a6e3a1;
  color: #1e1e2e;
  border: none;
  border-radius: 6px;
  font-size: 0.82rem;
  font-weight: 700;
  font-family: inherit;
  cursor: pointer;
  transition: background 0.15s;
}

.btn-update:hover { background: #b8f0b3; }

.btn-snippets {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  position: relative;
}

.active-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #cba6f7;
  flex-shrink: 0;
}

/* ── User menu ───────────────────────────────────────────── */
.user-menu {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding-left: 0.75rem;
  border-left: 1px solid #313244;
}

.user-name-link {
  font-size: 0.78rem;
  color: #a6adc8;
  white-space: nowrap;
  text-decoration: none;
  transition: color 0.15s;
}
.user-name-link:hover { color: #cdd6f4; }

.btn-header-link {
  font-size: 0.75rem;
  color: #cba6f7;
  text-decoration: none;
  padding: 0.25rem 0.6rem;
  border: 1px solid #cba6f740;
  border-radius: 5px;
  transition: background 0.15s;
}

.btn-header-link:hover {
  background: #cba6f715;
}

.btn-logout {
  font-size: 0.75rem;
  color: #6c7086;
  background: transparent;
  border: 1px solid #313244;
  border-radius: 5px;
  padding: 0.25rem 0.6rem;
  cursor: pointer;
  font-family: inherit;
  transition: border-color 0.15s, color 0.15s;
}

.btn-logout:hover {
  border-color: #585b70;
  color: #a6adc8;
}

/* ── Badge picker ────────────────────────────────────────── */
.badge-wrapper {
  position: relative;
}

.badge-btn {
  background: transparent;
  border: 1px solid #313244;
  border-radius: 6px;
  padding: 0.2rem 0.4rem;
  font-size: 1rem;
  cursor: pointer;
  line-height: 1;
  transition: border-color 0.15s, background 0.15s;
}

.badge-btn:hover {
  border-color: #585b70;
  background: #313244;
}

.badge-picker {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  background: #181825;
  border: 1px solid #313244;
  border-radius: 10px;
  padding: 0.5rem;
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 4px;
  z-index: 100;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
}

.badge-option {
  background: transparent;
  border: 1px solid transparent;
  border-radius: 6px;
  padding: 0.3rem;
  font-size: 1.1rem;
  cursor: pointer;
  line-height: 1;
  transition: background 0.1s, border-color 0.1s;
}

.badge-option:hover {
  background: #313244;
}

.badge-option--active {
  border-color: #cba6f7;
  background: #cba6f715;
}

/* ── Challenges toolbar buttons ──────────────────────────── */
.btn-challenges {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  position: relative;
}

.btn-challenges--active {
  border-color: #cba6f7;
  color: #cba6f7;
}

.btn-submit {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.42rem 1rem;
  background: #a6e3a1;
  color: #1e1e2e;
  border: none;
  border-radius: 6px;
  font-weight: 700;
  font-size: 0.82rem;
  font-family: inherit;
  cursor: pointer;
  transition: background 0.15s;
  user-select: none;
}

.btn-submit:hover:not(:disabled) { background: #b8f0b3; }
.btn-submit:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-submit--passed:disabled { background: #a6e3a1; opacity: 0.7; }
.btn-submit--pending:disabled { background: #fab387; opacity: 0.7; }

/* ── Right pane split layout ─────────────────────────────── */
.pane--right {
  flex-direction: column;
}

.ch-desc-pane {
  flex-shrink: 0;
  overflow: hidden;
  border-bottom: none;
}

.ch-v-divider {
  height: 5px;
  flex-shrink: 0;
  background: #313244;
  cursor: row-resize;
  transition: background 0.15s;
  position: relative;
}

.ch-v-divider:hover,
.ch-v-divider--dragging {
  background: #585b70;
}

.ch-v-divider--dragging {
  background: #cba6f7;
}

.ch-v-divider::before {
  content: '';
  position: absolute;
  inset: -4px 0;
}

.ch-terminal-pane {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

/* ── Responsive ──────────────────────────────────────────── */
@media (max-width: 768px) {
  .playground-body {
    flex-direction: column;
  }

  .workspace {
    flex-direction: column;
  }

  .pane-divider {
    width: 100%;
    height: 5px;
    cursor: row-resize;
  }

  .pane-divider::before {
    inset: -4px 0;
  }

  .divider-handle {
    flex-direction: row;
  }

  .shortcut-hint {
    display: none;
  }

  .header-title {
    display: none;
  }

  .header-version {
    display: none;
  }

  .user-name {
    display: none;
  }

  .header-right {
    gap: 0.4rem;
  }

  .btn-header-link,
  .btn-logout {
    font-size: 0.7rem;
    padding: 0.2rem 0.45rem;
  }
}
/* ── Output tabs (Terminal / Canvas) ─────────────────────── */
.output-tabs {
  display: flex;
  gap: 2px;
  padding: 0.3rem 0.5rem 0;
  background: #181825;
  border-bottom: 1px solid #313244;
  flex-shrink: 0;
}

.output-tab {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.25rem 0.65rem;
  background: none;
  border: none;
  border-radius: 4px 4px 0 0;
  color: #6c7086;
  font-size: 0.72rem;
  font-weight: 600;
  cursor: pointer;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  transition: color 0.15s, background 0.15s;
  position: relative;
}

.output-tab:hover {
  color: #cdd6f4;
  background: #1e1e2e;
}

.output-tab--active {
  color: #cba6f7;
  background: #1e1e2e;
  box-shadow: 0 -1px 0 0 #cba6f7 inset;
}

.gfx-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #a6e3a1;
  flex-shrink: 0;
}
</style>