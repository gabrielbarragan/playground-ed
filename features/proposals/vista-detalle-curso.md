# Vista de Detalle de Curso (Docente)

## Problema

En la pestaña "Cursos" del panel de administración (`AdminView.vue:88-149`), el docente solo ve una lista plana de cursos con nombre, código, descripción y un botón para activar/desactivar. Al hacer click en un curso no pasa nada — no hay handler de click en el `<li class="course-manage-item">` (`AdminView.vue:123-143`).

Para saber cuántos estudiantes tiene un curso, qué retos y evaluaciones están asignados, y cuántos estudiantes ya los respondieron, el docente tiene que cruzar manualmente información de tres pestañas distintas (Usuarios, Retos, Evaluaciones), sin ninguna vista que centralice ese resumen por curso.

Tampoco existe una forma rápida de asignar un reto ya creado a un curso adicional: hay que ir a la pestaña Retos, editar el reto y resetear manualmente la lista completa de `course_ids` (`challenges/process.py:199-206`, `update_challenge` reemplaza toda la lista, no agrega de forma incremental).

## Objetivo

Al hacer click en un curso desde la pestaña "Cursos", abrir una vista de detalle que muestre:

1. Información general del curso (nombre, código, descripción, estado).
2. Total de estudiantes matriculados en el curso.
3. Resumen de retos asignados al curso: título, dificultad, puntos, y cuántos estudiantes lo aprobaron sobre el total de estudiantes del curso.
4. Resumen de evaluaciones (quizzes) asignadas al curso: título, puntaje mínimo de aprobación, y cuántos estudiantes la respondieron sobre el total de estudiantes del curso.
5. Una sección/modal para agregar al curso un reto ya existente que todavía no esté asignado a él, sin tener que editar el reto manualmente.

## Estado Actual

### Modelos

- `Course` (`app/models/course.py:6-16`): `name`, `code`, `description`, `is_active`, `created_at`. Sin campos de relación inversa — cualquier resumen (estudiantes, retos, evaluaciones) se arma consultando otras colecciones.
- `Challenge` (`app/models/challenge.py:22-49`): `courses = ListField(ReferenceField("Course"))` — un reto puede pertenecer a varios cursos.
- `Quiz` (`app/models/quiz.py:28-51`): mismo patrón, `courses = ListField(ReferenceField("Course"))`.
- `ChallengeAttempt` (`app/models/challenge_attempt.py:22-56`): `user`, `challenge`, `passed`, `attempt_number` — un estudiante puede tener múltiples intentos por reto.
- `QuizAttempt` (`app/models/quiz_attempt.py:22-46`): `user`, `quiz`, `passed` — un solo intento por `(user, quiz)` según el docstring del modelo.

### Backend

- `app/api/admin/process.py:64-77` (`list_courses`) y `app/api/admin/views.py:54-56`: listan todos los cursos sin scoping por `admin_course_ids` (gap ya existente, ver Notas).
- `app/api/admin/process.py:131-171` (`get_global_stats`): ya calcula `active_users` por curso iterando `_users.get_by_course(course)` — mismo patrón que se reutilizará para "total de estudiantes".
- `app/api/challenges/querysets.py:22-25` (`ChallengeQueryset.get_by_course`): ya existe, retorna retos de un curso (solo activos por default).
- `app/api/challenges/querysets.py:28-49` (`AttemptQueryset`): no existe ningún método para contar estudiantes distintos que aprobaron un reto — hay que agregarlo.
- `app/api/quizzes/querysets.py:29-30` (`QuizQueryset.get_by_course`) y `:37-38` (`AttemptQueryset.get_by_quiz`): ya existen. `get_by_quiz` retorna un intento por estudiante (intento único), así que `.count()` alcanza para "cuántos respondieron".
- `app/api/challenges/process.py:194-212` (`update_challenge`): si el body trae `course_ids`, reemplaza la lista completa de cursos del reto. No hay forma de "agregar" un curso sin reconstruir la lista completa en el cliente.
- No existe ningún endpoint de detalle de curso ni de "retos disponibles para agregar a un curso".

