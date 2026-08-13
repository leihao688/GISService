import { createRouter, createWebHistory } from 'vue-router'
import AuthView from '../views/AuthView.vue'
import MainLayout from '../layouts/MainLayout.vue'
import { useUserStore } from '@/stores/user'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'auth',
      component: AuthView,
    },
    {
      path: '/main',
      component: MainLayout,
      redirect: '/main/home',
      children: [
        {
          path: 'home',
          name: 'home',
          component: () => import('../views/main/HomeTab.vue'),
        },
        {
          path: 'map',
          name: 'map',
          component: () => import('../views/main/MapTab.vue'),
        },
        {
          path: 'collect',
          name: 'collect',
          component: () => import('../views/main/CollectTab.vue'),
        },
        {
          path: 'data',
          name: 'data',
          component: () => import('../views/main/DataTab.vue'),
        },
        {
          path: 'profile',
          name: 'profile',
          component: () => import('../views/main/ProfileTab.vue'),
        },
      ],
    },
    {
      path: '/main/profile/edit',
      name: 'profile-edit',
      component: () => import('../views/main/ProfileEditView.vue'),
    },
    {
      path: '/main/profile/service',
      name: 'profile-service',
      component: () => import('../views/main/CustomerServiceView.vue'),
    },
    {
      path: '/main/profile/offline-map',
      name: 'profile-offline-map',
      component: () => import('../views/main/OfflineMapView.vue'),
    },
    {
      path: '/main/profile/permissions',
      name: 'profile-permissions',
      component: () => import('../views/main/DataPermissionView.vue'),
    },
    {
      path: '/main/profile/system-permissions',
      name: 'profile-system-permissions',
      component: () => import('../views/main/SystemPermissionView.vue'),
    },
    {
      path: '/main/profile/settings',
      name: 'profile-settings',
      component: () => import('../views/main/SettingsView.vue'),
    },
    {
      path: '/main/profile/map-library',
      name: 'profile-map-library',
      component: () => import('../views/main/MapLibraryView.vue'),
    },
    {
      path: '/main/profile/analysis',
      name: 'profile-analysis',
      component: () => import('../views/main/DataAnalysisView.vue'),
    },
    {
      path: '/main/profile/samples',
      name: 'profile-samples',
      component: () => import('../views/main/SampleRecordsView.vue'),
    },
    {
      path: '/main/profile/knowledge',
      name: 'profile-knowledge',
      component: () => import('../views/main/KnowledgeBaseView.vue'),
    },
    {
      path: '/main/profile/community',
      name: 'profile-community',
      component: () => import('../views/main/CommunityView.vue'),
    },
    {
      path: '/main/profile/export',
      name: 'profile-export',
      component: () => import('../views/main/DataExportView.vue'),
    },
    {
      path: '/main/profile/monitor',
      name: 'profile-monitor',
      component: () => import('../views/main/MonitorView.vue'),
    },
    {
      path: '/main/map/custom/:id',
      name: 'map-custom',
      component: () => import('../views/main/CustomMapPage.vue'),
    },
    {
      path: '/main/map/:province',
      name: 'map-province',
      component: () => import('../views/main/ProvinceMapPage.vue'),
    },
    {
      path: '/main/home/news/:id',
      name: 'news-detail',
      component: () => import('../views/main/NewsDetailView.vue'),
    },
    {
      path: '/main/web',
      name: 'web-view',
      component: () => import('../views/main/WebViewPage.vue'),
    },
  ],
})

export default router

// 全局守卫：需登录页面校验 token；首次进入拉取用户信息
let infoFetched = false
router.beforeEach(async (to) => {
  const userStore = useUserStore()

  // 访问登录页：已登录则跳首页
  if (to.path === '/') {
    if (userStore.token) {
      return { path: '/main/home' }
    }
    return true
  }

  // 访问需登录页面
  if (to.path.startsWith('/main')) {
    if (!userStore.token) {
      return { path: '/' }
    }
    // 首次进入且还没拉取过用户信息，则拉取一次（带 5s 超时，避免后端挂掉时永久 pending）
    if (!infoFetched) {
      infoFetched = true
      try {
        await Promise.race([
          userStore.fetchUserInfo(),
          new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), 5000)),
        ])
      } catch {
        // 失败仍放行，页面能正常显示
        infoFetched = false
      }
    }
  }

  return true
})
