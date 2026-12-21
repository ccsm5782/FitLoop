import { createRouter, createWebHistory } from 'vue-router'

import HomeView from '@/views/HomeView.vue'
import LoginView from '@/views/LoginView.vue'
import SignupView from '@/views/SignupView.vue'
import OnboardingView from '@/views/OnboardingView.vue'
import ExerciseListView from '@/views/ExerciseListView.vue'
import ExerciseDetailView from '@/views/ExerciseDetailView.vue'


const routes = [
  { path: '/onboarding', name: 'onboarding', component: OnboardingView, meta: { requiresAuth: true } },
  { path: '/exercises', name: 'exercise-list', component: ExerciseListView, meta: { requiresAuth: true } },
  { path: '/exercises/:id', name: 'exercise-detail', component: ExerciseDetailView, meta: { requiresAuth: true } },
  {
    path: '/',
    name: 'home',
    component: HomeView,
    meta: {
      requiresAuth: true,
    },
  },
  {
    path: '/login',
    name: 'login',
    component: LoginView,
    meta: {
      guestOnly: true,
    },
  },
  {
    path: '/signup',
    name: 'signup',
    component: SignupView,
    meta: {
      guestOnly: true,
    },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const hasToken = Boolean(
    localStorage.getItem('accessToken'),
  )

  if (to.meta.requiresAuth && !hasToken) {
    return {
      name: 'login',
      query: {
        redirect: to.fullPath,
      },
    }
  }

  if (to.meta.guestOnly && hasToken) {
    return {
      name: 'home',
    }
  }

  return true
})

export default router
