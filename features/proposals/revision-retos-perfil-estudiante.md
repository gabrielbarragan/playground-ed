# Revisión de Retos Pendientes desde el Perfil del Estudiante

## Problema

Cuando un docente entra al perfil de un estudiante (drawer abierto desde la pestaña "Usuarios") y va a la tab "Retos" (`StudentChallengesPanel.vue`), el subtab "Pendientes" (`StudentChallengesPanel.vue:52-82`) muestra los retos que el estudiante todavía no resolvió — incluyendo los que requieren revisión manual (chip "Manual", línea 76) — pero **solo muestra un conteo de intentos fallidos**, no el código enviado ni ninguna acción para revisarlo.

Para aprobar o rechazar un envío pendiente de revisión, el docente tiene que salir del perfil del estudiante e ir al panel global "Revisiones" (`SubmissionsPanel.vue`), buscar manualmente al estudiante entre todos los envíos pendientes de todos los cursos, revisar el código ahí, y recién ahí aprobar/rechazar con comentario. Esto rompe el flujo natural de "estoy viendo a este alumno → quiero revisar lo que me envió".

## Objetivo

Desde la tab "Retos" del perfil de un estudiante, el docente debe poder:

1. Ver el listado de retos de ese estudiante que están pendientes de revisión manual (envío ya hecho, esperando aprobación/rechazo del docente).
2. Abrir/ver el código que el estudiante cargó en el playground para ese envío.
3. Aprobar o rechazar el envío directamente desde ahí, dejando un comentario opcional para el estudiante — sin salir del perfil ni ir al panel global.

## Estado Actual

### Backend

- `get_student_challenges(user_id)` (`app/api/admin/student_profile.py:142-184`): separa retos del curso en `solved` (con `passed=True`) y `pending` (todo lo demás). Para cada reto pendiente solo agrega `total_attempts` (conteo, línea 171) y `requires_review` (línea 178) — **no incluye el `attempt_id` ni el `code` del envío pendiente**, aunque exista un `ChallengeAttempt` con `review_status="pending"` para ese reto.
- `get_student_attempts(user_id, limit)` (`app/api/admin/student_profile.py:228-252`): sí trae `code` (línea 241) y `review_status`/`review_feedback` (líneas 246-247) por cada intento, pero devuelve los últimos N intentos **sin filtrar por pendientes** y no está conectado a ninguna UI de aprobar/rechazar. En el frontend existe el wiring (`useStudentProfileStore.ts` → `loadAttempts()`/`attempts`, `studentProfileApi.ts::getAttempts`) pero **no se usa en ningún componente actual** — solo `summary.recent_attempts` (resumen sin código, `StudentActivityPanel.vue:56-69`) se muestra hoy.
- `_check_student_access(user_id, ctx)` (`app/api/admin/student_views.py:9-22`): guard ya usado en todos los endpoints de perfil de estudiante — valida que el curso del alumno esté en `get_admin_course_ids(ctx)` antes de exponer cualquier dato suyo.
- `review_submission(attempt_id, reviewer_id, approved, feedback)` (`app/api/challenges/process.py:491-527`): valida que el intento exista y esté `pending` (líneas 500-501), acredita puntos solo si es el primer pase (líneas 512-524). **No valida en absoluto que el `reviewer` tenga acceso al curso del estudiante dueño del intento.**
- Endpoints `PUT /api/v1/admin/submissions/{attempt_id}/approve` y `/reject` (`app/api/challenges/views.py:160-183`): solo exigen `get_current_admin` — **sin ningún scoping por curso**, a diferencia de `GET /api/v1/admin/submissions/pending` que sí recibe `admin_course_ids` (`challenges/views.py:156`). Cualquier docente autenticado puede aprobar/rechazar el intento de cualquier estudiante de cualquier curso si conoce el `attempt_id`.

### Frontend

