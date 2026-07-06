# Organización de Snippets, Cursos, Retos y Evaluaciones (Estudiante)

## Problema

El estudiante tiene varias vistas con listas planas, sin forma de organizarlas ni de tener una visión más amplia de la plataforma:

1. **Snippets**: solo se ven en un drawer angosto (320px) abierto desde el Playground (`SnippetsPanel.vue`), pensado para "cargar código rápido en el editor", no para organizarlos — sin buscador, sin orden configurable, sin filtro por lenguaje o tag.
2. **Cursos de la plataforma**: no existe ninguna vista donde el estudiante vea qué cursos hay en la plataforma además del suyo, ni quién es el docente a cargo de cada uno.
3. **Retos**: `ChallengesPanel.vue` los agrupa siempre por dificultad (fijo `easy → medium → hard`), sin posibilidad de ordenar por fecha de creación o puntos, ni de filtrar por si ya los entregó o por tipo de revisión.
4. **Evaluaciones**: `QuizzesView.vue` los muestra en una grilla simple sin ningún filtro ni orden.

## Objetivo

### Parte A — Dashboard: pestañas "Mis Snippets" y "Cursos"

Agregar un sistema de pestañas al Dashboard del estudiante (hoy es una sola vista vertical) con una pestaña "Resumen" (el contenido actual: stats, heatmap, logros, ranking) y dos pestañas nuevas:

- **"Mis Snippets"**: vista más cómoda que el drawer del Playground — buscar por título/tag, ordenar (fecha de creación, última edición, título), filtrar por lenguaje/tag, ver el código completo y poder abrirlo en el Playground.
- **"Cursos"**: listado de todos los cursos activos de la plataforma, con el/los docente(s) a cargo de cada uno, destacando el curso propio del estudiante.

### Parte B — Filtros y orden en Retos

En `ChallengesPanel.vue`, permitir ordenar por **fecha de creación** o por **puntos**, y filtrar por **entregado/no entregado**, **revisión manual/automática** y **dificultad** — sin perder el agrupamiento visual existente.

### Parte C — Filtros y orden en Evaluaciones

En `QuizzesView.vue`, el mismo tipo de organización adaptado a lo que aplica a quizzes (no tienen dificultad ni revisión manual/automática — siempre se autocalifican): ordenar por **fecha de creación** o por **puntos** (`points_on_pass`/`points_on_complete`), y filtrar por **estado** (pendiente / completada / aprobada).

## Estado Actual

### Snippets

- `SnippetsPanel.vue` (`frontend/src/features/playground/components/SnippetsPanel.vue`): drawer de 320px, lista simple (líneas 24-53), pensado para cargar código en el editor (`handleLoad`, línea 65-69) — no para organizar.
- `useSnippetsStore.ts`: solo `fetch/save/update/remove/load`, sin filtros ni orden.
- `GET /api/v1/snippets/` (`app/api/snippets/views.py:12-13`) → `list_by_user` (`app/api/snippets/process.py:24-27`) trae **todos** los snippets del usuario sin parámetros de filtro/orden — el dataset es chico (personal), así que alcanza con organizar client-side sobre la respuesta ya existente.
- `CodeSnippet` (`app/models/code_snippet.py:13-30`): `title, code, language, tags, is_public, created_at, updated_at` — ya tiene todo lo necesario para buscar/ordenar/filtrar sin tocar el modelo.

### Cursos disponibles

- `GET /api/v1/courses/` (`app/api/courses/views.py:10-11`, sin auth) → `list_active()` (`app/api/courses/process.py:19-20`) devuelve `id, name, code, description, is_active, created_at` — **sin ningún dato de docente**.
- `Course` (`app/models/course.py:6-16`): no tiene campo de docente a cargo — la relación es inversa, vía `User.assigned_courses` (`app/models/user.py:23`, `ListField(ReferenceField("Course"))`).
- **No existe ninguna consulta ya armada** que, dado un curso, devuelva qué docente(s) lo tienen en su `assigned_courses` — hay que agregarla.
- No existe ninguna vista Vue de estudiante que liste los cursos de la plataforma (el único uso de `coursesApi.list()` es para poblar el `<select>` de "Solicitar cambio de curso" en `DashboardView.vue:337`).

