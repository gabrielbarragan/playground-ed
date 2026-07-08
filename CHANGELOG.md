# Changelog

## Fix de overflow y botones inaccesibles en el Playground

- **Fecha**: 2026-07-07
- **Rama**: `fix/challenges-open-doesntwork`

### Cambios

- fix(frontend): agregar `ref` al import de Vue faltante en `ChallengesPanel.vue` — el `setup()` lanzaba `ReferenceError: ref is not defined` al abrir el panel "Retos", error no controlado que rompía el ciclo de render de `PlaygroundView` y dejaba toda la barra de botones (Limpiar, Guardar, Mis Snippets, Retos, Logros) sin responder a clics
- fix(frontend): agregar `min-width:0`/`max-width:100%`/`overflow-wrap:break-word` en `ChallengeDescription.vue` — protecciones de wrap faltaban en `.ch-header`/`.ch-title`/`.ch-fn-tag` (título y funciones requeridas), `.ch-body > *`/`.ch-section` (contenedores flex en columna sin min-width:0, vulnerables al bug clásico de flexbox), y en textos dinámicos sin protección (`.ch-ast-msg`, `.ch-feedback`, `.ch-pending-note`, `.ch-bonus-text`)
- fix(frontend): envolver editor + divisor + panel de salida en un nuevo `<div class="workspace">` (`PlaygroundView.vue`) — causa raíz del desborde de la descripción del reto: `editorSize`/`outputSize` se calculaban como porcentaje del ancho **total** de `.playground-body`, sin descontar los 280px fijos del panel "Retos" cuando estaba abierto; como `.pane` tiene `flex-shrink:0`, el conjunto se desbordaba ~285px fuera de la ventana, recortado de forma invisible por `overflow:hidden` (sin scrollbar). El wrapper `.workspace` (`flex:1; min-width:0`) hace que los porcentajes se calculen sobre el espacio restante
- fix(frontend): mover `ref="bodyRef"` (usado para calcular el ancho al arrastrar el divisor entre paneles) del `<main>` al nuevo `.workspace` — corrige la sensibilidad del arrastre cuando el panel "Retos" está abierto

---

## Vista de detalle de curso (Docente)

- **Fecha**: 2026-07-05
- **Rama**: `fix/code-execution-with-string-inputs`

### Cambios

- feat(api): agregar `AttemptQueryset.count_passed_users(challenge, user_ids)` en `challenges/querysets.py` — escopeado a los estudiantes de un curso puntual, no global
- feat(api): agregar `QuizAttemptQueryset.count_by_quiz_scoped(quiz, user_ids)` en `quizzes/querysets.py`, mismo criterio de scoping
- feat(api): agregar `get_course_detail()`, `list_available_challenges_for_course()` y `add_challenge_to_course()` en `admin/process.py`
- feat(api): `add_challenge_to_course()` agrega el curso a `challenge.courses` de forma incremental (append), sin reemplazar la lista completa como hace `update_challenge()`
- feat(api): agregar `AddChallengeToCourseSerializer` en `admin/serializer.py`
- feat(api): agregar endpoints `GET /api/v1/admin/courses/{id}/detail`, `GET /api/v1/admin/courses/{id}/available-challenges` y `POST /api/v1/admin/courses/{id}/challenges`
- feat(frontend): click en un curso de la pestaña "Cursos" del panel admin abre `CourseDetailPanel.vue` en lugar de la lista
- feat(frontend): crear `CourseDetailPanel.vue` — stat cards (estudiantes/retos/evaluaciones), tabla de retos con ratio de aprobados sobre total de estudiantes, tabla de evaluaciones con ratio de respondieron, estados vacíos sin división por cero
- feat(frontend): crear `AddChallengeToCourseModal.vue` — lista retos activos no asignados al curso, filtro de texto client-side, botón "Agregar" por fila
- feat(frontend): agregar tipos `CourseDetail`, `CourseDetailChallenge`, `CourseDetailQuiz`, `AvailableChallenge` y métodos `getCourseDetail()`, `listAvailableChallenges()`, `addChallengeToCourse()` en `adminApi.ts`

---

## Organización de snippets, cursos, retos y evaluaciones (Estudiante)

- **Fecha**: 2026-07-05
- **Rama**: `fix/code-execution-with-string-inputs`

### Cambios