### Frontend

- `AdminView.vue:88-149`: tab "Cursos" — lista simple, sin click handler ni vista de detalle.
- `AdminView.vue:210-226`: en el tab "Usuarios" hay tarjetas `course-card` con `@click="toggleCourseFilter(course.id)"` (línea 219), pero solo filtran la tabla de usuarios — no navegan a ningún detalle.
- No existe ninguna ruta `/admin/courses/:id` en el router (`frontend/src/router`) — toda la navegación del panel admin es por estado interno (`activeTab`), sin sub-rutas.
- `frontend/src/api/adminApi.ts:21-28` (`AdminCourse`): expone `id, name, code, description, is_active, created_at`, sin estadísticas.
- `Challenge` (`types/challenges.d.ts:9-31`) y `Quiz` (`types/quizzes.d.ts`) exponen `courses: {id,name,code}[]`, pero ningún endpoint expone "retos/evaluaciones de este curso con sus estadísticas".

## Cambios Propuestos

### Backend

1. **`AttemptQueryset.count_passed_users(challenge)`** en `app/api/challenges/querysets.py`:
   ```python
   def count_passed_users(self, challenge) -> int:
       return len(self.model.objects(challenge=challenge, passed=True).distinct("user"))
   ```
   Cuenta estudiantes distintos que aprobaron el reto (no intentos — un estudiante puede tener varios intentos).

2. **`get_course_detail(course_id, admin_course_ids)`** en `app/api/admin/process.py`:
   - Busca el curso por id (404 si no existe).
   - `total_students = len(_users.get_by_course(course))`.
   - Para cada reto de `ChallengeQueryset.get_by_course(course, include_inactive=True)`: `{id, title, difficulty, points, requires_review, is_active, passed_count}` usando `count_passed_users`.
   - Para cada quiz de `QuizQueryset.get_by_course(course)`: `{id, title, passing_score, is_active, attempts_count}` usando `len(AttemptQueryset.get_by_quiz(quiz))`.
   - Retorna `{course, total_students, challenges, quizzes}`.

3. **`list_available_challenges_for_course(course_id)`** en `app/api/admin/process.py`:
   - Retos activos cuyo `courses` NO incluya este curso (`Challenge.objects(is_active=True, courses__ne=course)` o filtrado en Python sobre `ChallengeQueryset.get_all()`).
   - Retorna `{id, title, difficulty, points}` de cada uno.

4. **`add_challenge_to_course(course_id, challenge_id)`** en `app/api/admin/process.py`:
   - Valida que el curso y el reto existan.
   - Si el reto ya tiene este curso en `courses` → `ValueError` ("El reto ya está asignado a este curso").
   - Hace `challenge.courses.append(course)` y guarda (append incremental, no reemplaza la lista — a diferencia de `update_challenge`).
   - Retorna el detalle actualizado del curso (reutiliza `get_course_detail`).

5. **Endpoints nuevos en `app/api/admin/views.py`** (mismo router `/api/v1/admin`, protegidos con `get_current_admin`):
   - `GET /api/v1/admin/courses/{course_id}/detail`
   - `GET /api/v1/admin/courses/{course_id}/available-challenges`
   - `POST /api/v1/admin/courses/{course_id}/challenges` — body `{challenge_id: str}`

6. **Serializer** `AddChallengeToCourseSerializer` (`challenge_id: str`) en `app/api/admin/serializer.py`.

### Frontend

1. **`adminApi.ts`**: nuevos tipos `CourseDetail`, `CourseDetailChallenge`, `CourseDetailQuiz`, `AvailableChallenge`, y métodos `getCourseDetail(courseId)`, `listAvailableChallenges(courseId)`, `addChallengeToCourse(courseId, challengeId)`.