### Retos

- `ChallengesPanel.vue` (`frontend/src/features/playground/components/ChallengesPanel.vue`): agrupamiento fijo por dificultad (`DIFFICULTIES`, líneas 79-83; `byDiff()`, líneas 89-91) — sin UI de orden ni filtro.
- `get_my_progress` (`app/api/challenges/process.py:346-376`) ya devuelve por reto: `difficulty`, `points`, `requires_review`, `has_auto_grading`, `status` (`passed|pending_review|unsolved`) — **alcanza para los filtros de dificultad, entregado/no entregado (status ≠ unsolved) y manual/automática (`requires_review`)**, pero **no incluye `created_at`**, necesario para poder ordenar por fecha de creación.
- `ChallengeProgress` (`frontend/src/types/challenges.d.ts:33-42`): mismo set de campos, sin `created_at`.

### Evaluaciones

- `QuizzesView.vue` (`frontend/src/features/quizzes/QuizzesView.vue`): grilla simple (líneas 38-46), toolbar solo con título y contador (líneas 27-32) — sin filtro ni orden.
- `list_quizzes_for_user` (`app/api/quizzes/process.py:357-396`) devuelve `passing_score, points_on_complete, points_on_pass, status (pending|completed|passed)` — **alcanza para filtrar por estado y ordenar por puntos**, pero **no incluye `created_at`** (el modelo sí lo tiene: `app/models/quiz.py:51`).
- `QuizProgress` (`frontend/src/types/quizzes.d.ts:39-52`): mismo set de campos, sin `created_at`.

## Cambios Propuestos

### Parte A — Backend

1. **`UserQueryset.get_teachers_by_course(course)`** en `app/api/users/querysets.py`:
   ```python
   def get_teachers_by_course(self, course):
       return self.model.objects(is_admin=True, is_active=True, assigned_courses=course)
   ```
2. **`list_active_with_teachers()`** en `app/api/courses/process.py`: para cada curso activo, agrega `teachers: [{id, first_name, last_name}]` usando `get_teachers_by_course`. Un curso sin docentes asignados devuelve `teachers: []` (el frontend muestra "Sin docente asignado").
3. **Endpoint nuevo** `GET /api/v1/courses/available` en `app/api/courses/views.py`, protegido con `Depends(get_current_user)` (cualquier usuario autenticado, no solo estudiante) — separado del `GET /api/v1/courses/` público existente para no cambiar el payload que ya consumen el registro y el formulario de cambio de curso.

### Parte A — Frontend

1. **`DashboardView.vue`**: agregar barra de tabs (mismo patrón visual que `AdminView.vue`) con `activeTab` (`'resumen' | 'snippets' | 'cursos'`, default `'resumen'`). El contenido actual (stats, heatmap, logros, ranking) queda envuelto en `v-if="activeTab === 'resumen'"`, sin cambios de comportamiento.
2. **`MySnippetsTab.vue`** (nuevo, `frontend/src/features/dashboard/components/`): reutiliza `useSnippetsStore`. Barra de herramientas: input de búsqueda (título/tag, client-side), `<select>` de orden (más reciente, última edición, título A-Z), chips de filtro por lenguaje/tag (derivados de los snippets cargados, mismo patrón `computed` que `courseOptions` en `SubmissionsPanel.vue`). Cards con preview de código (3 primeras líneas) y click para expandir el código completo. Botón "Abrir en Playground" por snippet: setea el código en `usePlaygroundStore` y navega a `/`.
3. **`AvailableCoursesTab.vue`** (nuevo): lista los cursos de `coursesApi.listAvailable()` (nuevo método), cada card muestra nombre, código, descripción y docente(s) a cargo (o "Sin docente asignado"). El curso propio del estudiante (`auth.user.course.id`) se destaca visualmente (ej. borde o badge "Tu curso").

### Parte B — Backend

