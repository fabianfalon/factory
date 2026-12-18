### Vue

- Vue 3 with `<script setup lang="ts">` (no Options API), Vuetify, Pinia, pnpm.
- Read `docs/conventions/frontend/vue-best-practices.md` before creating or modifying components.
- Reused logic goes in a composable. Components never call services directly: always through a Pinia store.
- No `any`: types live in `src/types/`. `v-for` always with `:key`. Lazy-load routes.
- Route protection via `meta` fields and one global `beforeEach` guard: read `docs/conventions/frontend/vue-router-guards.md`.
  Never check auth inside components.
