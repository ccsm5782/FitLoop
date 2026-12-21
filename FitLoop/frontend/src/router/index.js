import { createRouter, createWebHistory } from 'vue-router'

import DashboardView from '@/views/DashboardView.vue'
import LoginView from '@/views/LoginView.vue'
import SignupView from '@/views/SignupView.vue'
import OnboardingView from '@/views/OnboardingView.vue'
import ExerciseListView from '@/views/ExerciseListView.vue'
import ExerciseDetailView from '@/views/ExerciseDetailView.vue'
import PlanView from '@/views/PlanView.vue'
import TodayWorkoutView from '@/views/TodayWorkoutView.vue'
import WorkoutSessionView from '@/views/WorkoutSessionView.vue'
import BodyCompositionListView from '@/views/BodyCompositionListView.vue'
import BodyCompositionUploadView from '@/views/BodyCompositionUploadView.vue'
import BodyCompositionConfirmView from '@/views/BodyCompositionConfirmView.vue'
import CommunityListView from '@/views/CommunityListView.vue'
import CommunityPostFormView from '@/views/CommunityPostFormView.vue'
import CommunityPostDetailView from '@/views/CommunityPostDetailView.vue'


const routes = [
  { path: '/onboarding', name: 'onboarding', component: OnboardingView, meta: { requiresAuth: true } },
  { path: '/exercises', name: 'exercise-list', component: ExerciseListView, meta: { requiresAuth: true } },
  { path: '/exercises/:id', name: 'exercise-detail', component: ExerciseDetailView, meta: { requiresAuth: true } },
  { path: '/plans', name: 'plan', component: PlanView, meta: { requiresAuth: true } },
  { path: '/workout/today', name: 'workout-today', component: TodayWorkoutView, meta: { requiresAuth: true } },
  { path: '/workout/sessions/:id', name: 'workout-session', component: WorkoutSessionView, meta: { requiresAuth: true } },
  { path: '/body-compositions', name: 'body-composition-list', component: BodyCompositionListView, meta: { requiresAuth: true } },
  { path: '/body-compositions/upload', name: 'body-composition-upload', component: BodyCompositionUploadView, meta: { requiresAuth: true } },
  { path: '/body-compositions/confirm', name: 'body-composition-confirm', component: BodyCompositionConfirmView, meta: { requiresAuth: true } },
  { path: '/community', name: 'community', component: CommunityListView, meta: { requiresAuth: true } },
  { path: '/community/new', name: 'community-new', component: CommunityPostFormView, meta: { requiresAuth: true } },
  { path: '/community/:id', name: 'community-detail', component: CommunityPostDetailView, meta: { requiresAuth: true } },
  { path: '/community/:id/edit', name: 'community-edit', component: CommunityPostFormView, meta: { requiresAuth: true } },
  {
    path: '/',
    name: 'home',
    component: DashboardView,
    meta: {
      requiresAuth: true,
    },
  },
  // 명세서의 대시보드 주소. 홈과 같은 화면이다
  { path: '/dashboard', redirect: { name: 'home' } },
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
