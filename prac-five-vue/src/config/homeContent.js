import coverOpenLayers from '@/assets/recommend/openlayers.svg'
import coverOsm from '@/assets/recommend/osm.svg'
import coverIssas from '@/assets/recommend/issas.svg'
import coverGeodata from '@/assets/recommend/geodata.svg'

export const BANNERS = [
  {
    id: 1,
    title: '数字土壤 WebGIS 平台上线',
    desc: '开源地理信息服务，助力土壤科学研究',
    tag: '公告',
    color: '#2d8a45',
  },
  {
    id: 2,
    title: '2026 春季土壤采样行动',
    desc: '全国多地同步开展标准化外业调查',
    tag: '活动',
    color: '#1e88e5',
  },
]

export const NEWS_LIST = [
  {
    id: 'n1',
    title: '农业农村部发布最新土壤普查技术规范',
    summary: '规范明确了第三次全国土壤普查外业调查与采样技术要求，对 WebGIS 平台数据标准化具有指导意义。',
    source: '土壤资讯',
    date: '2026-06-18',
    tag: '政策',
    content: `第三次全国土壤普查是查明我国土壤类型及分布规律、评价土壤资源及质量的重要基础性工作。

本次发布的技术规范对外业调查流程、采样点位布设、样品采集与保存等环节提出了明确要求。数字土壤 WebGIS 平台将依据该规范优化采样模块，支持标准化字段录入与空间定位。

研究人员可通过权威网站了解最新政策文件与普查进展。`,
    link: { label: '访问农业农村部官网', url: 'https://www.moa.gov.cn/' },
  },
  {
    id: 'n2',
    title: '红壤酸化治理研究取得阶段性成果',
    summary: '科研团队开展 lime 改良试验，土壤 pH 值平均提升 0.8 个单位，作物产量显著增加。',
    source: '土壤科研',
    date: '2026-06-15',
    tag: '科研',
    content: `红壤酸化是制约我国南方农业生产的重要问题。近期，多家科研机构联合开展 lime 改良示范试验。

试验表明，合理施用石灰后，耕层 pH 值明显提升，水稻、茶叶等作物长势改善。联合国粮农组织土壤门户提供了全球土壤分类与改良的权威参考资料。`,
    link: { label: '访问 FAO 土壤门户', url: 'https://www.fao.org/soils-portal/en/' },
  },
  {
    id: 'n3',
    title: '遥感影像助力耕地质量监测',
    summary: '利用多光谱遥感数据，实现对耕地有机质含量的空间反演与动态监测。',
    source: '遥感动态',
    date: '2026-06-10',
    tag: '技术',
    content: `多源遥感影像是现代耕地质量监测的重要手段。研究团队基于卫星与航空遥感数据，构建了有机质含量反演模型。

《遥感学报》是国内遥感领域权威学术期刊，刊登遥感理论、方法与应用等方面最新研究成果，对土壤遥感监测具有重要参考价值。`,
    link: { label: '访问遥感学报官网', url: 'https://www.ygxb.ac.cn/' },
  },
  {
    id: 'n4',
    title: '智慧土壤大数据中心持续推进建设',
    summary: '整合土壤样品、环境背景与土地利用数据，打造「一图统览」智慧管理平台。',
    source: '行业动态',
    date: '2026-06-05',
    tag: '动态',
    content: `智慧土壤大数据中心建设旨在推动历史土壤数据数字化迁移与标准化治理，实现跨部门数据共享与可视化分析。

国际土壤参考信息中心（ISRIC）维护着全球土壤数据库与地图资源，为土壤信息系统建设提供了重要参考。`,
    link: { label: '访问 ISRIC 官网', url: 'https://www.isric.org/' },
  },
]

export const RECOMMEND_LIST = [
  {
    id: 'r1',
    title: 'OpenLayers 官方文档',
    desc: 'Web 地图开发框架，本平台的地图引擎',
    tag: '文档',
    url: 'https://openlayers.org/',
    cover: coverOpenLayers,
  },
  {
    id: 'r2',
    title: 'OpenStreetMap',
    desc: '开源街道地图，本平台底图数据来源',
    tag: '地图',
    url: 'https://www.openstreetmap.org/',
    cover: coverOsm,
  },
  {
    id: 'r3',
    title: '中科院土壤研究所',
    desc: '中国科学院土壤与农业可持续发展研究',
    tag: '科研',
    url: 'https://www.issas.ac.cn/',
    cover: coverIssas,
  },
  {
    id: 'r4',
    title: '地球系统科学数据中心',
    desc: '国家地球科学数据共享服务平台',
    tag: '数据',
    url: 'https://www.geodata.cn/',
    cover: coverGeodata,
  },
]

export function getNewsById(id) {
  return NEWS_LIST.find((item) => item.id === id) ?? null
}

/** 部分官网为桌面宽版布局，内嵌时需缩放适配移动端 */
export function getWebViewConfig(url) {
  try {
    const host = new URL(url).hostname
    if (
      host.includes('fao.org')
      || host.includes('moa.gov.cn')
      || host.includes('ygxb.ac.cn')
      || host.includes('issas.ac.cn')
      || host.includes('geodata.cn')
    ) {
      return { baseWidth: 980 }
    }
  } catch {
    /* ignore invalid url */
  }
  return null
}

export function navigateToWeb(router, url, title = '网页浏览') {
  if (!url) return
  router.push({
    path: '/main/web',
    query: { url, title },
  })
}
