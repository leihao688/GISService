<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { PERMISSION_LIST, useDataPermission } from '@/composables/useDataPermission'
import PageBackHeader from '@/components/PageBackHeader.vue'
import '@/assets/profile-pages.css'

const router = useRouter()
const toast = ref('')

function showToast(msg) {
  toast.value = msg
  setTimeout(() => {
    toast.value = ''
  }, 2000)
}

const { settingsStore, togglePermission } = useDataPermission(showToast)

function openSystemSettings() {
  router.push('/main/profile/system-permissions')
}
</script>

<template>
  <div class="profile-sub-page">
    <PageBackHeader title="数据权限" fallback="/main/profile" />

    <div class="profile-sub-body">
      <section class="perm-banner">
        <p>管理应用访问您设备数据的方式。关闭权限可能影响部分功能正常使用。</p>
      </section>

      <div class="profile-group">
        <h3 class="profile-group-title">应用权限</h3>
        <div
          v-for="item in PERMISSION_LIST"
          :key="item.id"
          class="profile-cell no-click perm-cell"
        >
          <span class="profile-cell-label">
            {{ item.label }}
            <span class="profile-cell-desc">{{ item.desc }}</span>
          </span>
          <span
            class="profile-toggle"
            :class="{ on: settingsStore.dataPermissions[item.id] }"
            @click="togglePermission(item.id)"
          >
            <span class="profile-toggle-thumb"></span>
          </span>
        </div>
      </div>

      <div class="profile-group">
        <h3 class="profile-group-title">数据说明</h3>
        <div class="profile-cell no-click">
          <span class="profile-cell-label">
            账号与资料
            <span class="profile-cell-desc">昵称、头像等保存在本机 localStorage，不会上传至第三方服务器</span>
          </span>
        </div>
        <div class="profile-cell no-click">
          <span class="profile-cell-label">
            地图与采样数据
            <span class="profile-cell-desc">地图瓦片来自 OpenStreetMap / GeoServer；采样数据默认仅存于本地</span>
          </span>
        </div>
        <div class="profile-cell" @click="openSystemSettings">
          <span class="profile-cell-label">系统权限管理</span>
          <span class="profile-cell-arrow">›</span>
        </div>
      </div>

      <p class="profile-tip">
        依据《个人信息保护法》，您可随时在此关闭非必要权限。关闭位置权限后，「我的定位」功能将不可用。
      </p>
    </div>

    <Teleport to="body">
      <div v-if="toast" class="perm-toast">{{ toast }}</div>
    </Teleport>
  </div>
</template>

<style scoped>
.perm-banner {
  margin: 12px 16px 0;
  padding: 14px 16px;
  background: color-mix(in srgb, var(--theme-primary) 10%, var(--card-bg));
  border-radius: 10px;
  border: 1px solid color-mix(in srgb, var(--theme-primary) 25%, transparent);
}

.perm-banner p {
  margin: 0;
  font-size: 13px;
  color: var(--text-primary);
  line-height: 1.5;
}

.perm-cell {
  align-items: flex-start;
}

.perm-toast {
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: rgba(0, 0, 0, 0.75);
  color: #fff;
  padding: 12px 24px;
  border-radius: 8px;
  font-size: 14px;
  z-index: 1100;
}
</style>
