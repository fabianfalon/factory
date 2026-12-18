# Vue Best Practices

## Convention

Vue 3 with Composition API, Vite, and Pinia. Components are small and focused, logic lives in composables or stores, and performance is addressed at the component level before reaching for global optimizations.

---

## Project structure

```
frontend/
├─.eslintrc.js                 # JavaScript-based configuration file for ESLint
└─src/
  ├── assets/
  ├── components/
  │   ├── ui/                  # Generic, reusable components (Button, Modal, Input)
  │   └── <feature>/           # Components scoped to a feature
  ├── composables/             # Reusable logic (useAuth, usePagination)
  ├── layouts/                 # Page layout wrappers
  ├── pages/                   # Route-level components (one per route)
  ├── router/
  │   └── index.ts
  ├── stores/                  # Pinia stores, one per domain
  │   └── <domain>.store.ts
  ├── services/                # API calls, one file per resource
  │   └── <resource>.service.ts
  ├── types/                   # Shared TypeScript types/interfaces
  └── main.ts
```

---

## Components

### Single responsibility

One component does one thing. If it needs a subtitle to explain what it does, split it.

```vue
<!-- Good: focused -->
<UserAvatar :user="user" />
<UserBadge :role="user.role" />

<!-- Bad: too many responsibilities in one component -->
<UserCard /> <!-- renders avatar + badge + bio + actions + notifications -->
```

### Composition API always

Use `<script setup>` — it is the recommended syntax and has the least boilerplate.

```vue
<!-- Good -->
<script setup lang="ts">
import { ref, computed } from 'vue'

const props = defineProps<{ userId: number }>()
const count = ref(0)
const doubled = computed(() => count.value * 2)
</script>
```

```vue
<!-- Bad: Options API -->
<script>
export default {
  props: ['userId'],
  data() { return { count: 0 } },
  computed: { doubled() { return this.count * 2 } }
}
</script>
```

### Props

- Always type props with TypeScript generics — no untyped `defineProps({})`
- Use `withDefaults` for optional props
- Props flow down, events flow up — never mutate a prop directly

```ts
// Good
const props = withDefaults(
  defineProps<{
    label: string
    disabled?: boolean
    size?: 'sm' | 'md' | 'lg'
  }>(),
  { disabled: false, size: 'md' }
)

// Bad
const props = defineProps(['label', 'disabled'])  // no types
```

### Emit

Always declare emits with types:

```ts
const emit = defineEmits<{
  submit: [value: string]
  cancel: []
}>()
```

---

## Composables

Extract any logic that is reused across two or more components, or that is complex enough to test independently.

```ts
// composables/usePagination.ts
import { ref, computed } from 'vue'

export function usePagination(totalItems: Ref<number>, pageSize = 20) {
  const currentPage = ref(1)
  const totalPages = computed(() => Math.ceil(totalItems.value / pageSize))

  function nextPage() {
    if (currentPage.value < totalPages.value) currentPage.value++
  }

  function prevPage() {
    if (currentPage.value > 1) currentPage.value--
  }

  return { currentPage, totalPages, nextPage, prevPage }
}
```

Rules:

- Name starts with `use`
- Returns only what the caller needs
- Side effects (watchers, event listeners) are cleaned up with `onUnmounted`

---

## Stores (Pinia)

One store per domain. Stores own server state for their domain — components read from the store, not directly from the service.

```ts
// stores/users.store.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { UserService } from '@/services/user.service'

export const useUsersStore = defineStore('users', () => {
  const users = ref<User[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  const activeUsers = computed(() => users.value.filter(u => u.is_active))

  async function fetchUsers() {
    loading.value = true
    error.value = null
    try {
      users.value = await UserService.list()
    } catch (e) {
      error.value = 'Failed to load users'
    } finally {
      loading.value = false
    }
  }

  return { users, loading, error, activeUsers, fetchUsers }
})
```

Rules:

- Always use the setup syntax (function body), not options syntax
- Always expose `loading` and `error` state alongside data
- Never call services directly from a component — go through the store
- Stores do not contain UI state (modal open/closed, active tab) — keep that local with `ref`

---

## Services

Services are plain async functions that call the API. No Vue reactivity, no store imports.

