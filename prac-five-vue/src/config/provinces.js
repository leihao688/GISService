export const PROVINCES = {
  fujian: {
    name: '福建',
    center: [118.3, 26.1],
    zoom: 7.5,
    // [minLon, minLat, maxLon, maxLat] EPSG:4326，fit 至全省范围
    extent: [115.8, 23.55, 120.35, 28.35],
    wms: {
      url: 'http://localhost:8080/geoserver/fafuLJK/wms',
      layers: 'fafuLJK:xianquFour',
      version: '1.1.0',
    },
  },
}

export const PROVINCE_LIST = [
  { key: 'fujian', name: '福建' },
]

export function getProvinceConfig(key) {
  return PROVINCES[key] ?? null
}