- feat(api): agregar `UserQueryset.get_teachers_by_course(course)` en `users/querysets.py`
- feat(api): agregar `list_active_with_teachers()` en `courses/process.py` y endpoint `GET /api/v1/courses/available` (requiere autenticación) en `courses/views.py`, separado del `GET /api/v1/courses/` público existente
- feat(api): incluir `created_at` por reto en `get_my_progress()` (`challenges/process.py`) y por evaluación en `list_quizzes_for_user()` (`quizzes/process.py`)
- feat(frontend): agregar tipo `CourseWithTeachers` y método `listAvailable()` en `coursesApi.ts`
- feat(frontend): agregar barra de tabs "Resumen / Mis Snippets / Cursos" en `DashboardView.vue`, contenido existente envuelto en tab "Resumen"
- feat(frontend): crear `MySnippetsTab.vue` — buscador por título/tag, orden (más reciente/última edición/título), filtro por lenguaje, preview de código con expandir, botón "Abrir en Playground"
- feat(frontend): crear `AvailableCoursesTab.vue` — listado de cursos activos con docente(s) a cargo, curso propio del estudiante destacado
- feat(frontend): agregar toolbar de orden (fecha/puntos) y filtros (entregado/no entregado, manual/automática, chips para ocultar dificultad) en `ChallengesPanel.vue`
- feat(frontend): agregar toolbar de orden (fecha/puntos) y filtro de estado (pendiente/completada/aprobada) en `QuizzesView.vue`
- feat(frontend): agregar `created_at` a `ChallengeProgress` (`types/challenges.d.ts`) y `QuizProgress` (`types/quizzes.d.ts`)

---

## Revisión de retos pendientes desde el perfil del estudiante

- **Fecha**: 2026-07-05
- **Rama**: `fix/code-execution-with-string-inputs`

### Cambios

- feat(api): `get_student_challenges()` incluye `pending_review` (`attempt_id`, `code`, `attempt_number`, `submitted_at`) por reto pendiente que ya tiene un envío esperando revisión manual
- feat(api): agregar `get_attempt_course_id()` en `challenges/process.py` y su passthrough en `ChallengeHandler`, para resolver el curso del estudiante dueño de un intento
- fix(api): agregar validación de scoping por curso (`_check_attempt_access`) en los endpoints `PUT /admin/submissions/{id}/approve` y `/reject` — responden 403 si el docente no tiene acceso al curso del estudiante dueño del intento
- feat(frontend): botón "Revisar" en retos pendientes con envío, con sección inline (código enviado, comentario, Cancelar/Rechazar/Aprobar) en `StudentChallengesPanel.vue`
- feat(frontend): resaltar visualmente el chip "Manual" cuando el reto tiene un envío esperando revisión
- feat(frontend): agregar `loadChallenges(force)` en `useStudentProfileStore.ts` para forzar el refetch de retos tras aprobar/rechazar

---

## Fix del filtro de curso en revisión de envíos

- **Fecha**: 2026-07-05
- **Rama**: `fix/code-execution-with-string-inputs`

### Cambios

- fix(api): `_serialize_attempt()` en `challenges/process.py` ahora incluye `user.course` (`id`, `name`, `code`) en la respuesta
- fix(api): `list_pending_reviews()` filtra `course_id` por `user.course.id` en vez de `challenge.courses` — antes, un reto asignado a varios cursos hacía que el filtro mostrara estudiantes de cursos distintos al seleccionado
- fix(frontend): `Attempt.user` incluye `course` en `types/challenges.d.ts`
- fix(frontend): `courseOptions` y el filtro `filtered` en `SubmissionsPanel.vue` ahora usan `s.user.course` en vez de `s.challenge.courses`

---

## Fix de ejecución de código con `input()` y strings

- **Fecha**: 2026-07-05
- **Rama**: `fix/code-execution-with-string-inputs`

### Cambios

- fix(api): reemplazar `pipe.readline()` por lectura en chunks (`pipe.read()`) en `InteractiveExecutor._stream_pipe()` — el prompt de `input("...")` no termina en `\n`, así que quedaba atascado en el buffer del backend y nunca se mostraba hasta después de que el estudiante ya había respondido
- fix(api): mantener el buffering por línea completa solo para los comandos gráficos `__GFX__:`, evitando que se rompa su detección cuando llegan mezclados con texto normal dentro del mismo chunk

---

## Tour interactivo de onboarding

- **Fecha**: 2026-06-25
- **Rama**: `feature/management-courses-change-course`