```ts
// services/user.service.ts
import { apiClient } from '@/lib/apiClient'
import type { User, UserCreatePayload } from '@/types/user'

export const UserService = {
  list(): Promise<User[]> {
    return apiClient.get('/api/v1/users/')
  },
  create(payload: UserCreatePayload): Promise<User> {
    return apiClient.post('/api/v1/users/', payload)
  },
  deactivate(id: number): Promise<void> {
    return apiClient.post(`/api/v1/users/${id}/deactivate/`)
  },
}
```

---

## Performance

### v-for always has a key

```vue
<!-- Good -->
<UserCard v-for="user in users" :key="user.id" :user="user"/>

<!-- Bad: index as key breaks reactivity on reorder/remove -->
<UserCard v-for="(user, i) in users" :key="i" :user="user"/>
```

### v-if and v-for never on the same element

```vue
<!-- Good: filter with computed, or wrap with template -->
<template v-for="user in activeUsers" :key="user.id">
  <UserCard :user="user" />
</template>

<!-- Bad -->
<UserCard v-for="user in users" v-if="user.is_active" :key="user.id" />
```

### Lazy load routes

```ts
// router/index.ts
const routes = [
  {
    path: '/users',
    component: () => import('@/pages/UsersPage.vue'),  // lazy
  },
]
```

### Use shallowRef for large non-reactive objects

```ts
import { shallowRef } from 'vue'

// Large list or external object that Vue doesn't need to deep-watch
const chartData = shallowRef(rawData)
```

### Avoid heavy computation in templates

```vue
<!-- Bad: recalculates on every render -->
<template>
  <span>{{ users.filter(u => u.is_active).length }} active</span>
</template>

<!-- Good: computed caches until dependency changes -->
<script setup lang="ts">
const activeCount = computed(() => users.value.filter(u => u.is_active).length)
</script>
<template>
  <span>{{ activeCount }} active</span>
</template>
```

---

## Template rules

- No logic in templates beyond simple ternaries — move anything complex to a computed
- Use `v-show` when the element toggles frequently, `v-if` when it rarely renders
- Avoid deeply nested templates — extract sub-components instead

---

## TypeScript

- All component props, emits, and store state must be typed
- No `any` — use `unknown` and narrow, or define a proper type
- API response shapes live in `src/types/` and are shared between services and stores

---

## ESLint Rules

A .eslintrc.js file is a JavaScript-based configuration file for ESLint, the popular pluggable JavaScript/TypeScript linter.

It defines rules, environments, parser options, and plugins that control how ESLint analyzes your code for potential errors, style issues, and best practices.

Example:

```js
module.exports = {
  root: true,
  env: {
    node: true,
  },
  extends: [
    'eslint:recommended',
    'plugin:vue/vue3-recommended',
  ],
  parser: 'vue-eslint-parser',
  parserOptions: {
    ecmaVersion: 'latest',
    sourceType: 'module',
    parser: 'espree',
  },
    rules: {
    'no-console': process.env.NODE_ENV === 'production' ? 'warn' : 'off',
    'no-debugger': process.env.NODE_ENV === 'production' ? 'warn' : 'off',
    'max-len': ['error', { code: 120 }],
    'vue/multi-word-component-names': 'off',
    'vue/order-in-components': 'off',
    'vue/attributes-order': 'off',
    'vue/singleline-html-element-content-newline': 'off',
    'vue/max-attributes-per-line': 'off',
    'vue/html-closing-bracket-spacing': ["error", {
      "startTag": "never",
      "endTag": "never",
      "selfClosingTag": "never"
    }],
    'vue/html-closing-bracket-newline': 'off',
    'vue/first-attribute-linebreak': 'off',
    'vue/component-definition-name-casing': 'off',
  },
  overrides: [
    {
      files: [
        '**/__tests__/*.{j,t}s?(x)',
        '**/tests/unit/**/*.spec.{j,t}s?(x)',
      ],
      env: {
        jest: true,
      },
    },
  ],
};
```

### Enabled

#### Custom (`.eslintrc.js`)

| Rule | Config | Description |
|---|---|---|
| `max-len` | `error` max 120 | Max line length of 120 chars |
| `vue/html-closing-bracket-spacing` | `error` — startTag: `never`, endTag: `never`, selfClosingTag: `never` | No space before closing `>` or `/>` in any tag type |

