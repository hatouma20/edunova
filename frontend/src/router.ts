import { createRouter, type RouterHistory } from 'vue-router'
import PublicLayout from './layouts/PublicLayout.vue'

// Chaque portail (élève, enseignant, parent, admin) aura sa propre route parente avec son layout.
export function createAppRouter(history: RouterHistory) {
  return createRouter({
    history,
    routes: [
      {
        path: '/',
        component: PublicLayout,
        children: [
          { path: '', component: () => import('./features/home/HomeView.vue') },
          { path: ':path(.*)*', component: () => import('./features/home/NotFoundView.vue') },
        ],
      },
    ],
  })
}
