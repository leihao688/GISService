package org.example.gisservice.service;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.GeoLayerGroup;
import org.example.gisservice.util.SldLegendParser;
import org.example.gisservice.vo.LegendItem;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 从 GeoServer REST API 同步图层组
 * 流程：
 *   1. GET /geoserver/rest/layers.json → 拿到所有 layer 的 workspace + name
 *   2. 对每个 layer 拉 SLD（先看是否有 default style，有就下载 .sld 文件）
 *   3. 解析 SLD 拿图例，组装成 GeoLayerGroup 入库
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class GeoserverSyncService {

    private final GeoLayerGroupInsertService insertService;
    private final RestTemplate restTemplate = new RestTemplate();

    @Value("${geoserver.url}")
    private String geoserverUrl;

    // 排除内置/系统图层
    private static final List<String> EXCLUDE_LAYERS = List.of("sf", "states", "tasmania");

    /**
     * 从 GeoServer 拉所有 layer + SLD 写入数据库
     * @param overwrite 是否覆盖已有（按 code = workspace:layerName 匹配）
     */
    public Result<SyncResult> syncFromGeoserver(boolean overwrite) {
        SyncResult result = new SyncResult();
        try {
            // 1. 拉取所有 layers
            String url = geoserverUrl + "/rest/layers.json";
            log.info("拉取 GeoServer 图层列表: {}", url);
            @SuppressWarnings("unchecked")
            Map<String, Object> body = restTemplate.getForObject(url, Map.class);
            if (body == null) {
                return Result.error("无法连接 GeoServer：" + url);
            }

            @SuppressWarnings("unchecked")
            Map<String, Object> layersMap = (Map<String, Object>) body.get("layers");
            if (layersMap == null) return Result.error("GeoServer 返回结构异常：缺少 layers 字段");
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> layerList = (List<Map<String, Object>>) layersMap.get("layer");
            if (layerList == null) return Result.error("GeoServer 返回结构异常：缺少 layer 数组");

            log.info("GeoServer 共有 {} 个 layer", layerList.size());

            for (Map<String, Object> layer : layerList) {
                String fullName = (String) layer.get("name");  // 格式：workspace:layerName
                String href = (String) layer.get("href");
                if (fullName == null || !fullName.contains(":")) continue;
                String workspace = fullName.substring(0, fullName.indexOf(':'));
                String layerName = fullName.substring(fullName.indexOf(':') + 1);

                if (EXCLUDE_LAYERS.contains(layerName)) continue;

                // 2. 拉取 layer 详情拿 default style
                String defaultStyle = null;
                try {
                    String layerDetailUrl = geoserverUrl + "/rest/layers/" + fullName + ".json";
                    @SuppressWarnings("unchecked")
                    Map<String, Object> detail = restTemplate.getForObject(layerDetailUrl, Map.class);
                    if (detail != null) {
                        @SuppressWarnings("unchecked")
                        Map<String, Object> layerInfo = (Map<String, Object>) detail.get("layer");
                        if (layerInfo != null) {
                            @SuppressWarnings("unchecked")
                            Map<String, Object> defaultStyleObj = (Map<String, Object>) layerInfo.get("defaultStyle");
                            if (defaultStyleObj != null) {
                                defaultStyle = (String) defaultStyleObj.get("name");
                            }
                        }
                    }
                } catch (Exception e) {
                    log.warn("拉取 layer 详情失败: {}, {}", fullName, e.getMessage());
                }

                // 3. 拉 SLD 内容
                String sldContent = null;
                if (defaultStyle != null) {
                    try {
                        String sldUrl = geoserverUrl + "/rest/workspaces/" + workspace
                                + "/styles/" + defaultStyle + ".sld";
                        sldContent = restTemplate.getForObject(sldUrl, String.class);
                    } catch (Exception e) {
                        log.warn("拉取 SLD 失败: {}/{}, {}", workspace, defaultStyle, e.getMessage());
                    }
                }

                // 4. 解析图例
                List<LegendItem> legend = sldContent != null ? SldLegendParser.parse(sldContent) : new ArrayList<>();

                // 5. 入库
                GeoLayerGroup entity = new GeoLayerGroup();
                entity.setCode(workspace + "_" + layerName);
                entity.setName(extractTitle(sldContent, layerName));
                entity.setColor("#2d8a45");
                entity.setWorkspace(workspace);
                entity.setLayerName(layerName);
                entity.setSldContent(sldContent);
                entity.setCenterLng(java.math.BigDecimal.valueOf(118.19));
                entity.setCenterLat(java.math.BigDecimal.valueOf(26.07));
                entity.setZoom(8);
                entity.setSortOrder(result.success + 100);
                entity.setIsActive(1);
                entity.setDescription("从 GeoServer 同步：" + fullName);

                try {
                    insertService.upsert(entity, overwrite);
                    result.success++;
                } catch (Exception e) {
                    log.error("保存失败: {}", fullName, e);
                    result.failed++;
                    result.errors.add(fullName + ": " + e.getMessage());
                }
            }
            result.total = layerList.size();
            return Result.success(result);
        } catch (Exception e) {
            log.error("同步 GeoServer 失败", e);
            return Result.error("同步失败：" + e.getMessage());
        }
    }

    /** 从 SLD 中提取 Title 作为显示名 */
    private String extractTitle(String sld, String fallback) {
        if (sld == null) return fallback;
        Matcher m = Pattern.compile("<Title>([^<]+)</Title>").matcher(sld);
        if (m.find()) return m.group(1).trim();
        return fallback;
    }

    /** 同步结果 */
    public static class SyncResult {
        public int total;
        public int success;
        public int failed;
        public List<String> errors = new ArrayList<>();
    }
}