#### From `eslint:recommended`

| Rule | Description |
|---|---|
| `no-unused-vars` | Variables declared but never used |
| `no-undef` | Using variables that are not defined |
| `no-const-assign` | Reassigning a `const` variable |
| `no-dupe-keys` | Duplicate keys in object literals |
| `no-duplicate-case` | Duplicate `case` in `switch` |
| `no-unreachable` | Code after `return`/`throw`/etc. |
| `no-fallthrough` | Missing `break` in `switch` cases |
| `no-redeclare` | Declaring a variable twice |
| `no-sparse-arrays` | Arrays with empty slots `[1,,2]` |
| `use-isnan` | Must use `isNaN()` instead of `=== NaN` |
| `valid-typeof` | Invalid `typeof` string comparisons |

#### From `plugin:vue/vue3-recommended`

| Rule | Description |
|---|---|
| `vue/html-self-closing` | Empty elements must be self-closed `<br/>` |
| `vue/html-indent` | Consistent HTML indentation |
| `vue/html-quotes` | Attribute values must use double quotes |
| `vue/v-slot-style` | Must use `#` shorthand for slots |
| `vue/v-bind-style` | Must use `:` shorthand for bindings |
| `vue/v-on-style` | Must use `@` shorthand for events |
| `vue/mustache-interpolation-spacing` | Spaces inside `{{ }}` |
| `vue/no-multi-spaces` | No extra spaces in template attributes |
| `vue/no-template-shadow` | No variable shadowing in templates |
| `vue/prop-name-casing` | Props must be camelCase |
| `vue/require-default-prop` | Non-required props need a default |
| `vue/require-explicit-emits` | Emitted events must be declared in `emits` |
| `vue/require-prop-types` | Props must define a type |
| `vue/require-v-for-key` | `v-for` must have a `:key` |
| `vue/no-v-html` | Warns on `v-html` (XSS risk) |
| `vue/no-mutating-props` | Cannot directly mutate props |
| `vue/no-unused-components` | Components registered but not used in template |
| `vue/no-unused-vars` | Unused variables in `v-for`/`v-slot` |
| `vue/no-side-effects-in-computed-properties` | No mutations inside computed |
| `vue/valid-v-*` | All `v-if`, `v-for`, `v-model`, etc. must be used correctly |
| `vue/component-tags-order` | Order of `<script>`, `<template>`, `<style>` blocks |
| `object-curly-spacing` | Spacing inside `{ }` |
| `vue/attribute-hyphenation` | Hyphenation for custom component attributes |
| `vue/v-on-event-hyphenation` | Hyphenation for `v-on` event names |

---

### Disabled

| Rule | Description |
|---|---|
| `no-console` | Console statements (off in dev, warn in production) |
| `no-debugger` | Debugger statements (off in dev, warn in production) |
| `vue/multi-word-component-names` | Component names must be multi-word |
| `vue/order-in-components` | Enforces a specific order of component options |
| `vue/attributes-order` | Enforces attribute order in template elements |
| `vue/singleline-html-element-content-newline` | Newline required after content in single-line elements |
| `vue/max-attributes-per-line` | Max number of attributes per line |
| `vue/html-closing-bracket-newline` | Newline before closing `>` |
| `vue/first-attribute-linebreak` | Linebreak style for first attribute |
| `vue/component-definition-name-casing` | Casing for component name in definition |

---

### Project Conventions

| Convention                                                                | Correct | Incorrect |
|---------------------------------------------------------------------------|---|---|
| `v-icon` must use the `icon` attribute                                    | `<v-icon icon="mdi-home" />` | `<v-icon>mdi-home</v-icon>` |
| `v-btn` icons must use `prepend-icon`, `append-icon`, `loader` attributes | `<v-btn prepend-icon="mdi-plus">Save</v-btn>` | `<v-btn><v-icon>mdi-plus</v-icon>Save</v-btn>` |

---

## Enforcement

**Not enforced**: the kit has no shared ESLint config yet. Until then, the project's ESLint config is the rule; run `/create-rule` to turn these conventions into ESLint rules.

## Related

- [API Design](../backend/api-design.md)