2. **`AdminView.vue`**: agregar `@click` en `<li class="course-manage-item">` que setea un ref `viewingCourseId`. Si tiene valor, renderizar `CourseDetailPanel.vue` en lugar de la lista; si es `null`, mostrar la lista como hoy.

3. **`CourseDetailPanel.vue`** (nuevo, `frontend/src/features/admin/components/`):
   - Encabezado: nombre + código del curso, botón "← Volver a Cursos".
   - Stat cards: Total de estudiantes, Total de retos, Total de evaluaciones.
   - Sección "Retos": tabla con título, dificultad, puntos, y `passed_count / total_students` (con estado vacío si `total_students === 0`, para no mostrar una división por cero). Botón "+ Agregar reto existente" que abre el modal.
   - Sección "Evaluaciones": tabla con título, `passing_score`, y `attempts_count / total_students`.
   - Estados vacíos: "Este curso no tiene retos/evaluaciones asignadas todavía."

4. **`AddChallengeToCourseModal.vue`** (nuevo): lista los retos de `listAvailableChallenges(courseId)` con un input de texto para filtrar por título (client-side, mismo patrón que los demás filtros del panel admin) y un botón "Agregar" por fila que llama `addChallengeToCourse` y refresca el detalle del curso.

## Archivos a Crear/Modificar

### Nuevos archivos

| Archivo | Descripción |
|---|---|
| `frontend/src/features/admin/components/CourseDetailPanel.vue` | Vista de detalle de un curso |
| `frontend/src/features/admin/components/AddChallengeToCourseModal.vue` | Modal para agregar retos existentes al curso |

### Archivos a modificar

| Archivo | Cambio |
|---|---|
| `app/api/challenges/querysets.py` | Agregar `AttemptQueryset.count_passed_users(challenge)` |
| `app/api/admin/process.py` | Agregar `get_course_detail()`, `list_available_challenges_for_course()`, `add_challenge_to_course()` |
| `app/api/admin/views.py` | Agregar los 3 endpoints nuevos bajo `/api/v1/admin/courses/{course_id}/...` |
| `app/api/admin/serializer.py` | Agregar `AddChallengeToCourseSerializer` |
| `frontend/src/api/adminApi.ts` | Nuevos tipos y métodos (`getCourseDetail`, `listAvailableChallenges`, `addChallengeToCourse`) |
| `frontend/src/features/admin/AdminView.vue` | Click handler en curso → mostrar `CourseDetailPanel` en vez de la lista |

## Tasks

### Backend

- [ ] **BE-1**: Agregar `AttemptQueryset.count_passed_users(challenge)` en `app/api/challenges/querysets.py` (cuenta usuarios distintos con `passed=True`)
- [ ] **BE-2**: Implementar `get_course_detail(course_id, admin_course_ids)` en `app/api/admin/process.py` — curso, `total_students`, lista de retos con `passed_count`, lista de quizzes con `attempts_count`
- [ ] **BE-3**: Implementar `list_available_challenges_for_course(course_id)` — retos activos no asignados al curso
- [ ] **BE-4**: Implementar `add_challenge_to_course(course_id, challenge_id)` — valida duplicado, hace append incremental a `challenge.courses`
- [ ] **BE-5**: Agregar `AddChallengeToCourseSerializer` en `app/api/admin/serializer.py`
- [ ] **BE-6**: Agregar endpoint `GET /api/v1/admin/courses/{course_id}/detail` en `app/api/admin/views.py`
- [ ] **BE-7**: Agregar endpoint `GET /api/v1/admin/courses/{course_id}/available-challenges`
- [ ] **BE-8**: Agregar endpoint `POST /api/v1/admin/courses/{course_id}/challenges`

### Frontend