1. **`get_my_progress`** (`app/api/challenges/process.py:359-368`): agregar `"created_at": c.created_at.isoformat()` a cada item del resultado.

### Parte B — Frontend

1. **`ChallengeProgress`** (`frontend/src/types/challenges.d.ts`): agregar `created_at: string`.
2. **`ChallengesPanel.vue`**: agregar una barra de herramientas encima de la lista:
   - `<select>` de orden: "Más reciente" (default, por `created_at` desc), "Más puntos primero".
   - Filtro de estado: "Todos" / "Entregados" (`status !== 'unsolved'`) / "No entregados" (`status === 'unsolved'`).
   - Filtro de tipo de revisión: "Todos" / "Manual" (`requires_review`) / "Automática" (`!requires_review`).
   - Filtro de dificultad: se mantiene el agrupamiento visual actual, pero se agregan checkboxes/chips para ocultar grupos completos (fácil/media/difícil) en vez de forzar scroll.
   - Todos los filtros son `computed` client-side sobre `progress` (ya cargado completo, sin necesidad de refetch).

### Parte C — Backend

1. **`list_quizzes_for_user`** (`app/api/quizzes/process.py:381-393`): agregar `"created_at": q.created_at.isoformat()` a cada item del resultado.

### Parte C — Frontend

1. **`QuizProgress`** (`frontend/src/types/quizzes.d.ts`): agregar `created_at: string`.
2. **`QuizzesView.vue`**: ampliar `qv-toolbar` (líneas 27-32) con:
   - `<select>` de orden: "Más reciente" (default), "Más puntos primero" (`points_on_pass + points_on_complete`).
   - Filtro de estado: "Todas" / "Pendientes" / "Completadas" / "Aprobadas" (mapeando `status`).
   - Sin filtro de dificultad ni manual/automática — no aplican a quizzes.

## Archivos a Crear/Modificar

### Nuevos archivos

| Archivo | Descripción |
|---|---|
| `frontend/src/features/dashboard/components/MySnippetsTab.vue` | Vista organizada de snippets propios (buscar/ordenar/filtrar) |
| `frontend/src/features/dashboard/components/AvailableCoursesTab.vue` | Listado de cursos activos con docente(s) a cargo |

### Archivos a modificar

| Archivo | Cambio |
|---|---|
| `app/api/users/querysets.py` | Agregar `get_teachers_by_course(course)` |
| `app/api/courses/process.py` | Agregar `list_active_with_teachers()` |
| `app/api/courses/views.py` | Agregar endpoint `GET /api/v1/courses/available` |
| `app/api/challenges/process.py` | `get_my_progress` incluye `created_at` por reto |
| `app/api/quizzes/process.py` | `list_quizzes_for_user` incluye `created_at` por quiz |
| `frontend/src/types/challenges.d.ts` | `ChallengeProgress` incluye `created_at` |
| `frontend/src/types/quizzes.d.ts` | `QuizProgress` incluye `created_at` |
| `frontend/src/api/coursesApi.ts` | Agregar `listAvailable()` |
| `frontend/src/features/dashboard/DashboardView.vue` | Barra de tabs (Resumen/Mis Snippets/Cursos), contenido actual envuelto en tab "Resumen" |
| `frontend/src/features/playground/components/ChallengesPanel.vue` | Toolbar de orden y filtros (estado, revisión, dificultad) |
| `frontend/src/features/quizzes/QuizzesView.vue` | Toolbar de orden y filtro de estado |

## Tasks

### Parte A — Backend

- [ ] **A-BE-1**: Agregar `UserQueryset.get_teachers_by_course(course)` en `app/api/users/querysets.py`
- [ ] **A-BE-2**: Agregar `list_active_with_teachers()` en `app/api/courses/process.py` — incluye `teachers: [{id, first_name, last_name}]` por curso
- [ ] **A-BE-3**: Agregar endpoint `GET /api/v1/courses/available` (auth requerida) en `app/api/courses/views.py`

### Parte A — Frontend

