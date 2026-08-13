import { DEFAULT_DATA_PERMISSIONS, useSettingsStore } from '@/stores/settings'

export const PERMISSION_LIST = [
  {
    id: 'location',
    label: '位置信息',
    desc: '用于定位当前坐标、推荐最近省份地图及采样点标注',
  },
  {
    id: 'camera',
    label: '相机',
    desc: '用于现场采样拍照、头像上传与资料记录',
  },
  {
    id: 'storage',
    label: '本地存储',
    desc: '保存账号信息、离线地图包与采样草稿数据',
  },
  {
    id: 'notification',
    label: '消息通知',
    desc: '接收采样提醒、数据同步与系统公告推送',
  },
]

export function useDataPermission(onToast) {
  const settingsStore = useSettingsStore()

  function notify(msg) {
    onToast?.(msg)
  }

  function togglePermission(id) {
    const next = !settingsStore.dataPermissions[id]

    if (id === 'location' && next) {
      if (!navigator.geolocation) {
        notify('当前浏览器不支持定位')
        return
      }
      navigator.geolocation.getCurrentPosition(
        () => {
          settingsStore.setDataPermission(id, true)
          notify('位置权限已开启')
        },
        () => {
          settingsStore.setDataPermission(id, false)
          notify('请在浏览器中允许位置访问')
        },
        { timeout: 8000 },
      )
      return
    }

    if (id === 'camera' && next) {
      if (!navigator.mediaDevices?.getUserMedia) {
        settingsStore.setDataPermission(id, true)
        notify('相机权限已开启（应用内）')
        return
      }
      navigator.mediaDevices.getUserMedia({ video: true })
        .then((stream) => {
          stream.getTracks().forEach((t) => t.stop())
          settingsStore.setDataPermission(id, true)
          notify('相机权限已开启')
        })
        .catch(() => {
          settingsStore.setDataPermission(id, false)
          notify('请在浏览器中允许相机访问')
        })
      return
    }

    if (id === 'notification' && next) {
      if (!('Notification' in window)) {
        settingsStore.setDataPermission(id, true)
        notify('消息通知已开启（应用内）')
        return
      }
      Notification.requestPermission().then((result) => {
        settingsStore.setDataPermission(id, result === 'granted')
        notify(result === 'granted' ? '消息通知已开启' : '请在浏览器中允许通知')
      })
      return
    }

    settingsStore.setDataPermission(id, next)
    notify(next ? '权限已开启' : '权限已关闭')
  }

  return {
    settingsStore,
    togglePermission,
  }
}
