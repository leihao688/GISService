export const KNOWLEDGE_CATEGORIES = [
  {
    id: 'basic',
    title: '土壤基础',
    articles: [
      {
        id: 'kb_1',
        title: '土壤剖面与层次',
        summary: '了解 A/B/C 层及有机质层的基本概念',
        content: `土壤剖面是土壤垂直方向的切面，通常分为有机层（O）、淋溶层（A）、淀积层（B）和母质层（C）。\n\n在 WebGIS 平台中记录采样深度（如 0-20cm）时，应对应表层或耕层，便于与栅格数据对比分析。`,
      },
      {
        id: 'kb_2',
        title: '常见土壤类型（福建）',
        summary: '红壤、黄壤、水稻土等区域典型类型',
        content: `福建省山地丘陵为主，红壤分布最广，呈酸性；闽西北多黄壤；沿海平原及河谷多水稻土。\n\n采样时应记录土壤类型与土地利用方式，有助于解释 pH、有机质等指标的差异。`,
      },
    ],
  },
  {
    id: 'sampling',
    title: '采样规范',
    articles: [
      {
        id: 'kb_3',
        title: '外业采样点位布设',
        summary: '代表性与可重复性原则',
        content: `采样点应能代表目标区域土壤状况，避免在道路、垃圾堆等特殊位置取样。\n\n每个点位需记录经纬度、海拔、土地利用类型、采样深度及现场照片（如有相机权限）。`,
      },
      {
        id: 'kb_4',
        title: '样品保存与运输',
        summary: '防止污染与水分散失',
        content: `样品装袋后应贴标签，注明点位编号与时间。运输过程中避免阳光直射，尽快送至实验室检测。\n\n平台「采样记录」模块可用于同步点位坐标与现场描述，便于室内数据关联。`,
      },
    ],
  },
  {
    id: 'platform',
    title: '平台指南',
    articles: [
      {
        id: 'kb_5',
        title: '地图库使用说明',
        summary: '公共地图与私有专题图',
        content: `「地图库」汇总公共省份地图与用户自建私有专题图。公共地图提供街道底图与 GeoServer WMS 图层；私有地图可自定义中心点、缩放级别及 WMS 服务地址。`,
      },
      {
        id: 'kb_6',
        title: '数据导出格式',
        summary: 'JSON 与 CSV 导出说明',
        content: `在「数据导出」中可选择采样记录、私有地图清单等数据，导出为 JSON（完整结构）或 CSV（表格分析）。\n\nCSV 可用 Excel 打开，JSON 适合程序二次处理或备份。`,
      },
    ],
  },
]

export function getArticleById(id) {
  for (const category of KNOWLEDGE_CATEGORIES) {
    const article = category.articles.find((item) => item.id === id)
    if (article) {
      return { ...article, category: category.title }
    }
  }
  return null
}