### Cambios

#### Setup

- feat(frontend): instalar `driver.js` v1.x como dependencia
- feat(frontend): crear `frontend/src/tours/tourTheme.css` con estilos custom Catppuccin Mocha para los popovers de driver.js
- feat(frontend): importar `tourTheme.css` globalmente en `main.ts`
- feat(frontend): crear composable `frontend/src/composables/useTour.ts` con `shouldShowTour()`, `startTour()` y `resetTour()` usando `localStorage` por clave de rol

#### Tour del Playground (Estudiante)

- feat(frontend): crear `frontend/src/tours/studentTour.ts` con 10 pasos (header, editor, ejecutar, terminal, snippets, retos, enviar, dashboard, evaluaciones, badge)
- feat(frontend): integrar tour en `PlaygroundView.vue` — se activa en `onMounted` con delay de 500ms si es el primer login del estudiante
- feat(frontend): agregar atributos `data-tour` a los links de Dashboard y Evaluaciones en el header del Playground

#### Tour del Dashboard (Estudiante)

- feat(frontend): crear `frontend/src/tours/dashboardTour.ts` con 5 pasos (header, estadísticas, actividad, ranking, perfil)
- feat(frontend): agregar atributos `data-tour="section-activity"` y `data-tour="section-ranking"` en `DashboardView.vue`
- feat(frontend): integrar tour en `DashboardView.vue` — se activa tras cargar datos si es el primer ingreso al Dashboard y el usuario no es admin

#### Tour del Panel Admin (Docente)

- feat(frontend): crear `frontend/src/tours/adminTour.ts` con 12 pasos (header, usuarios, stats, filtro cursos, perfil estudiante, cursos, retos, revisiones, solicitudes, evaluaciones, logros, analítica)
- feat(frontend): integrar tour en `AdminView.vue` — se activa en `onMounted` con delay de 600ms si es el primer ingreso del docente al panel admin
- feat(frontend): agregar atributos `data-tour` a tabs del panel admin

#### Repetir tour

- feat(frontend): agregar sección "Tour de la plataforma" en el sidebar de perfil del Dashboard con botones "Tour del Playground", "Tour del Dashboard" (solo estudiantes) y "Tour del Panel Admin" (solo admins)
- feat(frontend): el botón "Tour del Dashboard" relanza el tour en la vista actual sin navegar; los demás resetean la key y navegan a la ruta correspondiente

---

## Asignación de cursos a docentes y solicitud de cambio de curso

- **Fecha**: 2026-06-24
- **Rama**: `feature/snippets-students-in-editor`

### Cambios

#### Asignación de cursos a docentes (Superadmin)

- feat(model): agregar campo `assigned_courses` (ListField de ReferenceField a Course) en modelo `User`
- feat(api): agregar helper `get_admin_course_ids()` en `auth.py` y campo `assigned_course_ids` en `UserContext`
- feat(api): agregar endpoint `PUT /api/v1/superadmin/users/{userId}/courses` para asignar cursos a docentes
- feat(api): extender serialización de usuario en superadmin para incluir `assigned_courses`
- feat(api): filtrar `list_users()` en `admin/process.py` por cursos asignados del docente
- feat(api): filtrar `get_global_stats()` en `admin/process.py` por cursos asignados del docente
- feat(api): agregar validación `_check_student_access()` en todos los endpoints de `student_views.py` (HTTP 403 si el docente no tiene acceso al curso del estudiante)
- feat(api): filtrar envíos pendientes de revisión por cursos del docente en `challenges/process.py`
- feat(frontend): extender tipo `SuperAdminUser` con campo `assigned_courses` en `superAdminApi.ts`
- feat(frontend): agregar método `assignCourses()` en `superAdminApi.ts`
- feat(frontend): agregar columna "Cursos asignados" con badges en tabla de usuarios de `SuperAdminView.vue`
- feat(frontend): crear modal `AdminCourseAssignModal.vue` con checkboxes de cursos activos

#### Solicitud de cambio de curso (Estudiante → Docente)

