package org.example.gisservice.util;

import org.example.gisservice.vo.LegendItem;

import java.util.Collections;
import java.util.List;
import java.util.Map;

/**
 * 内置默认图例：与原前端硬编码一致。SLD 解析失败/未上传 SLD 时回退使用。
 * 如需新增专题图，在这里添加条目即可。
 */
public final class DefaultLegends {

    private DefaultLegends() {}

    private static final Map<String, List<LegendItem>> MAP = Map.of(
        "soil_type", List.of(
            new LegendItem("#75d75d", "潮砂田", "潮砂田"),
            new LegendItem("#b3cc7a", "耕作砂泥土", "耕作砂泥土"),
            new LegendItem("#e8798f", "红泥砂土", "红泥砂土"),
            new LegendItem("#a68ae6", "红泥土", "红泥土"),
            new LegendItem("#e61eaa", "黄泥砂田", "黄泥砂田"),
            new LegendItem("#d9ba3e", "黄泥田", "黄泥田"),
            new LegendItem("#7ae99b", "灰泥田", "灰泥田"),
            new LegendItem("#35a4d3", "灰砂泥田", "灰砂泥田"),
            new LegendItem("#8399f0", "冷烂田", "冷烂田"),
            new LegendItem("#cf8261", "青泥田", "青泥田"),
            new LegendItem("#6accb8", "乌泥田", "乌泥田"),
            new LegendItem("#bb2ede", "其他", "其他")
        ),
        "rain", List.of(
            new LegendItem("#30123b", "1608 - 1610 mm", "1608 - 1610 mm"),
            new LegendItem("#28bceb", "1610 - 1615 mm", "1610 - 1615 mm"),
            new LegendItem("#a4fc3c", "1615 - 1620 mm", "1615 - 1620 mm"),
            new LegendItem("#fb7e21", "1620 - 1625 mm", "1620 - 1625 mm"),
            new LegendItem("#7a0403", "1625 - 1628.5 mm", "1625 - 1628.5 mm")
        ),
        "slope", List.of(
            new LegendItem("#fff5f0", "平缓坡", "0°-5°"),
            new LegendItem("#fcbea5", "缓坡",   "5°-10°"),
            new LegendItem("#fb7050", "较斜坡", "10°-15°"),
            new LegendItem("#d32020", "斜坡",   "15°-20°"),
            new LegendItem("#67000d", "陡坡",   "20°-24.4°")
        ),
        "organic", List.of(
            new LegendItem("#0b0405", "28.9 - 29.9 g/kg", "28.9 - 29.9 g/kg"),
            new LegendItem("#342446", "29.9 - 30.9 g/kg", "29.9 - 30.9 g/kg"),
            new LegendItem("#40498e", "30.9 - 31.9 g/kg", "30.9 - 31.9 g/kg"),
            new LegendItem("#357ba3", "31.9 - 32.9 g/kg", "31.9 - 32.9 g/kg"),
            new LegendItem("#39abac", "32.9 - 33.9 g/kg", "32.9 - 33.9 g/kg"),
            new LegendItem("#7ad6ae", "33.9 - 34.9 g/kg", "33.9 - 34.9 g/kg"),
            new LegendItem("#def5e5", "34.9 - 35.9 g/kg", "34.9 - 35.9 g/kg")
        ),
        "acid", List.of(
            new LegendItem("#DC143C", "强酸性",   "<4.5"),
            new LegendItem("#FF6347", "酸性",     "4.5-5.5"),
            new LegendItem("#FFD700", "弱酸性",   "5.5-6.5"),
            new LegendItem("#87CEEB", "中性",     "6.5-7.5"),
            new LegendItem("#4169E1", "碱性",     ">7.5")
        )
    );

    public static List<LegendItem> get(String code) {
        if (code == null) return Collections.emptyList();
        return MAP.getOrDefault(code, Collections.emptyList());
    }
}
