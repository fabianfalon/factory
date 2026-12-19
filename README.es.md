# factory

<div align="center"><img alt="Versión" src="https://img.shields.io/badge/versión-0.7.1-blue"><img alt="Python" src="https://img.shields.io/badge/python-3.10%2B%20solo%20stdlib-3776AB?logo=python&logoColor=white"><img alt="Tests" src="https://img.shields.io/badge/tests-83%20en%20verde-brightgreen"><img alt="Agentes" src="https://img.shields.io/badge/agentes-Claude%20Code%20%7C%20Grok%20Build-8A2BE2"><img alt="Licencia" src="https://img.shields.io/badge/licencia-MIT-green"></div>

<p align="center">
🇺🇸 <a href="./README.md">English</a> | 🇪🇸 <a href="./README.es.md">Español</a>
</p>

**factory** es mi fábrica de software personal para trabajar con agentes de IA como Claude Code y Grok Build. Se instala
una vez y se aplica a cualquier proyecto, nuevo o existente, para que los agentes trabajen siguiendo mis
convenciones y para que lo que entregan llegue comprobado. Se puede usar de dos maneras: como apoyo mientras
programas tú con el agente, o dándole una tarea completa para que la haga solo y te devuelva un pull request listo
para revisar.

## Índice

- [Qué problema resuelve](#qué-problema-resuelve)
- [Cómo funciona](#cómo-funciona)
  - [1. Preparar el proyecto](#1-preparar-el-proyecto)
  - [2. Trabajar con tu agente en el día a día](#2-trabajar-con-tu-agente-en-el-día-a-día)
  - [3. Delegar una tarea completa con `factory go`](#3-delegar-una-tarea-completa-con-factory-go)
  - [Por qué te puedes fiar del resultado](#por-qué-te-puedes-fiar-del-resultado)
- [Instalación](#instalación)
- [Referencia](#referencia)
  - [Comandos](#comandos)
  - [Qué añade `init`](#qué-añade-init)
  - [Reglas, no prosa](#reglas-no-prosa)
  - [Skills y subagentes](#skills-y-subagentes)
  - [Configuración](#configuración)
- [Hoja de ruta](#hoja-de-ruta)
- [Contribuir](#contribuir)
- [Licencia](#licencia)

## Qué problema resuelve

Los agentes de IA escriben código rápido, pero si los dejas sueltos aparecen siempre los mismos problemas: se
saltan las convenciones del proyecto aunque estén escritas en un documento, dicen que los tests pasan cuando no es
así, escriben tests que no comprueban nada, meten varios cambios en un mismo commit o firman los commits con el
nombre del modelo. Y cuando les corriges algo, en la siguiente sesión lo han olvidado.

La idea de factory es que lo importante no dependa de que el agente "se porte bien", sino de comprobaciones que no
puede saltarse:

- **Las convenciones se convierten en reglas que se ejecutan.** En vez de escribir "las vistas no hacen consultas a
  la base de datos" y esperar que el agente lo lea, hay un test de arquitectura que falla si lo hace. Lo que no se
  puede comprobar con una regla se queda como documento, pero indicando que nadie lo vigila.
- **Hay barreras que el agente no puede desactivar.** Los hooks de git rechazan commits mal escritos o con
  atribución de IA, y un guard bloquea comandos peligrosos como `git push --force` o `git reset --hard`, tanto en
  Claude Code como en Grok Build.
- **La fábrica no se cree lo que dice el agente: lo comprueba ella misma.** Cuando trabaja sola, ejecuta los checks,
  verifica que los tests nuevos de verdad prueban algo y pide a otro modelo que revise el cambio antes de abrir el PR.

Hay dos cosas que nunca se automatizan: **los commits no llevan atribución de IA** y **mergear a `main` siempre lo
decide una persona**.

## Cómo funciona

### 1. Preparar el proyecto

Desde la carpeta de tu proyecto ejecutas `factory init` indicando los stacks que usa (por ejemplo Python, Django y
PostgreSQL). La fábrica añade al repo todo lo que necesitan los agentes y nunca sobrescribe tus ficheros:

- un `AGENTS.md` con los principios de trabajo, las reglas de tu stack y los comandos del proyecto. Claude Code lo
  lee a través de `CLAUDE.md` y Grok Build lo lee directamente, así que los dos agentes reciben las mismas
  instrucciones;
- los documentos de convenciones de tus stacks, en `docs/conventions/`;
- las reglas que se ejecutan: una configuración de ruff compartida y unos tests de arquitectura;
- los hooks de git y el guard de comandos, junto con la configuración de Claude Code y Grok Build que los activa;
- un `factory.conf` donde indicas cómo se ejecutan los checks de tu proyecto (lint, tests, etc.).

Si el proyecto ya existe y tiene código que incumple alguna regla, no hace falta arreglarlo todo de golpe: se
guarda una "línea base" con las infracciones actuales, que solo puede reducirse. Así el código nuevo cumple las
reglas desde el primer día y el viejo se va limpiando poco a poco.

Más adelante, cuando el kit cambie, `factory sync` actualiza esos ficheros en el proyecto sin tocar los que hayas
modificado tú.

### 2. Trabajar con tu agente en el día a día

Para el trabajo normal, en el que tú vas dirigiendo al agente, la fábrica aporta skills (instrucciones que el agente
carga cuando las necesita) para seguir siempre el mismo ciclo:

```
/create-plan  →  /implement-plan-phase  →  /run-checks  →  /commit  →  (repetir por fase)  →  /create-pull-request
                         ↑                                                                        │
                 corrección tuya  →  /create-rule  (una regla que falla en segundos)  ←  /review-pr
```

Primero se escribe un plan dividido en fases pequeñas, y cada fase entrega algo que funciona de principio a fin. El
agente implementa una sola fase, ejecuta los checks, hace commit y se para para que lo revises. Al terminar abre un
pull request explicando el porqué del cambio y cómo se ha verificado.

La parte más importante es la flecha de vuelta. Cuando corriges al agente, por ejemplo porque ha puesto lógica de
negocio en un modelo, no basta con decírselo: `/create-rule` convierte esa corrección en una regla que falla en
segundos la próxima vez, para que no tengas que repetirla.

### 3. Delegar una tarea completa con `factory go`

Cuando la tarea está clara, puedes dársela entera a la fábrica y dejarla trabajar sola. Lo más sencillo es un solo
comando con el ticket:

```bash
factory go --ticket TMF3-1127    # Jira: un agente lee el ticket (solo lectura) y escribe la tarea
factory go --issue 42            # GitHub: se lee con gh, sin necesidad de agente
```

O, dentro de Claude Code, basta con pedirlo: *"haz TMF3-1127 con la factory"*. La skill `factory-go` lo lanza en
segundo plano y solo vuelve con el PR, o con lo que necesita de ti (un plan que aprobar, un ticket poco claro). La
rama (`fix/TMF3-1127-...`) y cada commit (`... [TMF3-1127]`) llevan la clave del ticket.

También puedes escribir tú la tarea. Funciona mejor con criterios de aceptación, es decir, ejemplos concretos de lo
que debe pasar:

```bash
factory go word-count --prompt "Add GET /v1/word-count?text=<text> returning {words, unique}.

Acceptance criteria:
- 'the cat the hat' returns words 4 and unique 3
- an empty or missing text returns 422"
```

A partir de ahí, la fábrica coordina a varios agentes, cada uno con un papel distinto:

1. **Lee el ticket** (si le pasas uno). Si no tiene criterios de aceptación claros, se para antes de escribir
   código y te dice qué preguntas hay que contestar en el ticket.
2. **Prepara un espacio aislado.** Crea una rama `feat/word-count` a partir de `dev` en una copia de trabajo
   separada (un *worktree* de git). Tu carpeta del proyecto no se toca y puedes seguir trabajando en ella.
3. **Un agente planificador escribe el plan** y estima su riesgo. Si la tarea toca algo delicado, como
   autenticación, pagos, migraciones de datos o una API pública, la fábrica se para y espera a que revises el plan
   y lo apruebes con `factory approve`. No depende solo del modelo: palabras como *security* o *permission* en la
   tarea suben el riesgo por sí solas. El plan no entra en el repositorio: va en la descripción del PR.
4. **Otro agente escribe tests de aceptación a partir de tus criterios.** Estos tests se guardan fuera del proyecto
   y el agente que va a programar nunca los ve; solo recibe un "contrato" con los nombres de funciones y rutas que
   debe respetar. Por eso se llaman tests *sellados*: el programador no puede adaptar el código a los tests, tiene
   que hacer lo que pide la tarea.
   Esto pasa cuando la tarea trae criterios de aceptación, y también en los planes de riesgo alto que no los
   traen: entonces los tests salen de la tarea y del plan aprobado.
5. **El agente implementador programa el plan fase a fase.** Después de cada fase, la fábrica comprueba por su
   cuenta que el trabajo está commiteado y que los checks del proyecto pasan, y entonces marca la fase como hecha
   en el plan. Si algo falla, le devuelve el error al agente y le pide que repita esa misma fase.
6. **La fábrica verifica el resultado.** Comprueba tres cosas:
   - que los tests que ha escrito el implementador **fallan** con el código de antes del cambio. Si pasan igual con
     el código viejo, es que no prueban nada (a esto se le llama *red check*);
   - que los tests sellados pasan. Si alguno falla, el implementador no recibe el test, solo una descripción del
     síntoma (por ejemplo, "mul(0, 5) debería ser 0");
   - que siguen pasando los tests sellados de features anteriores, para no romper lo que ya se entregó.
7. **Un agente revisor, con un modelo distinto, revisa el cambio.** Puede aprobarlo, pedir correcciones (que vuelven
   al implementador) o indicar que hace falta una persona. Si lo aprueba con comentarios menores, el implementador
   tiene una ronda para arreglar los fáciles. Lo que tenga que decidir una persona (por ejemplo, datos existentes
   que ahora se rechazarán) va arriba del todo en el PR.
8. **La fábrica abre el pull request.** Antes trae los últimos cambios de `dev` y repite los checks. El PR incluye el
   porqué, qué se ha comprobado y la revisión como comentario. Aquí se para: el merge lo haces tú.

Mientras tanto puedes ver cómo va con `factory status`. Todo queda registrado en `.factory/runs/`: lo que se le
pidió a cada agente, lo que respondió, cuánto tardó y cuánto costó. Como referencia, una feature pequeña real (un
endpoint con su regla de dominio y cuatro criterios de aceptación) costó unos 1,50 $ y unos 3 minutos de agentes.

<!-- Experimental: if rendering fails, preview on GitHub -->
```mermaid
graph TD
  A[rama y worktree desde dev] --> B[el planificador escribe el plan]
  B -->|riesgo alto| H[espera tu aprobación]
  B --> C[otro agente escribe tests sellados]
  C --> D[el implementador programa una fase]
  D -->|checks en rojo| D
  D --> E[la fábrica verifica]
  E -->|síntomas| D
  E --> F[un revisor con otro modelo]
  F -->|pide cambios| D
  F --> G[pull request a dev]
  G -->|solo con confianza ganada| M[merge automático a dev]
```

### Por qué te puedes fiar del resultado

La fábrica no da por bueno nada que no haya comprobado ella misma, y además pone límites para que una tarea no se
le vaya de las manos:

- **Presupuestos.** Cada tarea tiene un límite de coste y de minutos, y hay otro límite diario para todos los
  proyectos. Antes de cada llamada a un agente se comprueba el límite; si se alcanza, la tarea se pausa y puedes
  reanudarla con `factory go NOMBRE`.
- **Confianza que se gana.** Cada entrega deja un registro con datos como si salió bien a la primera, cuántas
  correcciones necesitó o cuánto costó. `factory stats` resume esos datos y `factory trust` indica si el proyecto
  lleva suficientes entregas buenas seguidas.
- **Merge automático solo cuando se lo ha ganado.** Por defecto la fábrica nunca mergea. Si activas
  `automerge = dev`, mergea a `dev` solo cuando se cumplen todas estas condiciones: la confianza está ganada, el CI
  del PR está en verde, la revisión fue aprobada, el plan no era de riesgo alto y no se han tocado rutas marcadas
  como delicadas (`risky_paths`). A `main` no mergea nunca.
- **Los agentes no salen de su worktree.** Cada agente trabaja en su propio worktree de git, y un guard de shell
  bloquea lo que un agente desatendido no debe hacer: instalar paquetes, usar Docker, leer credenciales o conectarse
  a bases de datos. El guard lee el texto del comando, así que frena errores, no a un agente empeñado en saltárselo.
  Donde funciona el sandbox del sistema de Claude Code (macOS, o Linux con la configuración de abajo),
  `sandbox = on` lo añade: cada comando de shell del agente solo puede escribir en su worktree, no tiene red salvo
  los dominios que permitas (`sandbox_domains`) y no llega a Docker. El trabajo que necesita servicios, como
  levantar el entorno o ejecutar Playwright, va en los comandos del proyecto (`setup`, `e2e`), que ejecuta la
  propia fábrica. Un contenedor por entrega, que es la frontera de verdad, está en la hoja de ruta.

## Instalación

Necesitas Python 3.10 o superior (la fábrica solo usa la biblioteca estándar, no hay que instalar dependencias) y
`git`. Para que trabaje sola también necesitas `gh`, el CLI de GitHub, y el CLI de al menos un agente: `claude`,
o `grok` para Grok Build. `agent` sigue abriendo el mismo CLI de Grok Build.

El sandbox de los agentes (`sandbox = on`) es opcional. En macOS viene incluido y no hay que instalar nada. En Linux
necesita `bubblewrap` y `socat` (`sudo apt-get install bubblewrap socat`). Windows nativo no tiene sandbox; dentro de
WSL2 sigue los pasos de Linux.

**Ubuntu 24.04 o posterior.** AppArmor restringe los user namespaces (`kernel.apparmor_restrict_unprivileged_userns
= 1`) y su perfil `bwrap-userns-restrict` deja arrancar bubblewrap pero le niega dentro la capacidad que necesita
Claude Code. Entonces cada comando en el sandbox falla con `apply-seccomp: ... nested userns is
capability-restricted`. `factory check` lo detecta y las entregas se paran antes de que arranque ningún agente. La
página de problemas de Claude Code describe un perfil de AppArmor para `/usr/bin/bwrap` y, como último recurso,
desactivar la restricción; los dos son cambios en todo el sistema. Si no los quieres, deja `sandbox = off`: el guard
sigue funcionando.

```bash
git clone https://github.com/fabianfalon/factory.git ~/Projects/factory
ln -s ~/Projects/factory/bin/factory ~/.local/bin/factory
factory version
```

Para ver el flujo completo antes de usarla en un proyecto real, lanza el demo: crea un proyecto de juguete con un
remoto local y ejecuta `factory go --ticket DEMO-1` con agentes simulados, así que no gasta tokens.

```bash
factory demo              # y luego prueba los escenarios que te sugiere: checks en rojo, tests vacíos, planes de riesgo...
```

Con eso ya puedes aplicar la fábrica a tus proyectos y usar `factory go`, porque ambos leen las skills y los prompts
directamente de este repo. Para preparar un proyecto:

```bash
cd my-project
git switch -c chore/factory-setup
factory init --stacks python,django,postgres   # --git-init para una carpeta nueva, --python-root backend si hace falta
# rellena en factory.conf los comandos de tu proyecto: check, lint, test...
factory sync
factory check --run
```

Cuando esté listo, haz commit en `dev`. Así los hooks y el guard se aplican a todo el que trabaje en el repo,
incluidos los agentes de `factory go`.

Si además quieres tener las skills y los subagentes disponibles en cualquier sesión de Claude Code o Grok Build, puedes
enlazarlos con `factory install`. Es opcional:

```bash
factory install --dry-run   # muestra qué enlazaría y qué se saltaría
factory install
```

> [!WARNING]
> `install` nunca sobrescribe algo que no sea suyo: si ya existe una skill con el mismo nombre (por ejemplo, de otro
> playbook), se la salta y te avisa. Por eso, si tienes otro kit instalado, acabarías con una mezcla de los dos. Lo
> mejor es desinstalar uno antes de instalar el otro. `factory uninstall` solo quita lo que apunta a este repo.

## Referencia

Esta parte es para consultar: los comandos, los ficheros que añade la fábrica, las reglas que se comprueban y los ajustes de `factory.conf`.

### Comandos

| Comando | Qué hace |
|---|---|
| `factory init [PATH] [--stacks a,b]` | Aplica el kit a un proyecto. Nunca sobrescribe tus ficheros. |
| `factory sync [PATH] [--force]` | Refresca los ficheros gestionados y los bloques de `AGENTS.md`. Los ficheros que cambiaste se conservan salvo con `--force`. |
| `factory check [PATH] [--run]` | Comprueba la configuración (y ejecuta el comando de check del proyecto). |
| `factory prose [PATH]` | Tokens que cuestan las instrucciones de los agentes por sesión, frente a `prose_budget`. |
| `factory go --ticket KEY` / `--issue N` | Entrega un ticket de Jira o una issue de GitHub de forma desatendida. |
| `factory go NAME --prompt "..."` | Entrega una tarea escrita. `--task-file` en lugar de `--prompt`; sin flags, reanuda, también después de `failed`. |
| `factory demo [DIR]` | El flujo completo en un proyecto de juguete con agentes simulados (sin tokens). |
| `factory approve NAME [--run]` | Aprueba un plan que espera en `plan-review`. |
| `factory status` | Todas las entregas, su estado, coste y minutos. |
| `factory clean NAME [--forget]` | Quita el worktree de una entrega. La rama se conserva. |
| `factory acceptance list\|show\|drop` | Consulta o descarta suites de aceptación selladas. |
| `factory stats [--all] [--days N]` | Tasa a la primera, aceptación, coste y minutos por entrega. |
| `factory trust` | ¿Se ha ganado este proyecto el automerge a la rama de integración? |
| `factory runners` | Los comandos de agente resueltos para cada rol. |
| `factory install [--dry-run] [--force]` / `uninstall` | Enlaza o desenlaza skills y subagentes para Claude Code y Grok Build. |

### Qué añade `init`

| Ruta | Dueño | Qué |
|---|---|---|
| `AGENTS.md` | bloques: kit · Project notes: tú | principios, reglas del stack, comandos del proyecto, índice de convenciones |
| `CLAUDE.md` | tú | `@AGENTS.md` (Grok Build lee `AGENTS.md` directamente) |
| `factory.conf` | tú | stacks, ramas, comandos, ajustes de entrega |
| `docs/conventions/` | kit | documentos de convenciones de los stacks elegidos |
| `.githooks/commit-msg` | kit | Conventional Commits, rechaza trailers de atribución de IA |
| `.githooks/pre-push` | kit | rechaza pushes a ramas protegidas y cambios en migraciones que ya están en la rama de integración |
| `ruff.factory.toml` | kit | reglas de ruff compartidas; la config de ruff del proyecto hace `extend` de ella |
| `<python_root>/tests/architecture/test_factory_rules.py` | kit | reglas de arquitectura con una baseline que solo encoge |
| `.factory/hooks/guard-shell.py` | kit | bloquea `--no-verify`, force-push, push a main, `reset --hard`, `export`/`printenv`, `gh pr merge` |
| `.claude/settings.json` | fusionado | atribución desactivada, reglas deny, el guard como hook `PreToolUse` |
| `.cursor/hooks.json` | fusionado | el guard como hook `beforeShellExecution` |
| `.github/pull_request_template.md` | tú | Why, What changes, Evidence, How I verified it, Risk and rollback |

### Reglas, no prosa

Cada documento de convenciones termina diciendo cómo se hace cumplir (`Enforced by:` o `**Not enforced**: <por qué>`),
y `factory check` avisa de los documentos que son solo prosa.

<details>
<summary>Las reglas y qué detectan</summary>

| Regla | Dónde | Detecta |
|---|---|---|
| `django-models-data-only` | test de arquitectura | sobrescribir `save()` / `clean()` en modelos |
| `django-views-without-orm` | test de arquitectura | `.objects` en vistas: las consultas van en servicios |
| `django-services-without-http` | test de arquitectura | `rest_framework` / `django.http` en servicios |
| `django-serializers-explicit-fields` | test de arquitectura | `fields = "__all__"` |
| `django-user-model-indirection` | test de arquitectura + ruff `TID251` | la clase `User` de otra app, `django.contrib.auth.models.User` |
| `django-migrations-named` / `-reversible` | test de arquitectura | nombres `NNNN_auto_*`, `RunPython` sin reverse |
| migraciones inmutables | `pre-push` | cambios en migraciones que ya están en la rama de integración |
| `fastapi-domain-pure` | test de arquitectura | FastAPI, Pydantic, ORMs, clientes HTTP en `src/domain` |
| `fastapi-application-framework-free` | test de arquitectura | FastAPI, ORMs, clientes HTTP en los casos de uso |
| `fastapi-wiring-in-dependencies` | test de arquitectura | `src.infrastructure` importado fuera de `dependencies.py` |
| capas | import-linter | `api → infrastructure → application → domain` |
| sin `unittest.mock`, sin `print`, funciones tipadas, bandit | ruff | |

Para adoptar las reglas en un proyecto existente: `ruff check . --add-noqa` y
`FACTORY_BASELINE_WRITE=1 pytest tests/architecture` registran las violaciones de hoy. Ambas baselines solo encogen.

</details>

### Skills y subagentes

| Skill | Úsala cuando |
|---|---|
| `create-plan` | una tarea toca varias capas o necesita más de un commit |
| `implement-plan-phase` | toca implementar la siguiente fase de un plan y parar para revisión |
| `commit` | hay que commitear: Conventional Commits, sin atribución de IA, nunca hace push por su cuenta |
| `create-pull-request` | hay que abrir o actualizar un PR con evidencias y cómo se verificó |
| `review-pr` | hay que revisar una rama o PR contra las convenciones y las 4 R |
| `run-checks` | hay que ejecutar los checks del proyecto y arreglar los fallos |
| `create-rule` | has corregido al agente: conviértelo en regla, o en un doc corto si ninguna regla puede comprobarlo |
| `deterministify` | quieres hacer cumplir las convenciones que un repositorio ya tiene |
| `tdd`, `add-tests` | desarrollo guiado por tests, tests para código existente |
| `new-endpoint`, `new-django-app`, `new-django-project`, `make-migration` | scaffolding para el stack |
| `security-audit` | bandit, auditoría de dependencias, secretos en el código |
| `factory-go` | quieres entregar un ticket o issue con la fábrica y recibir el PR |

Subagentes: `architect` (Opus), `code-review` (Sonnet), `run-checks` (Haiku). En Grok Build heredan el modelo, y los de
solo lectura se ejecutan con `readonly: true`.

### Configuración

`factory.conf` vive en cada proyecto y es tuyo. Los principales ajustes de entrega:

<details>
<summary>Entrega, aceptación, presupuestos y confianza</summary>

| Clave | Por defecto | Significado |
|---|---|---|
| `runner_plan` / `runner_implement` / `runner_review` / `runner_acceptance` | `claude-plan` / `claude` / `claude-review` / `claude` | runner por rol, de `runners.conf` |
| `model_plan` / `model_implement` / `model_review` / `model_acceptance` | vacío (el del CLI) | modelo por rol; mejor uno distinto para review y aceptación |
| `plan_approval` | `auto` | `auto`: espera el riesgo alto · `human`: espera todo plan · `off` |
| `review` / `pr` | `on` / `on` | paso de review / push y apertura de PR |
| `max_attempts` / `max_review_cycles` | `3` / `2` | rondas de feedback por fase / por review |
| `test_files` | vacío | comando para ejecutar ficheros de test concretos, p. ej. `pytest -q {files}`; activa el red check y la aceptación |
| `require_tests` | `on` | un cambio sin tests vuelve al implementador |
| `jira_site` / `runner_ticket` | vacío / `claude-ticket` | dónde se leen los tickets y el agente que los lee (solo lectura) |
| `branch_pattern` / `commit_suffix` | el de tickets / `[{key}]` | nombre de rama y sufijo de commit de las entregas con ticket |
| `plan_in_repo` | `off` | `off`: el plan va en la descripción del PR, no en el código |
| `risk_keywords` | security, permission, payment... | palabras de la tarea que hacen el plan de riesgo alto |
| `review_polish` | `on` | una ronda para arreglar los comentarios menores del revisor |
| `sandbox` | `off` | `on`: sandbox del sistema para los comandos de los agentes (ver Instalación) |
| `sandbox_domains` | vacío | dominios a los que pueden llegar los comandos de los agentes, p. ej. `pypi.org` |
| `acceptance` | `auto` | tests sellados cuando la tarea trae criterios de aceptación o el riesgo del plan es alto · `on` · `off` |
| `max_feature_cost_usd` / `max_feature_minutes` / `daily_cost_usd` | `10` / `90` / `30` | presupuestos, comprobados antes de cada llamada a un agente |
| `automerge` | `off` | `dev`: mergea a la rama de integración cuando se ha ganado la confianza |
| `risky_paths` | vacío | globs que siempre mergea un humano, p. ej. `*/migrations/*,*/auth/*` |
| `trust_window` / `trust_min_deliveries` / `trust_first_pass_rate` | `10` / `5` / `0.7` | qué hace ganar la confianza |
| `ci_wait` / `ci_timeout` / `merge_method` | `on` / `1800` / `merge` | un PR sin checks de CI nunca se mergea |

Los comandos de los runners están en `runners.conf`. Se sobrescriben en `~/.factory/runners.conf` o en
`.factory/runners.conf`.

</details>

## Hoja de ruta

- [x] Base: `AGENTS.md` gestionado, skills y subagentes para Claude Code y Grok Build, hooks y guard de shell (0.1.0)
- [x] Convenciones deterministas: config de ruff compartida, tests de arquitectura, baselines que solo encogen (0.2.0)
- [x] Entrega desatendida: `factory go` de la tarea al pull request (0.3.0)
- [x] Confianza: aceptación sellada, presupuestos, estadísticas de entregas y puerta de confianza para el automerge
      a `dev` (0.4.0)
- [x] Desatendida desde un ticket: `--ticket` (Jira) y `--issue` (GitHub), riesgo determinista, plan fuera del
      repositorio, ronda de pulido, decisiones humanas en el PR, `factory demo` y la skill `factory-go` (0.5.0)
- [x] Endurecida con entregas reales: aceptación sellada en planes de riesgo alto, el implementador no sale de su
      worktree, `e2e` en la verificación, estado atómico con un solo proceso por entrega, `init` propone los
      comandos y sandbox opcional para los agentes (0.6.0, 0.7.x)
- [ ] **Un contenedor por entrega**: el agente, los checks y los tests se ejecutan en un contenedor endurecido
      construido a partir del proyecto, con sus propios servicios (base de datos, caché) desde un compose y sin
      acceso al sistema
- [ ] **Disparadores de GitHub**: una etiqueta en un issue lanza la entrega, `/approve` reanuda un plan que espera
      revisión y la fábrica informa de su avance en el issue. Solo cuentan las etiquetas de usuarios permitidos
- [ ] **`factory serve`**: un proceso en un servidor dedicado que vigila GitHub (solo conexiones de salida, sin
      puertos abiertos), ejecuta una cola de entregas en paralelo con dependencias y muestra un panel para
      seguirlas y aprobar planes
- [ ] Seguridad del servidor: defensa en profundidad, tokens con el mínimo permiso y ningún puerto abierto (detalles
      en la hoja de ruta)
- [x] Verificar de punta a punta el runner de Grok Build
- [ ] Config de ESLint compartida para el frontend y un stack Django-DDD
- [ ] Soporte para Codex

Detalles en [`docs/roadmap.md`](docs/roadmap.md).

## Contribuir

Es un kit personal, pero las issues y las ideas son bienvenidas. Para trabajar en él:

```bash
python3 -m unittest discover -s tests   # init, sync, check, install, hooks, guard y 46 escenarios de factory go
# prueba en rojo/verde de cada regla (necesita un python con pytest y ruff):
FACTORY_TEST_PYTHON=<PATH_TO_PYTHON_WITH_PYTEST_AND_RUFF> python3 -m unittest discover -s tests
```

- `bin/factory` solo usa la biblioteca estándar de Python. Que siga así.
- Los tests de `factory go` usan agentes guionizados y un `gh` falso (`tests/fakes/`): no se gastan tokens.
- Los commits siguen Conventional Commits. El repo usa `template/.githooks` como ruta de hooks, así que aquí también
  se rechazan las líneas de atribución de IA.
- Los pull requests ejecutan [TestProctor](https://github.com/testproctor/testproctor) para que una suite en verde
  no entre si los tests se han debilitado.

## Licencia

[MIT](LICENSE) © 2026 Fabián Falón