- [ ] **A-FE-1**: Agregar `activeTab` y barra de tabs en `DashboardView.vue`; envolver el contenido actual en tab "Resumen"
- [ ] **A-FE-2**: Crear `MySnippetsTab.vue` — buscador, orden (fecha creación/edición/título), filtro por lenguaje/tag
- [ ] **A-FE-3**: Cards de snippet con preview + expandir código completo
- [ ] **A-FE-4**: Botón "Abrir en Playground" — setea el código en `usePlaygroundStore` y navega a `/`
- [ ] **A-FE-5**: Agregar `listAvailable()` al API client de cursos
- [ ] **A-FE-6**: Crear `AvailableCoursesTab.vue` — cards con docente(s) a cargo, destacando el curso propio
- [ ] **A-FE-7**: Manejar estado "Sin docente asignado" cuando `teachers` está vacío

### Parte B — Backend/Frontend

- [ ] **B-BE-1**: Agregar `created_at` a `get_my_progress` en `app/api/challenges/process.py`
- [ ] **B-FE-1**: Agregar `created_at` a `ChallengeProgress` en `types/challenges.d.ts`
- [ ] **B-FE-2**: Toolbar en `ChallengesPanel.vue`: orden por fecha/puntos
- [ ] **B-FE-3**: Filtro entregado/no entregado
- [ ] **B-FE-4**: Filtro manual/automática
- [ ] **B-FE-5**: Chips para ocultar/mostrar grupos de dificultad completos

### Parte C — Backend/Frontend

- [ ] **C-BE-1**: Agregar `created_at` a `list_quizzes_for_user` en `app/api/quizzes/process.py`
- [ ] **C-FE-1**: Agregar `created_at` a `QuizProgress` en `types/quizzes.d.ts`
- [ ] **C-FE-2**: Toolbar en `QuizzesView.vue`: orden por fecha/puntos
- [ ] **C-FE-3**: Filtro por estado (pendiente/completada/aprobada)

### Validación

- [ ] **QA-1**: Verificar que las tabs del Dashboard no rompen el contenido actual (stats, heatmap, logros, ranking) al moverlo a "Resumen"
- [ ] **QA-2**: Verificar búsqueda, orden y filtro de snippets en la nueva tab
- [ ] **QA-3**: Verificar que "Abrir en Playground" carga el código correcto y navega bien
- [ ] **QA-4**: Verificar que la tab "Cursos" muestra el/los docente(s) correctos por curso, y "Sin docente asignado" cuando corresponde
- [ ] **QA-5**: Verificar que el curso propio del estudiante se destaca visualmente en la lista
- [ ] **QA-6**: Verificar orden y filtros combinados en Retos (ej. dificultad + no entregado + manual)
- [ ] **QA-7**: Verificar orden y filtro de estado en Evaluaciones

## Requerimientos (Gherkin)