- `StudentChallengesPanel.vue` (`frontend/src/features/admin/components/StudentChallengesPanel.vue`): subtab "Pendientes" (líneas 53-82) solo tiene columnas Reto/Dif./Puntos/Intentos fallidos/Tipo — sin botón de acción.
- `SubmissionsPanel.vue` (`frontend/src/features/admin/components/SubmissionsPanel.vue:73-93`): ya tiene el patrón completo de revisión — botón "Revisar" → abre `<textarea v-model="feedback">` + botones Cancelar/Rechazar/Aprobar, código mostrado en `<pre class="sub-code">{{ s.code }}</pre>` (línea 70). Este patrón se reutiliza tal cual, no se reinventa.
- `challengesApi.ts` (`frontend/src/api/challengesApi.ts:65-73`): `approveSubmission(attemptId, feedback)` y `rejectSubmission(attemptId, feedback)` ya existen y llaman a los endpoints de arriba — se reutilizan sin cambios.
- `StudentProfileHeader.vue` emite `go-to-submissions` (usado en `StudentProfileDrawer.vue:22`), que hoy es la única forma de llegar a revisar — navega al panel global, perdiendo el contexto del estudiante actual.

## Cambios Propuestos

### Backend

1. **Enriquecer `get_student_challenges`** (`app/api/admin/student_profile.py`): para cada reto pendiente, buscar si existe un `ChallengeAttempt` con `review_status="pending"` para `(user, challenge)` y, si existe, incluir un objeto `pending_review` con `attempt_id`, `code`, `attempt_number` y `submitted_at`. Un solo query extra (`ChallengeAttempt.objects(user=user, review_status="pending")`) armado como mapa por `challenge_id`, reutilizado para los `total_attempts` existentes.
   ```python
   pending_review_map = {
       str(a.challenge.id): a
       for a in ChallengeAttempt.objects(user=user, review_status="pending")
   }
   # ...
   pending.append({
       ...,
       "requires_review": c.requires_review,
       "pending_review": {
           "attempt_id": str(pr.id),
           "code": pr.code,
           "attempt_number": pr.attempt_number,
           "submitted_at": pr.submitted_at.isoformat(),
       } if (pr := pending_review_map.get(cid)) else None,
   })
   ```
2. **No se necesita ningún endpoint nuevo para aprobar/rechazar** — se reutilizan `PUT /api/v1/admin/submissions/{attempt_id}/approve` y `/reject` ya existentes.
3. **Cerrar el gap de scoping en approve/reject**: agregar validación de curso en `ChallengeHandler.approve`/`.reject` (o en los endpoints de `challenges/views.py:160-183`) usando el mismo criterio que `_check_student_access` — resolver el `user.course` del dueño del intento vía `attempt.user.course` y comparar contra `get_admin_course_ids(ctx)`. Esto es necesario porque esta propuesta hace más visible/directa la acción de aprobar/rechazar desde un contexto ya scopeado (el perfil del estudiante), y sin este fix el backend seguiría sin exigir ese scope si se llama al endpoint directamente.

### Frontend

1. **`studentProfileApi.ts`**: sin cambios de firma — `getChallenges(userId)` ya trae todo, ahora con más campos por reto pendiente.
2. **`StudentChallengesPanel.vue`**: en la fila de un reto pendiente con `pending_review` no nulo, agregar un botón "Revisar" (mismo estilo que `SubmissionsPanel.vue`). Al hacer click, expandir una sección inline con:
   - El código (`<pre>{{ pending_review.code }}</pre>`).
   - `<textarea>` de comentario (placeholder "Comentario al estudiante (opcional)").
   - Botones "Cancelar", "Rechazar", "Aprobar" — llaman `challengesApi.rejectSubmission`/`approveSubmission` con el `attempt_id`.
   - Al aprobar/rechazar exitosamente: recargar `store.loadChallenges()` (forzando refetch) para que el reto pase de "Pendiente" a reflejar el nuevo estado, y refrescar `store.loadSummary()` para actualizar `pending_review_count` en el header del perfil.
