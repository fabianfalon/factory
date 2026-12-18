# Vue Router Guards

## Convention

Route protection is declared in route `meta` fields. A single global `beforeEach` guard reads that meta and decides whether to allow, redirect, or block navigation. The auth store is the source of truth for authentication state.

## Why

A single guard centralizes all auth logic. Routes are declarative — their requirements are visible without reading component code. Adding new protection rules (roles, permissions, subscriptions) means adding a field to `meta` and one condition in the guard, not modifying every protected component.

## Structure

```
src/
├── router/
│   └── index.ts       # Routes + global guard
├── stores/
│   └── auth.store.ts  # Auth state, initialize(), login(), logout()
└── pages/
    ├── LoginPage.vue
    └── ForbiddenPage.vue
```

## Route meta fields

| Field | Type | Description |
|---|---|---|
| `requiresAuth` | `boolean` | Route requires an authenticated user |
| `roles` | `string[]` | User must have one of these roles |
| `public` | `boolean` | Explicitly public (no auth required) |

Declare types for meta to get TypeScript autocomplete:

```ts
// router/index.ts
import 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    roles?: string[]
    public?: boolean
  }
}
```

## Good example

```ts
// router/index.ts
import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth.store'

const routes = [
  {
    path: '/login',
    component: () => import('@/pages/LoginPage.vue'),
    meta: { public: true },
  },
  {
    path: '/dashboard',
    component: () => import('@/pages/DashboardPage.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/admin',
    component: () => import('@/pages/AdminPage.vue'),
    meta: { requiresAuth: true, roles: ['admin'] },
  },
  {
    path: '/403',
    component: () => import('@/pages/ForbiddenPage.vue'),
    meta: { public: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const authStore = useAuthStore()

  // Rehydrate auth state on first navigation (page refresh)
  if (!authStore.isInitialized) {
    await authStore.initialize()
  }

  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }

  if (to.meta.roles && !to.meta.roles.some(r => authStore.user?.roles.includes(r))) {
    return { path: '/403' }
  }
})

export default router
```

```ts
// stores/auth.store.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { AuthService } from '@/services/auth.service'
import type { User } from '@/types/user'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const isInitialized = ref(false)

  const isAuthenticated = computed(() => user.value !== null)

  async function initialize() {
    try {
      user.value = await AuthService.me()
    } catch {
      user.value = null
    } finally {
      isInitialized.value = true
    }
  }

  async function login(email: string, password: string) {
    user.value = await AuthService.login(email, password)
  }

  function logout() {
    user.value = null
    AuthService.logout()
  }

  return { user, isInitialized, isAuthenticated, initialize, login, logout }
})
```

## Bad example

```vue
<!-- Auth check inside the component — never do this -->
<script setup lang="ts">
import { useAuthStore } from '@/stores/auth.store'
import { useRouter } from 'vue-router'

const authStore = useAuthStore()
const router = useRouter()

// Guard logic scattered across components
if (!authStore.isAuthenticated) {
  router.push('/login')
}
</script>
```

```ts
// Per-route beforeEnter repeated on every route — avoid this
{
  path: '/dashboard',
  component: DashboardPage,
  beforeEnter: (to, from, next) => {
    if (!isAuthenticated()) next('/login')
    else next()
  },
},
{
  path: '/profile',
  component: ProfilePage,
  beforeEnter: (to, from, next) => {
    if (!isAuthenticated()) next('/login')  // duplicated logic
    else next()
  },
},
```

## After login redirect

Use the `redirect` query param set by the guard to send the user back where they were:

```ts
// pages/LoginPage.vue
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

async function handleLogin(email: string, password: string) {
  await authStore.login(email, password)
  const redirect = route.query.redirect as string | undefined
  router.push(redirect ?? '/dashboard')
}
```

## Real-world example

Adding a `billing` section accessible only to `admin` and `finance` roles:

```ts
{
  path: '/billing',
  component: () => import('@/pages/BillingPage.vue'),
  meta: { requiresAuth: true, roles: ['admin', 'finance'] },
}
```

No changes to the guard or any component. The route declaration is self-documenting.

## Enforcement

**Not enforced**: the kit has no shared ESLint config yet. Until then, the project's ESLint config is the rule; run `/create-rule` to turn these conventions into ESLint rules.

## Related

- [Vue Best Practices](./vue-best-practices.md)