- [ ] **FE-1**: Agregar tipos `CourseDetail`, `CourseDetailChallenge`, `CourseDetailQuiz`, `AvailableChallenge` en `adminApi.ts`
- [ ] **FE-2**: Agregar métodos `getCourseDetail()`, `listAvailableChallenges()`, `addChallengeToCourse()` en `adminApi.ts`
- [ ] **FE-3**: Agregar `@click` en cada `<li>` de la lista de cursos (`AdminView.vue`) que abre el detalle (ref `viewingCourseId`)
- [ ] **FE-4**: Crear `CourseDetailPanel.vue` con header, stat cards y botón volver
- [ ] **FE-5**: Sección "Retos" en `CourseDetailPanel.vue` con tabla y ratio `passed_count/total_students`
- [ ] **FE-6**: Sección "Evaluaciones" en `CourseDetailPanel.vue` con tabla y ratio `attempts_count/total_students`
- [ ] **FE-7**: Manejar estados vacíos (sin retos, sin evaluaciones, sin estudiantes — evitar división por cero en el ratio)
- [ ] **FE-8**: Crear `AddChallengeToCourseModal.vue` con filtro de texto client-side y botón "Agregar" por fila
- [ ] **FE-9**: Integrar el modal en `CourseDetailPanel.vue` — al agregar un reto, refrescar el detalle del curso

### Validación

- [ ] **QA-1**: Verificar que al hacer click en un curso se muestra su detalle con los datos correctos
- [ ] **QA-2**: Verificar que el conteo de estudiantes que aprobaron un reto cuenta estudiantes distintos, no intentos
- [ ] **QA-3**: Verificar que el modal de agregar reto solo lista retos que no están ya en el curso
- [ ] **QA-4**: Verificar que agregar un reto ya asignado al curso devuelve error y no duplica la referencia
- [ ] **QA-5**: Verificar que un curso sin estudiantes muestra el estado vacío en vez de un ratio con división por cero
- [ ] **QA-6**: Verificar que el botón "Volver a Cursos" regresa a la lista sin perder el estado de la pestaña

## Requerimientos (Gherkin)

