-- ============================================================
-- 数字土壤 WebGIS - 系统公告 & 资讯表
-- 数据库: PostgreSQL (gis_db)
-- ============================================================

-- 1. 系统公告表
DROP TABLE IF EXISTS sys_announcement CASCADE;
CREATE TABLE sys_announcement (
    id              BIGSERIAL PRIMARY KEY,
    title           VARCHAR(200) NOT NULL DEFAULT '',
    description     TEXT         NOT NULL DEFAULT '',
    tag             VARCHAR(50)  NOT NULL DEFAULT '公告',
    color           VARCHAR(20)  NOT NULL DEFAULT '#2d8a45',
    sort_order      INT          NOT NULL DEFAULT 0,
    status          SMALLINT     NOT NULL DEFAULT 1,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE sys_announcement IS '系统公告表（首页轮播）';
COMMENT ON COLUMN sys_announcement.id IS '主键ID';
COMMENT ON COLUMN sys_announcement.title IS '标题';
COMMENT ON COLUMN sys_announcement.description IS '描述/副标题';
COMMENT ON COLUMN sys_announcement.tag IS '标签(公告/活动等)';
COMMENT ON COLUMN sys_announcement.color IS '背景色';
COMMENT ON COLUMN sys_announcement.sort_order IS '排序号';
COMMENT ON COLUMN sys_announcement.status IS '状态:1启用 0禁用';

-- 2. 系统资讯表
DROP TABLE IF EXISTS sys_news CASCADE;
CREATE TABLE sys_news (
    id              BIGSERIAL PRIMARY KEY,
    title           VARCHAR(200) NOT NULL DEFAULT '',
    summary         TEXT         NOT NULL DEFAULT '',
    content         TEXT         NOT NULL DEFAULT '',
    tag             VARCHAR(50)  NOT NULL DEFAULT '政策',
    source          VARCHAR(100) NOT NULL DEFAULT '土壤资讯',
    link_label      VARCHAR(100) NOT NULL DEFAULT '',
    link_url        VARCHAR(500) NOT NULL DEFAULT '',
    cover_url       VARCHAR(500) NOT NULL DEFAULT '',
    sort_order      INT          NOT NULL DEFAULT 0,
    status          SMALLINT     NOT NULL DEFAULT 1,
    view_count      INT          NOT NULL DEFAULT 0,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE sys_news IS '系统资讯表（首页相关资讯）';
COMMENT ON COLUMN sys_news.id IS '主键ID';
COMMENT ON COLUMN sys_news.title IS '标题';
COMMENT ON COLUMN sys_news.summary IS '摘要';
COMMENT ON COLUMN sys_news.content IS '正文内容';
COMMENT ON COLUMN sys_news.tag IS '标签(政策/科研/技术/动态)';
COMMENT ON COLUMN sys_news.source IS '来源';
COMMENT ON COLUMN sys_news.link_label IS '外链按钮文字';
COMMENT ON COLUMN sys_news.link_url IS '外链地址';
COMMENT ON COLUMN sys_news.cover_url IS '封面图';
COMMENT ON COLUMN sys_news.sort_order IS '排序号';
COMMENT ON COLUMN sys_news.status IS '状态:1启用 0禁用';
COMMENT ON COLUMN sys_news.view_count IS '浏览次数';

-- 3. 社区讨论表
DROP TABLE IF EXISTS sys_community_post CASCADE;
CREATE TABLE sys_community_post (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT        NOT NULL DEFAULT 0,
    author          VARCHAR(50)   NOT NULL DEFAULT '匿名用户',
    content         TEXT          NOT NULL DEFAULT '',
    likes           INT           NOT NULL DEFAULT 0,
    comments        INT           NOT NULL DEFAULT 0,
    status          SMALLINT      NOT NULL DEFAULT 1,
    created_at      TIMESTAMP     NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP     NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE sys_community_post IS '社区讨论帖子表';
COMMENT ON COLUMN sys_community_post.id IS '主键ID';
COMMENT ON COLUMN sys_community_post.user_id IS '发布用户ID';
COMMENT ON COLUMN sys_community_post.author IS '作者显示名';
COMMENT ON COLUMN sys_community_post.content IS '内容(最多500字)';
COMMENT ON COLUMN sys_community_post.likes IS '点赞数';
COMMENT ON COLUMN sys_community_post.comments IS '回复数';
COMMENT ON COLUMN sys_community_post.status IS '状态:1正常 0已删除';

-- ============================================================
-- 初始数据
-- ============================================================

-- 公告数据
INSERT INTO sys_announcement (title, description, tag, color, sort_order, status) VALUES
('数字土壤 WebGIS 平台上线', '开源地理信息服务，助力土壤科学研究', '公告', '#2d8a45', 1, 1),
('2026 春季土壤采样行动', '全国多地同步开展标准化外业调查', '活动', '#1e88e5', 2, 1);

-- 资讯数据
INSERT INTO sys_news (title, summary, content, tag, source, link_label, link_url, sort_order, status) VALUES
(
    '农业农村部发布最新土壤普查技术规范',
    '规范明确了第三次全国土壤普查外业调查与采样技术要求，对 WebGIS 平台数据标准化具有指导意义。',
    '第三次全国土壤普查是查明我国土壤类型及分布规律、评价土壤资源及质量的重要基础性工作。

本次发布的技术规范对外业调查流程、采样点位布设、样品采集与保存等环节提出了明确要求。数字土壤 WebGIS 平台将依据该规范优化采样模块，支持标准化字段录入与空间定位。

研究人员可通过权威网站了解最新政策文件与普查进展。',
    '政策', '土壤资讯', '访问农业农村部官网', 'https://www.moa.gov.cn/', 1, 1
),
(
    '红壤酸化治理研究取得阶段性成果',
    '科研团队开展 lime 改良试验，土壤 pH 值平均提升 0.8 个单位，作物产量显著增加。',
    '红壤酸化是制约我国南方农业生产的重要问题。近期，多家科研机构联合开展 lime 改良示范试验。

试验表明，合理施用石灰后，耕层 pH 值明显提升，水稻、茶叶等作物长势改善。联合国粮农组织土壤门户提供了全球土壤分类与改良的权威参考资料。',
    '科研', '土壤科研', '访问 FAO 土壤门户', 'https://www.fao.org/soils-portal/en/', 2, 1
),
(
    '遥感影像助力耕地质量监测',
    '利用多光谱遥感数据，实现对耕地有机质含量的空间反演与动态监测。',
    '多源遥感影像是现代耕地质量监测的重要手段。研究团队基于卫星与航空遥感数据，构建了有机质含量反演模型。

《遥感学报》是国内遥感领域权威学术期刊，刊登遥感理论、方法与应用等方面最新研究成果，对土壤遥感监测具有重要参考价值。',
    '技术', '遥感动态', '访问遥感学报官网', 'https://www.ygxb.ac.cn/', 3, 1
),
(
    '智慧土壤大数据中心持续推进建设',
    '整合土壤样品、环境背景与土地利用数据，打造「一图统览」智慧管理平台。',
    '智慧土壤大数据中心建设旨在推动历史土壤数据数字化迁移与标准化治理，实现跨部门数据共享与可视化分析。

国际土壤参考信息中心（ISRIC）维护着全球土壤数据库与地图资源，为土壤信息系统建设提供了重要参考。',
    '动态', '行业动态', '访问 ISRIC 官网', 'https://www.isric.org/', 4, 1
);

-- 社区讨论初始数据
INSERT INTO sys_community_post (user_id, author, content, likes, comments, status) VALUES
(5, '138****5678', '福建红壤区 pH 普遍偏酸，采样时建议同步记录母质类型，便于后续制图分析。', 12, 3, 1),
(5, '159****1024', '离线地图下载后野外定位很稳，就是 WMS 土壤图层仍需联网，希望后续支持离线栅格。', 8, 5, 1),
(5, '186****7788', '第三次土壤普查外业规范已更新，平台采样字段能否增加「土地利用类型」？', 15, 7, 1);