- feat(model): crear modelo `CourseChangeRequest` con campos user, from_course, to_course, reason, status, resolved_by, rejection_reason
- feat(api): crear módulo `app/api/course_requests/` con querysets, process, serializer y views
- feat(api): agregar endpoint `POST /api/v1/users/me/course-change-request` para crear solicitud
- feat(api): agregar endpoint `GET /api/v1/users/me/course-change-request` para consultar solicitud pendiente
- feat(api): agregar endpoint `GET /api/v1/admin/course-change-requests` para listar solicitudes filtradas por cursos del docente
- feat(api): agregar endpoint `PUT /api/v1/admin/course-change-requests/{requestId}/resolve` para aprobar o rechazar
- feat(frontend): crear API client `courseRequestsApi.ts` con createRequest, getMyPendingRequest, listPendingRequests, resolveRequest
- feat(frontend): agregar sección "Mi curso" en `ProfileView.vue` con formulario de solicitud y estado pendiente
- feat(frontend): crear `CourseRequestsPanel.vue` con lista de solicitudes, botones aprobar/rechazar y campo de razón de rechazo
- feat(frontend): agregar tab "Solicitudes" en `AdminView.vue`

---

## Ver snippet de estudiante en el editor

- **Fecha**: 2026-06-24
- **Rama**: `feature/snippets-students-in-editor`

### Cambios

- feat(api): agregar función `get_student_snippet_detail()` en `student_profile.py` para obtener snippet individual con código completo
- feat(api): registrar endpoint `GET /api/v1/admin/users/{userId}/snippets/{snippetId}` en `student_views.py`
- feat(frontend): agregar `getSnippetDetail(userId, snippetId)` en `studentProfileApi.ts`
- feat(frontend): agregar estado `viewingStudentSnippet` con acciones `setStudentSnippetView()` y `clearStudentSnippetView()` en `usePlaygroundStore`
- feat(frontend): hacer clickeables los snippet cards en `StudentSnippetsPanel.vue` con evento `view-snippet`
- feat(frontend): propagar evento `view-snippet` desde `StudentProfileDrawer` hasta `AdminView`
- feat(frontend): navegar al Playground con query params `viewSnippet` y `studentId` desde `AdminView`
- feat(frontend): leer query params en `PlaygroundView`, cargar snippet completo y activar modo solo lectura
- feat(frontend): mostrar banner indicador con título del snippet, nombre del estudiante y botón "Cerrar vista"
- feat(frontend): ocultar botones de guardar/actualizar/enviar en modo vista de snippet
- feat(frontend): agregar prop `readOnly` con watcher dinámico en `MonacoEditor`

## Bloqueo de pegado y drag & drop en el editor

- **Fecha**: 2026-06-24
- **Rama**: `feature/snippets-students-in-editor`

### Cambios

- feat(frontend): bloquear `drop` y `dragover` en el contenedor del editor Monaco
- feat(frontend): bloquear `beforeinput` con tipos `insertFromPaste` e `insertFromDrop`
- feat(frontend): bloquear atajo `Shift+Insert` como método alternativo de pegado

---

## Bloqueo de reenvío de retos resueltos o pendientes

- **Fecha**: 2026-06-22
- **Rama**: `feature/filtros-revision-envios`

### Cambios

- feat(api): agregar guard en `submit_challenge()` que bloquea envíos a retos ya aprobados
- feat(api): agregar guard en `submit_challenge()` que bloquea envíos a retos con revisión pendiente
- feat(api): agregar método `has_pending_review()` en `AttemptQueryset`
- feat(frontend): agregar computed `canSubmit` y `activeStatus` en `useChallengesStore`
- feat(frontend): condicionar botón "Enviar" con texto dinámico ("Resuelto ✓" / "En revisión ⏳") en `PlaygroundView`
- feat(frontend): agregar banner de estado en `ChallengeDescription` cuando el reto está bloqueado

---

## Filtros y ordenamiento en revisión de envíos

- **Fecha**: 2026-06-22
- **Rama**: `feature/filtros-revision-envios`

### Cambios

- feat(api): agregar filtros por curso y ordenamiento en endpoint de envíos pendientes
- feat(api): incluir datos de cursos asociados en la serialización de intentos
- feat(frontend): agregar selectores de filtro por curso y por reto en panel de envíos
- feat(frontend): agregar ordenamiento por fecha, estudiante, reto y puntos con dirección asc/desc
- feat(frontend): mostrar contador de resultados filtrados vs total
- refactor(frontend): actualizar firma de `pendingSubmissions` para aceptar múltiples parámetros de consulta
- feat(types): extender tipo `Attempt.challenge` con campo opcional `courses`
- feat(vite): agregar proxy para rutas `/health` y `/version` en servidor de desarrollo
