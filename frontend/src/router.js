import { createRouter, createWebHistory } from 'vue-router'
import TimeClock from './pages/TimeClock.vue'
import Clients from './pages/Clients.vue'
import Jobs from './pages/Jobs.vue'
import Sheets from './pages/Sheets.vue'
import Login from './pages/Login.vue'
import { authState, fetchCurrentUser } from './utils/auth'

const routes = [
  { path: '/', component: TimeClock },
  { path: '/sheets', component: Sheets },
  { path: '/jobs', component: Jobs },
  { path: '/clients', component: Clients },
  { path: '/login', component: Login, meta: { public: true } },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Every page except /login needs a session. The first navigation asks the
// server (the cookie is httpOnly, so JS can't see it); after that we use the cached state.
router.beforeEach(async (to) => {
  if (!authState.checked) {
    await fetchCurrentUser()
  }

  if (to.meta.public) {
    // already logged in? skip the login page
    return authState.user && to.path === '/login' ? '/' : true
  }

  if (!authState.user) {
    return { path: '/login', query: to.fullPath !== '/' ? { redirect: to.fullPath } : {} }
  }

  return true
})

export default router