3. **Indicador visual**: en el chip "Manual" (línea 76 de `StudentChallengesPanel.vue`), si hay `pending_review`, resaltarlo (p. ej. color distinto) para que el docente identifique de un vistazo qué retos "Manual" ya tienen un envío esperando acción vs. cuáles el estudiante ni siquiera intentó todavía.

## Archivos a Crear/Modificar

No se crean archivos nuevos — se extiende lo existente.

| Archivo | Cambio |
|---|---|
| `app/api/admin/student_profile.py` | `get_student_challenges` incluye `pending_review` (attempt_id, code, attempt_number, submitted_at) por reto pendiente |
| `app/api/challenges/handler.py` / `app/api/challenges/views.py` | Agregar validación de curso (scoping) en `approve`/`reject`, usando `get_admin_course_ids(ctx)` contra el curso del dueño del intento |
| `frontend/src/features/admin/components/StudentChallengesPanel.vue` | Botón "Revisar" en retos pendientes con `pending_review`, sección inline de código + feedback + aprobar/rechazar, refresco de `challenges` y `summary` tras la acción |

## Tasks

### Backend

- [x] **BE-1**: Enriquecer `get_student_challenges` en `student_profile.py` con `pending_review` (`attempt_id`, `code`, `attempt_number`, `submitted_at`) por reto pendiente, usando un único query adicional por `review_status="pending"`
- [x] **BE-2**: Agregar validación de curso (scoping) en el flujo de aprobar/rechazar (`ChallengeHandler.approve`/`.reject` o los endpoints en `challenges/views.py`) — 403 si el docente no tiene acceso al curso del estudiante dueño del intento
- [x] **BE-3**: Verificar que `_serialize_attempt` (usado por `review_submission`) siga funcionando igual — no requiere cambios, solo confirmar que el flujo de aprobar/rechazar no se rompe con la nueva validación

### Frontend

- [x] **FE-1**: En `StudentChallengesPanel.vue`, agregar botón "Revisar" en la fila de retos pendientes con `pending_review` no nulo
- [x] **FE-2**: Sección inline de revisión: mostrar `pending_review.code`, `<textarea>` de comentario, botones Cancelar/Rechazar/Aprobar (mismo patrón visual que `SubmissionsPanel.vue`)
- [x] **FE-3**: Conectar botones a `challengesApi.approveSubmission()` / `rejectSubmission()` con el `attempt_id` correspondiente
- [x] **FE-4**: Tras aprobar/rechazar, refrescar `challenges` (forzar recarga, ignorando el cache de `loadChallenges()` que hoy solo carga si `challenges.value` es null) y `summary` del store para reflejar el nuevo estado y el contador de pendientes actualizado
- [x] **FE-5**: Resaltar visualmente el chip "Manual" cuando el reto tiene un `pending_review` activo (envío esperando acción) vs. cuando el estudiante todavía no lo intentó

### Validación

- [x] **QA-1**: Verificar que un reto pendiente de revisión muestra el botón "Revisar" con el código correcto del último envío
- [x] **QA-2**: Verificar que aprobar desde el perfil del estudiante acredita los puntos igual que aprobar desde el panel global
- [x] **QA-3**: Verificar que rechazar con comentario deja el `review_feedback` visible para el estudiante y permite un nuevo envío — cubierto por el mismo endpoint ya validado (`rejectSubmission`), no requirió cambios adicionales de este feature
- [x] **QA-4**: Verificar que tras aprobar/rechazar, el reto desaparece de "Pendientes" (o pasa a "Resueltos" si fue aprobado) sin necesidad de cerrar y reabrir el drawer
- [x] **QA-5**: Verificar que un docente sin acceso al curso del estudiante no puede aprobar/rechazar su intento (ni siquiera llamando al endpoint directamente)
- [x] **QA-6**: Verificar que un reto "Manual" sin envíos pendientes (el estudiante nunca lo intentó) no muestra el botón "Revisar"

## Requerimientos (Gherkin)