```gherkin
Feature: Dashboard — Mis Snippets
  Como estudiante
  Quiero ver y organizar mis snippets desde el Dashboard
  Para encontrarlos más fácil que en el drawer angosto del Playground

  Background:
    Given el estudiante está autenticado y tiene snippets guardados en distintos lenguajes y tags

  Scenario: Buscar un snippet por título
    When el estudiante escribe "fibonacci" en el buscador de la tab "Mis Snippets"
    Then solo se muestran los snippets cuyo título contiene "fibonacci"

  Scenario: Ordenar snippets por título
    When el estudiante selecciona ordenar por "Título A-Z"
    Then los snippets se muestran en orden alfabético

  Scenario: Filtrar snippets por lenguaje
    Given hay snippets en "python" y en "javascript"
    When el estudiante filtra por lenguaje "python"
    Then solo se muestran los snippets de "python"

  Scenario: Abrir un snippet en el Playground
    When el estudiante hace click en "Abrir en Playground" sobre un snippet
    Then se navega al Playground con el código de ese snippet cargado en el editor

Feature: Dashboard — Cursos disponibles
  Como estudiante
  Quiero ver los cursos de la plataforma y quién los dicta
  Para conocer la oferta de cursos y a sus docentes

  Background:
    Given el estudiante está autenticado y pertenece al curso "Python Básico"
    And existen los cursos activos "Python Básico" y "Python Avanzado"

  Scenario: Ver el docente a cargo de un curso
    Given el docente "Prof. García" tiene asignado el curso "Python Avanzado"
    When el estudiante abre la tab "Cursos"
    Then el curso "Python Avanzado" muestra a "Prof. García" como docente a cargo

  Scenario: Curso sin docente asignado
    Given el curso "Python Avanzado" no tiene ningún docente asignado
    When el estudiante abre la tab "Cursos"
    Then el curso "Python Avanzado" muestra "Sin docente asignado"

  Scenario: El curso propio se destaca
    When el estudiante abre la tab "Cursos"
    Then el curso "Python Básico" aparece marcado como "Tu curso"

Feature: Filtros y orden en Retos
  Como estudiante
  Quiero ordenar y filtrar los retos disponibles
  Para encontrar más rápido lo que quiero resolver

  Background:
    Given el estudiante tiene retos de distintas dificultades, puntos y fechas de creación
    And algunos retos ya fueron entregados y otros no
    And algunos retos requieren revisión manual y otros se autocalifican

  Scenario: Ordenar retos por puntos
    When el estudiante selecciona ordenar por "Más puntos primero"
    Then los retos se muestran de mayor a menor puntaje

  Scenario: Ordenar retos por fecha de creación
    When el estudiante selecciona ordenar por "Más reciente"
    Then los retos se muestran del más nuevo al más antiguo

  Scenario: Filtrar retos no entregados
    When el estudiante filtra por "No entregados"
    Then solo se muestran los retos con estado "unsolved"

  Scenario: Filtrar retos de revisión manual
    When el estudiante filtra por "Manual"
    Then solo se muestran los retos con requires_review=true

  Scenario: Combinar filtros
    When el estudiante filtra por dificultad "Difícil" y estado "No entregados"
    Then solo se muestran los retos difíciles que el estudiante no entregó

Feature: Filtros y orden en Evaluaciones
  Como estudiante
  Quiero ordenar y filtrar las evaluaciones disponibles
  Para priorizar cuáles responder primero

  Background:
    Given el estudiante tiene evaluaciones pendientes, completadas y aprobadas

  Scenario: Ordenar evaluaciones por puntos
    When el estudiante selecciona ordenar por "Más puntos primero"
    Then las evaluaciones se muestran de mayor a menor puntaje total posible

  Scenario: Filtrar evaluaciones pendientes
    When el estudiante filtra por "Pendientes"
    Then solo se muestran las evaluaciones que todavía no respondió
```

## Notas

- **Todo lo de snippets es client-side**: dado que `GET /api/v1/snippets/` ya trae todos los snippets del usuario (dataset personal, chico), no hace falta agregar parámetros de búsqueda/orden al backend — alcanza con `computed` en el frontend, igual que ya se hace en `SubmissionsPanel.vue` para sus filtros.
- **"Lo mismo para las evaluaciones" se adapta a lo que aplica**: los quizzes no tienen dificultad ni distinción manual/automática (siempre se autocalifican) — el filtro de estado usa `pending/completed/passed` en vez de `entregado/no entregado`, y no hay filtro de dificultad ni de tipo de revisión para esta parte.
- **Nuevo endpoint en vez de extender el público**: `GET /api/v1/courses/` es usado hoy sin autenticación por el registro y el formulario de cambio de curso — se agrega `GET /api/v1/courses/available` aparte (con auth) para no acoplar el payload de esos flujos con la info de docentes.
- **Docente sin cursos asignados no aparece en ningún curso**: `assigned_courses` vacío significa "sin scope" (ver `[[gestion-cursos-docentes-cambio-curso]]`), no "todos los cursos" — un docente así no se muestra como encargado de ningún curso, lo cual es el comportamiento esperado.
- **La barra de tabs del Dashboard sigue el mismo patrón visual que `AdminView.vue`** (activeTab + botones), para mantener consistencia entre paneles.