```gherkin
Feature: Vista de detalle de curso
  Como docente
  Quiero ver el detalle de un curso al hacer click en él
  Para tener un resumen centralizado de sus retos, evaluaciones y estudiantes

  Background:
    Given el docente está autenticado en el panel admin
    And existe el curso "Python Básico" con 10 estudiantes matriculados

  # ── Ver detalle ───────────────────────────────────────────

  Scenario: Abrir el detalle de un curso
    Given el curso "Python Básico" tiene 3 retos y 2 evaluaciones asignadas
    When el docente hace click en "Python Básico" en la pestaña Cursos
    Then se muestra la vista de detalle del curso
    And se muestra el total de estudiantes matriculados: 10
    And se listan los 3 retos y las 2 evaluaciones asignadas

  Scenario: Ver cuántos estudiantes aprobaron cada reto
    Given el reto "Fibonacci" está asignado al curso "Python Básico"
    And 4 de los 10 estudiantes del curso aprobaron "Fibonacci"
    When el docente abre el detalle del curso
    Then el reto "Fibonacci" muestra "4/10" estudiantes aprobados

  Scenario: Un estudiante con varios intentos se cuenta una sola vez
    Given el reto "Fibonacci" está asignado al curso "Python Básico"
    And el estudiante "Ana" tiene 3 intentos sobre "Fibonacci", el último aprobado
    When el docente abre el detalle del curso
    Then "Ana" cuenta una sola vez en el total de estudiantes que aprobaron "Fibonacci"

  Scenario: Ver cuántos estudiantes respondieron cada evaluación
    Given la evaluación "Quiz de Sintaxis" está asignada al curso "Python Básico"
    And 6 de los 10 estudiantes del curso respondieron "Quiz de Sintaxis"
    When el docente abre el detalle del curso
    Then la evaluación "Quiz de Sintaxis" muestra "6/10" estudiantes que respondieron

  Scenario: Curso sin retos ni evaluaciones asignadas
    Given el curso "Curso Nuevo" no tiene retos ni evaluaciones asignadas
    When el docente abre el detalle de "Curso Nuevo"
    Then se muestra el mensaje "Este curso no tiene retos asignados todavía"
    And se muestra el mensaje "Este curso no tiene evaluaciones asignadas todavía"

  Scenario: Curso sin estudiantes no muestra división por cero
    Given el curso "Curso Vacío" no tiene estudiantes matriculados
    And tiene el reto "Hola Mundo" asignado
    When el docente abre el detalle de "Curso Vacío"
    Then el reto "Hola Mundo" muestra "0 estudiantes matriculados en el curso" en vez de un ratio inválido

  Scenario: Volver a la lista de cursos
    Given el docente está viendo el detalle de "Python Básico"
    When hace click en "Volver a Cursos"
    Then se muestra nuevamente la lista completa de cursos

  # ── Agregar reto existente al curso ──────────────────────

  Scenario: Agregar un reto existente que no está en el curso
    Given el reto "Recursión Básica" existe y no está asignado a "Python Básico"
    When el docente abre el modal "Agregar reto existente" desde el detalle de "Python Básico"
    And selecciona "Recursión Básica" y confirma
    Then "Recursión Básica" aparece en la lista de retos del curso
    And el conteo de retos asignados aumenta en 1

  Scenario: El modal no muestra retos ya asignados al curso
    Given el reto "Fibonacci" ya está asignado a "Python Básico"
    When el docente abre el modal "Agregar reto existente"
    Then "Fibonacci" no aparece en la lista de retos disponibles

  Scenario: No se puede agregar el mismo reto dos veces
    Given el reto "Fibonacci" ya está asignado a "Python Básico"
    When se intenta agregar "Fibonacci" nuevamente vía la API
    Then el backend responde con error indicando que el reto ya está asignado al curso

  Scenario: Filtrar retos disponibles por texto en el modal
    Given hay 20 retos disponibles para agregar
    When el docente escribe "fibo" en el filtro del modal
    Then solo se muestran los retos cuyo título contiene "fibo"

  Scenario: Agregar un reto a un curso no afecta sus otras asignaciones
    Given el reto "Fibonacci" ya está asignado al curso "Python Avanzado"
    When el docente lo agrega también a "Python Básico"
    Then "Fibonacci" queda asignado a ambos cursos: "Python Avanzado" y "Python Básico"
```

## Notas

- **Sin scoping por `admin_course_ids` en el detalle**: igual que `list_courses()` actualmente (`admin/process.py:64-77`), el nuevo endpoint de detalle no restringe por los cursos asignados al docente — es consistente con el hecho de que la pestaña Cursos ya lista todos los cursos a cualquier docente hoy. Si más adelante se quiere que un docente sin ese curso asignado no pueda ver su detalle, hay que aplicar `get_admin_course_ids(ctx)` también aquí y en `list_courses()` — queda fuera de esta propuesta para no mezclar con el fix de scoping ya resuelto en `[[session-2026-07-05]]` para el panel de revisiones.
- **`update_challenge` sigue reemplazando la lista completa**: el nuevo endpoint `add_challenge_to_course` es un atajo incremental (append) pensado solo para este flujo desde el detalle de curso; no reemplaza ni deprecia el comportamiento existente de `PUT /api/v1/admin/challenges/{id}` con `course_ids`.
- **Quitar un reto/evaluación del curso**: no está en el alcance de esta propuesta (el pedido original solo menciona agregar). Se puede seguir haciendo desde la pestaña Retos/Evaluaciones editando `course_ids` manualmente, o proponerse como mejora futura simétrica a `add_challenge_to_course`.
- **Sin ruta dedicada en el router**: se mantiene el patrón existente de navegación por estado interno (`activeTab` + `viewingCourseId`) en vez de agregar `/admin/courses/:id` al router, para ser consistente con el resto del panel admin (que no usa sub-rutas).