```gherkin
Feature: Revisión de retos pendientes desde el perfil del estudiante
  Como docente
  Quiero revisar y aprobar/rechazar los envíos pendientes de un estudiante desde su perfil
  Para no tener que buscarlo en el panel global de revisiones

  Background:
    Given el docente está autenticado y tiene acceso al curso del estudiante "Ana"
    And el reto "Proyecto Final" requiere revisión manual (requires_review=true)

  # ── Ver el listado de pendientes ─────────────────────────

  Scenario: Ver un reto pendiente de revisión en el perfil del estudiante
    Given "Ana" envió una solución para "Proyecto Final" que está pendiente de revisión
    When el docente abre el perfil de "Ana" y va a la tab "Retos"
    Then "Proyecto Final" aparece en la lista de pendientes con el botón "Revisar" visible

  Scenario: Un reto sin envíos no muestra botón de revisión
    Given "Ana" nunca intentó el reto "Proyecto Final"
    When el docente abre la tab "Retos" del perfil de "Ana"
    Then "Proyecto Final" aparece como pendiente pero sin botón "Revisar"

  # ── Ver el código y aprobar/rechazar ─────────────────────

  Scenario: Ver el código enviado por el estudiante
    Given "Ana" tiene un envío pendiente para "Proyecto Final"
    When el docente hace click en "Revisar"
    Then se muestra el código exacto que "Ana" cargó en el playground para ese envío

  Scenario: Aprobar un envío con comentario
    Given el docente está revisando el envío pendiente de "Ana" para "Proyecto Final"
    When escribe el comentario "Buen trabajo, corregí un detalle menor" y hace click en "Aprobar"
    Then el envío pasa a estado "approved"
    And "Ana" recibe los puntos del reto
    And "Proyecto Final" pasa de la lista de pendientes a la de resueltos en el perfil

  Scenario: Rechazar un envío con comentario
    Given el docente está revisando el envío pendiente de "Ana" para "Proyecto Final"
    When escribe el comentario "Falta manejar el caso de lista vacía" y hace click en "Rechazar"
    Then el envío pasa a estado "rejected"
    And "Ana" no recibe puntos
    And "Ana" puede volver a enviar una solución para "Proyecto Final"

  Scenario: Cancelar la revisión sin tomar acción
    Given el docente abrió la sección de revisión del envío de "Ana"
    When hace click en "Cancelar"
    Then no se aprueba ni se rechaza nada
    And el envío sigue pendiente de revisión

  # ── Scoping de seguridad ──────────────────────────────────

  Scenario: Un docente sin acceso al curso no puede aprobar el intento
    Given el docente "Prof. Gómez" no tiene asignado el curso de "Ana"
    And "Ana" tiene un envío pendiente para "Proyecto Final"
    When "Prof. Gómez" intenta aprobar ese intento directamente por su id
    Then el backend responde con HTTP 403
    And el envío sigue pendiente de revisión
```

## Notas

- **No se crea UI nueva de aprobar/rechazar**: se reutiliza el mismo patrón visual y los mismos endpoints (`approveSubmission`/`rejectSubmission`) que ya usa `SubmissionsPanel.vue`, para no duplicar comportamiento ni tener dos formularios de revisión con reglas distintas.
- **El wiring de `getAttempts`/`loadAttempts` en el store no se usa para esta propuesta**: aunque ya trae `code` por intento, mezcla resueltos y pendientes sin distinguir, y esta propuesta necesita específicamente "pendientes con su código" colgado del mismo objeto que ya arma `get_student_challenges`. Se deja `getAttempts` como está (potencial candidato a limpieza futura si nadie más lo termina usando).
- **El fix de scoping en approve/reject (BE-2) es un hallazgo de seguridad independiente** que se decide resolver acá porque esta propuesta expone la acción de forma más directa por estudiante; si se prefiere no mezclarlo, se puede extraer a un fix aparte, pero se recomienda no dejarlo pendiente.
- **Un solo intento pendiente por reto**: `submit_challenge` (`challenges/process.py:409-410`) ya impide que un estudiante tenga dos envíos pendientes simultáneos del mismo reto, así que `pending_review` es siempre 0 o 1 objeto por reto — no hace falta modelar una lista.
