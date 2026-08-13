import { beforeEach, afterEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { mount } from '@vue/test-utils'
import { createRouter, createWebHistory } from 'vue-router'
import { usePrivateMapsStore } from '@/stores/privateMaps'
import MapTab from '@/views/main/MapTab.vue'

describe('privateMaps store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })

  it('updateMap syncs name and other fields', () => {
    const store = usePrivateMapsStore()
    const created = store.addMap({
      name: '原始名称',
      desc: '备注',
      centerLng: '118.3',
      centerLat: '26.1',
      zoom: '7.5',
      wmsUrl: '',
      wmsLayer: '',
    })

    const updated = store.updateMap(created.id, {
      name: '新名称',
      desc: '新备注',
      centerLng: '106.7',
      centerLat: '26.6',
      zoom: '8',
      wmsUrl: 'http://example.com/wms',
      wmsLayer: 'layer:test',
    })

    expect(updated).not.toBeNull()
    expect(store.getMapById(created.id)?.name).toBe('新名称')
    expect(store.getMapById(created.id)?.center).toEqual([106.7, 26.6])
    expect(store.maps[0].name).toBe('新名称')
  })
})

describe('MapTab edit confirm', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })

  afterEach(() => {
    document.body.innerHTML = ''
  })

  it('closes modal and updates list item name on confirm', async () => {
    const router = createRouter({
      history: createWebHistory(),
      routes: [{ path: '/main/map', component: { template: '<div />' } }],
    })
    await router.push('/main/map')

    const store = usePrivateMapsStore()
    const created = store.addMap({
      name: '测试地图',
      desc: '',
      centerLng: '118.3',
      centerLat: '26.1',
      zoom: '7.5',
      wmsUrl: '',
      wmsLayer: '',
    })

    const wrapper = mount(MapTab, {
      global: {
        plugins: [router],
      },
    })

    await wrapper.find('[aria-label="修改"]').trigger('click')
    await wrapper.vm.$nextTick()
    expect(document.body.textContent).toContain('修改私有专题地图')

    const nameInput = document.body.querySelector('input[placeholder="例如：实验田土壤图"]')
    expect(nameInput).toBeTruthy()
    nameInput.value = '修改后的名称'
    nameInput.dispatchEvent(new Event('input', { bubbles: true }))
    await wrapper.vm.$nextTick()

    const confirmBtn = document.body.querySelector('.btn-confirm')
    expect(confirmBtn).toBeTruthy()
    confirmBtn.click()
    await wrapper.vm.$nextTick()

    expect(document.body.textContent).not.toContain('修改私有专题地图')
    expect(store.getMapById(created.id)?.name).toBe('修改后的名称')
    expect(wrapper.text()).toContain('修改后的名称')
    expect(wrapper.text()).not.toContain('测试地图')
  })
})
