package org.example.gisservice.service.impl;

import cn.hutool.core.bean.BeanUtil;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.dto.TrshPartCondition;
import org.example.gisservice.dto.TrshPartQueryDTO;
import org.example.gisservice.entity.TrshPart;
import org.example.gisservice.mapper.TrshPartMapper;
import org.example.gisservice.service.TrshPartService;
import org.example.gisservice.vo.SoilStatVO;
import org.example.gisservice.vo.TrshPartVO;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class TrshPartServiceImp extends ServiceImpl<TrshPartMapper, TrshPart> implements TrshPartService {

    private final TrshPartMapper trshPartMapper;

    @Override
    public Result<Map<String, Object>> queryPage(TrshPartQueryDTO dto) {
        Page<TrshPart> page = new Page<>(dto.getPage(), dto.getSize());

        // 处理动态查询条件：字段映射 + 操作符转换
        if (dto.getConditions() != null) {
            dto.getConditions().forEach(this::normalizeCondition);
        }

        Page<TrshPart> result = trshPartMapper.queryPage(
                page,
                dto.getProvinceName(), dto.getCityName(), dto.getCountyName(),
                dto.getSoilGroup(), dto.getSoilSubgroup(),
                dto.getPhMin(), dto.getPhMax(),
                dto.getOrganicMatterMin(), dto.getOrganicMatterMax(),
                dto.getConditions());

        // 按相同条件统计总面积（f_area 为空时使用 平差面积16/单位面积）
        BigDecimal totalArea = trshPartMapper.sumArea(
                dto.getProvinceName(), dto.getCityName(), dto.getCountyName(),
                dto.getSoilGroup(), dto.getSoilSubgroup(),
                dto.getPhMin(), dto.getPhMax(),
                dto.getOrganicMatterMin(), dto.getOrganicMatterMax(),
                dto.getConditions());

        Page<TrshPartVO> voPage = new Page<>(result.getCurrent(), result.getSize(), result.getTotal());
        List<TrshPartVO> records = result.getRecords().stream()
                .map(e -> {
                    TrshPartVO vo = BeanUtil.copyProperties(e, TrshPartVO.class);
                    // 面积兜底：优先 fArea → 平差面积16 → 单位面积
                    if (vo.getFArea() == null) {
                        if (e.getAdjustedArea2016() != null)
                            vo.setFArea(e.getAdjustedArea2016());
                        else if (e.getUnitArea() != null)
                            vo.setFArea(e.getUnitArea());
                    }
                    return vo;
                })
                .collect(Collectors.toList());
        voPage.setRecords(records);

        Map<String, Object> data = new HashMap<>();
        data.put("page", voPage);
        data.put("totalArea", totalArea);
        return Result.success(data);
    }

    private void normalizeCondition(TrshPartCondition condition) {
        String field = condition.getField();
        String column = CONDITION_COLUMN_MAP.get(field);
        if (column == null) {
            throw new IllegalArgumentException("不支持的查询字段: " + field);
        }
        condition.setColumn(column);

        String op = condition.getOperator();
        String sqlOp = switch (op == null ? "eq" : op) {
            case "eq" -> "=";
            case "ne" -> "!=";
            case "gt" -> ">";
            case "gte" -> ">=";
            case "lt" -> "<";
            case "lte" -> "<=";
            case "like" -> "LIKE";
            default -> "=";
        };
        condition.setSqlOperator(sqlOp);

        boolean isNumeric = NUMERIC_FIELDS.contains(field);
        condition.setNumeric(isNumeric);

        if ("like".equals(op) && condition.getValue() != null) {
            condition.setValue("%" + condition.getValue() + "%");
        }
    }

    private static final java.util.Set<String> NUMERIC_FIELDS = java.util.Set.of(
            "organicMatter", "totalNitrogen", "availablePhosphorus", "availablePotassium",
            "ph2016", "ph2008", "ph1982", "pa2016", "pa2008", "pa1982",
            "slope", "elevation", "annualTemp", "annualPrecipitation", "fArea");

    private static final Map<String, String> CONDITION_COLUMN_MAP = Map.ofEntries(
            Map.entry("provinceName", "\"省名称\""),
            Map.entry("cityName", "\"市名称\""),
            Map.entry("countyName", "\"县名称\""),
            Map.entry("townName", "\"乡名称\""),
            Map.entry("landTypeName", "\"地类名称\""),
            Map.entry("provinceSoilGroup", "\"省土类名称\""),
            Map.entry("provinceSoilSubgroup", "\"省亚类名称\""),
            Map.entry("provinceSoilGenus", "\"省土属名称\""),
            Map.entry("provinceSoilSpecies", "\"省土种名称\""),
            Map.entry("organicMatter", "\"有机质\""),
            Map.entry("totalNitrogen", "\"全氮\""),
            Map.entry("availablePhosphorus", "\"有效磷\""),
            Map.entry("availablePotassium", "\"速效钾\""),
            Map.entry("ph2016", "\"16ph\""),
            Map.entry("ph2008", "\"08ph\""),
            Map.entry("ph1982", "\"82ph\""),
            Map.entry("pa2016", "\"16pa\""),
            Map.entry("pa2008", "\"08pa\""),
            Map.entry("pa1982", "\"82pa\""),
            Map.entry("slope", "\"坡度\""),
            Map.entry("aspect", "\"坡向\""),
            Map.entry("elevation", "\"海拔\""),
            Map.entry("landform", "\"地貌\""),
            Map.entry("annualTemp", "\"年均温\""),
            Map.entry("annualPrecipitation", "\"年降水量\""),
            Map.entry("climateZone", "\"气候带\""),
            Map.entry("irrigation", "\"灌溉条件\""),
            Map.entry("fArea", "\"f_area\""));

    @Override
    public Result<List<SoilStatVO>> statBySoilGroup() {
        return Result.success(trshPartMapper.countBySoilGroup());
    }

    @Override
    public Result<List<SoilStatVO>> statBySoilSubgroup() {
        return Result.success(trshPartMapper.countBySoilSubgroup());
    }

    @Override
    public Result<List<SoilStatVO>> statByLandType() {
        return Result.success(trshPartMapper.countByLandType());
    }

    @Override
    public Result<List<SoilStatVO>> statByProvince() {
        return Result.success(trshPartMapper.countByProvince());
    }

    @Override
    public Result<List<SoilStatVO>> statByCity() {
        return Result.success(trshPartMapper.countByCity());
    }

    @Override
    public Result<List<SoilStatVO>> statPhDistribution() {
        return Result.success(trshPartMapper.statPhDistribution());
    }

    @Override
    public Result<List<SoilStatVO>> statPhFineDistribution() {
        return Result.success(trshPartMapper.statPhFineDistribution());
    }

    @Override
    public Result<List<SoilStatVO>> statOrganicMatterDistribution() {
        return Result.success(trshPartMapper.statOrganicMatterDistribution());
    }

    @Override
    public Result<List<SoilStatVO>> statTotalNitrogenDistribution() {
        return Result.success(trshPartMapper.statTotalNitrogenDistribution());
    }

    @Override
    public Result<List<SoilStatVO>> statNutrientAvg() {
        List<Map<String, Object>> rows = trshPartMapper.dashboard();
        Map<String, Object> m = (rows == null || rows.isEmpty()) ? Map.of() : rows.get(0);
        return Result.success(List.of(
                buildNutrientVO("pH", m.get("avgPh")),
                buildNutrientVO("有机质", m.get("avgOrganicMatter")),
                buildNutrientVO("全氮", m.get("avgTotalNitrogen")),
                buildNutrientVO("有效磷", m.get("avgAvailablePhosphorus")),
                buildNutrientVO("速效钾", m.get("avgAvailablePotassium"))
        ));
    }

    private SoilStatVO buildNutrientVO(String label, Object value) {
        SoilStatVO vo = new SoilStatVO();
        vo.setLabel(label);
        if (value != null) {
            try {
                vo.setValue(new BigDecimal(value.toString()));
            } catch (NumberFormatException ignored) {
            }
        }
        return vo;
    }

    @Override
    public Result<List<SoilStatVO>> statAcidSoil(BigDecimal phThreshold,
            String provinceName, String cityName) {
        if (phThreshold == null)
            phThreshold = new BigDecimal("5.5");
        return Result.success(trshPartMapper.statAcidSoil(phThreshold, provinceName, cityName));
    }

    @Override
    public Result<List<SoilStatVO>> statAcidSoilByAdmin(BigDecimal phThreshold,
            String provinceName, String cityName) {
        if (phThreshold == null)
            phThreshold = new BigDecimal("5.5");
        return Result.success(trshPartMapper.statAcidSoilByAdmin(phThreshold, provinceName, cityName));
    }

    @Override
    public Result<List<SoilStatVO>> statPhChange() {
        return Result.success(trshPartMapper.statPhChange());
    }

    @Override
    public Result<List<SoilStatVO>> statByClimateZone() {
        return Result.success(trshPartMapper.countByClimateZone());
    }

    @Override
    public Result<List<SoilStatVO>> statByLandform() {
        return Result.success(trshPartMapper.countByLandform());
    }

    @Override
    public Result<List<SoilStatVO>> statSlopeDistribution() {
        return Result.success(trshPartMapper.statSlopeDistribution());
    }

    @Override
    public Result<List<SoilStatVO>> statByIrrigation() {
        return Result.success(trshPartMapper.countByIrrigation());
    }

    @Override
    public Result<Map<String, Object>> dashboard() {
        List<Map<String, Object>> list = trshPartMapper.dashboard();
        if (list == null || list.isEmpty()) {
            return Result.success(Map.of("message", "暂无数据"));
        }
        return Result.success(list.get(0));
    }

    @Override
    public Result<List<Map<String, Object>>> getGeoJSON(Integer limit, String provinceName, String cityName) {
        return Result.success(trshPartMapper.getGeoJSON(limit, provinceName, cityName));
    }

    @Override
    public Result<List<String>> getFieldValues(String field) {
        return getFieldValues(field, null, null);
    }

    @Override
    public Result<List<String>> getFieldValues(String field, String parentField, String parentValue) {
        String column = FIELD_COLUMN_MAP.get(field);
        if (column == null) {
            return Result.error("不支持的字段: " + field);
        }
        String parentColumn = FIELD_COLUMN_MAP.get(parentField);
        if (parentField != null && !parentField.isEmpty() && parentColumn == null) {
            return Result.error("不支持的父级字段: " + parentField);
        }
        if (parentField == null || parentField.isEmpty() || parentValue == null || parentValue.isEmpty()) {
            parentColumn = null;
            parentValue = null;
        }
        List<String> values = trshPartMapper.getFieldValues(column, parentColumn, parentValue);
        return Result.success(values);
    }

    private static final Map<String, String> FIELD_COLUMN_MAP = Map.of(
            "provinceName", "\"省名称\"",
            "cityName", "\"市名称\"",
            "countyName", "\"县名称\"",
            "soilGroup", "\"省土类名称\"",
            "soilSubgroup", "\"省亚类名称\"");

    @Override
    public Result<List<Map<String, Object>>> areaUnitCheck() {
        return Result.success(trshPartMapper.areaUnitCheck());
    }

    @Override
    public Result<Boolean> updateRecord(TrshPart trshPart) {
        boolean ok = this.updateById(trshPart);
        if (ok) {
            return Result.success(true);
        }
        return Result.error("更新失败，记录不存在");
    }

    @Override
    public Result<List<TrshPart>> getByCoord(Double lng, Double lat) {
        if (lng == null || lat == null) {
            return Result.error("坐标不能为空");
        }
        List<TrshPart> list = trshPartMapper.selectByCoord(lng, lat);
        return Result.success(list);
    }

    @Override
    public Result<List<TrshPart>> queryAcidByBbox(Double minLng, Double minLat, Double maxLng, Double maxLat,
            BigDecimal phThreshold) {
        if (minLng == null || minLat == null || maxLng == null || maxLat == null) {
            return Result.error("空间范围不能为空");
        }
        if (phThreshold == null) {
            return Result.error("pH阈值不能为空");
        }
        List<TrshPart> list = trshPartMapper.selectAcidByBbox(minLng, minLat, maxLng, maxLat, phThreshold);
        return Result.success(list);
    }

    @Override
    public Result<BigDecimal> sumAcidArea(Double minLng, Double minLat, Double maxLng, Double maxLat,
            BigDecimal phThreshold) {
        if (minLng == null || minLat == null || maxLng == null || maxLat == null) {
            return Result.error("空间范围不能为空");
        }
        if (phThreshold == null) {
            return Result.error("pH阈值不能为空");
        }
        BigDecimal area = trshPartMapper.sumAcidArea(minLng, minLat, maxLng, maxLat, phThreshold);
        return Result.success(area);
    }

    @Override
    public Result<List<Map<String, Object>>> statAcidByCounty(BigDecimal phThreshold) {
        if (phThreshold == null) {
            return Result.error("pH阈值不能为空");
        }
        List<Map<String, Object>> list = trshPartMapper.statAcidByCounty(phThreshold);
        return Result.success(list);
    }

    @Override
    public Result<List<Map<String, Object>>> statAcidBySoilGroup(BigDecimal phThreshold) {
        if (phThreshold == null) {
            return Result.error("pH阈值不能为空");
        }
        List<Map<String, Object>> list = trshPartMapper.statAcidBySoilGroup(phThreshold);
        return Result.success(list);
    }

    @Override
    public Result<List<Map<String, Object>>> statNutrientLevel(String field) {
        if (field == null || field.isEmpty()) {
            return Result.error("字段不能为空");
        }
        // 防止SQL注入，只允许特定字段
        String[] allowed = { "有机质", "全氮", "碱解氮", "有效磷", "速效钾" };
        boolean valid = false;
        for (String a : allowed) {
            if (a.equals(field)) {
                valid = true;
                break;
            }
        }
        if (!valid)
            return Result.error("不支持的字段");
        List<Map<String, Object>> list = trshPartMapper.statNutrientLevel(field);
        return Result.success(list);
    }

    @Override
    public Result<List<Map<String, Object>>> statSoilTexture() {
        List<Map<String, Object>> list = trshPartMapper.statSoilTexture();
        return Result.success(list);
    }

    @Override
    public Result<List<Map<String, Object>>> statPhTrend() {
        List<Map<String, Object>> list = trshPartMapper.statPhTrend();
        return Result.success(list);
    }

    @Override
    public Result<List<Map<String, Object>>> statAcidRisk() {
        List<Map<String, Object>> list = trshPartMapper.statAcidRisk();
        return Result.success(list);
    }

    @Override
    public Result<List<TrshPart>> queryByBboxAndCondition(Double minLng, Double minLat, Double maxLng, Double maxLat,
            String condition, BigDecimal value) {
        if (minLng == null || minLat == null || maxLng == null || maxLat == null) {
            return Result.error("空间范围不能为空");
        }
        if (condition == null || value == null) {
            return Result.error("查询条件不能为空");
        }
        List<TrshPart> list = trshPartMapper.selectByBboxAndCondition(minLng, minLat, maxLng, maxLat, condition, value);
        return Result.success(list);
    }

    @Override
    public Result<BigDecimal> sumAreaByBbox(Double minLng, Double minLat, Double maxLng, Double maxLat) {
        if (minLng == null || minLat == null || maxLng == null || maxLat == null) {
            return Result.error("空间范围不能为空");
        }
        BigDecimal area = trshPartMapper.sumAreaByBbox(minLng, minLat, maxLng, maxLat);
        return Result.success(area);
    }
    @Override
    public Result<Map<String, Object>> createBuffer(Long plotId, Double distance) {
        if (plotId == null) {
            return Result.error("地块ID不能为空");
        }
        if (distance == null || distance <= 0) {
            return Result.error("缓冲距离必须大于0");
        }

        Map<String, Object> result = trshPartMapper.createBuffer(plotId, distance);
        if (result == null) {
            return Result.error("地块不存在");
        }

        return Result.success(result);
    }

    @Override
    public Result<Map<String, Object>> createBufferByCoord(Double lng, Double lat, Double distance) {
        if (lng == null || lat == null) {
            return Result.error("坐标不能为空");
        }
        if (distance == null || distance <= 0) {
            return Result.error("缓冲距离必须大于0");
        }

        // 查询最近的点，然后创建缓冲区
        Map<String, Object> result = trshPartMapper.createBufferByCoord(lng, lat, distance);
        if (result == null) {
            return Result.error("该位置附近没有地块数据");
        }

        return Result.success(result);
    }

    @Override
    public Result<Map<String, Object>> findPlotsInBuffer(Double lng, Double lat, Double distance) {
        if (lng == null || lat == null) {
            return Result.error("坐标不能为空");
        }
        if (distance == null || distance <= 0) {
            return Result.error("缓冲距离必须大于0");
        }

        try {
            // 查询缓冲区内的地块及相交面积
            List<Map<String, Object>> plots = trshPartMapper.findPlotsInBuffer(lng, lat, distance);
            
            // 计算总面积和统计信息
            double bufferArea = Math.PI * distance * distance; // 圆形缓冲区面积（平方米）
            double totalIntersectionArea = plots.stream()
                .mapToDouble(p -> {
                    Object area = p.get("intersection_area");
                    return area != null ? ((Number) area).doubleValue() : 0.0;
                })
                .sum();
            
            Map<String, Object> result = new HashMap<>();
            result.put("plots", plots);
            result.put("bufferArea", bufferArea);
            result.put("totalIntersectionArea", totalIntersectionArea);
            result.put("plotCount", plots.size());
            
            return Result.success(result);
        } catch (Exception e) {
            log.error("查询缓冲区内地块失败", e);
            return Result.error("查询失败: " + e.getMessage());
        }
    }

    @Override
    public Result<Map<String, Object>> overlayAnalysis(String wkt, String operation) {
        if (wkt == null || wkt.isBlank()) {
            return Result.error("多边形不能为空");
        }
        if (!"intersect".equals(operation) && !"union".equals(operation)) {
            return Result.error("不支持的操作类型");
        }

        try {
            Map<String, Object> result = new HashMap<>();
            if ("intersect".equals(operation)) {
                List<Map<String, Object>> plots = trshPartMapper.intersectByPolygon(wkt);
                double totalArea = plots.stream()
                        .mapToDouble(p -> {
                            Object a = p.get("area_m2");
                            return a != null ? ((Number) a).doubleValue() : 0.0;
                        })
                        .sum();
                result.put("features", plots);
                result.put("plotCount", plots.size());
                result.put("totalArea", totalArea);
            } else {
                Map<String, Object> u = trshPartMapper.unionByPolygon(wkt);
                result.put("geometry", u.get("geometry"));
                result.put("plotCount", u.get("plot_count"));
                result.put("totalArea", u.get("area_m2"));
            }
            result.put("operation", operation);
            return Result.success(result);
        } catch (Exception e) {
            log.error("叠加分析失败", e);
            return Result.error("叠加分析失败: " + e.getMessage());
        }
    }

    // ================= 土壤适宜性评价（茶树/茶叶适宜性分级） =================
    // 计算每块图斑种植茶树(茶叶)的适宜性评分(0-100)，按绝对阈值分为一~四等。
    private static final String EVAL_CROP = "茶树";
    private static final String[] GRADE_LABELS = {"", "一等(最适宜)", "二等(适宜)", "三等(勉强适宜)", "四等(不宜)"};
    private static final String[] GRADE_COLORS = {"", "#2ecc71", "#f1c40f", "#e67e22", "#e74c3c"};

    private static BigDecimal toBd(Object o) {
        if (o == null) return null;
        if (o instanceof BigDecimal) return (BigDecimal) o;
        if (o instanceof Number) return BigDecimal.valueOf(((Number) o).doubleValue());
        try {
            return new BigDecimal(o.toString());
        } catch (Exception e) {
            return null;
        }
    }

    // ===== 养分分因子（作物通用，0-100）=====
    private static int omScore(BigDecimal om) {
        if (om == null) return 0;
        double v = om.doubleValue();
        if (v >= 40) return 100;
        if (v >= 30) return 90;
        if (v >= 20) return 80;
        if (v >= 15) return 65;
        if (v >= 10) return 50;
        return 35;
    }

    private static int nScore(BigDecimal n) {
        if (n == null) return 0;
        double v = n.doubleValue();
        if (v >= 1.5) return 100;
        if (v >= 1.0) return 85;
        if (v >= 0.75) return 75;
        if (v >= 0.5) return 60;
        return 40;
    }

    // 有效磷(mg/kg)
    private static int pScore(BigDecimal p) {
        if (p == null) return 0;
        double v = p.doubleValue();
        if (v >= 20) return 100;
        if (v >= 10) return 85;
        if (v >= 5) return 70;
        if (v >= 3) return 55;
        return 40;
    }

    // 速效钾(mg/kg)
    private static int kScore(BigDecimal k) {
        if (k == null) return 0;
        double v = k.doubleValue();
        if (v >= 150) return 100;
        if (v >= 100) return 85;
        if (v >= 70) return 75;
        if (v >= 50) return 60;
        return 45;
    }

    // ===== 各作物因子评分 =====
    // pH 适宜性：不同作物酸碱性偏好不同
    private static int phFactor(String crop, BigDecimal ph) {
        if (ph == null) return 50;
        double p = ph.doubleValue();
        switch (crop) {
            case "水稻":
                if (p >= 5.5 && p <= 7.0) return 100;
                if ((p >= 5.0 && p < 5.5) || (p > 7.0 && p <= 7.5)) return 80;
                if (p >= 4.5 && p <= 8.0) return 55;
                return 30;
            case "茶树": // 喜酸
                if (p >= 4.5 && p <= 6.0) return 100;
                if ((p >= 4.0 && p < 4.5) || (p > 6.0 && p <= 6.5)) return 85;
                if (p >= 3.5 && p <= 7.0) return 60;
                return 30;
            case "柑橘":
                if (p >= 5.5 && p <= 6.5) return 100;
                if ((p >= 5.0 && p < 5.5) || (p > 6.5 && p <= 7.0)) return 80;
                if (p >= 4.5 && p <= 7.5) return 55;
                return 30;
            case "蔬菜":
                if (p >= 6.0 && p <= 7.0) return 100;
                if ((p >= 5.5 && p < 6.0) || (p > 7.0 && p <= 7.5)) return 80;
                if (p >= 5.0 && p <= 8.0) return 55;
                return 35;
            default:
                return 50;
        }
    }

    // 坡度适宜性：茶树/柑橘喜缓坡，水稻/蔬菜喜平
    private static int slopeFactor(String crop, BigDecimal slope) {
        if (slope == null) return 50;
        double s = slope.doubleValue();
        switch (crop) {
            case "水稻":
                if (s < 2) return 100; if (s < 6) return 80; if (s < 15) return 55; return 30;
            case "茶树":
                if (s >= 5 && s <= 25) return 100; if (s < 5) return 70; if (s <= 35) return 70; return 40;
            case "柑橘":
                if (s >= 5 && s <= 15) return 100; if (s < 5) return 75; if (s <= 25) return 80; return 50;
            case "蔬菜":
                if (s < 2) return 100; if (s < 6) return 85; if (s < 15) return 55; return 30;
            default:
                return 50;
        }
    }

    private static int elevationFactor(String crop, BigDecimal elev) {
        if (elev == null) return 60;
        double e = elev.doubleValue();
        switch (crop) {
            case "水稻":
                if (e < 500) return 100; if (e < 1000) return 80; return 50;
            case "茶树":
                if (e >= 300 && e <= 1200) return 100; if (e < 300) return 75; return 60;
            case "柑橘":
                if (e < 500) return 100; if (e <= 800) return 80; return 55;
            case "蔬菜":
                if (e < 800) return 100; return 60;
            default:
                return 60;
        }
    }

    private static int irrigationFactor(String crop, String irr) {
        if (irr == null) return 50;
        boolean good = irr.contains("好") || irr.contains("有") || irr.contains("灌") || irr.contains("渠");
        boolean bad = irr.contains("差") || irr.contains("无") || irr.contains("旱") || irr.contains("缺");
        switch (crop) {
            case "水稻":
            case "蔬菜":
                return good ? 100 : bad ? 25 : 55;
            case "茶树":
            case "柑橘":
                // 忌涝，有灌溉但不积水更好；无灌溉山地靠降雨也可
                return good ? 80 : bad ? 70 : 75;
            default:
                return 50;
        }
    }

    private static int textureFactor(String crop, String tex) {
        if (tex == null) return 60;
        if (tex.contains("壤")) return 90;
        if (tex.contains("粘")) return 70;
        if (tex.contains("砂")) return 55;
        return 60;
    }

    // 综合作物适宜性评分（加权平均，权重按作物调整，权重和=1）
    private static int cropSuitability(String crop, BigDecimal ph, BigDecimal om, BigDecimal n,
                                       BigDecimal p, BigDecimal k, BigDecimal slope, BigDecimal elev,
                                       String irr, String tex) {
        int phF = phFactor(crop, ph);
        int slF = slopeFactor(crop, slope);
        int elF = elevationFactor(crop, elev);
        int irF = irrigationFactor(crop, irr);
        int txF = textureFactor(crop, tex);
        int fn = 0, fnCnt = 0;
        if (om != null) { fn += omScore(om); fnCnt++; }
        if (n != null) { fn += nScore(n); fnCnt++; }
        if (p != null) { fn += pScore(p); fnCnt++; }
        if (k != null) { fn += kScore(k); fnCnt++; }
        int fertility = fnCnt == 0 ? 50 : fn / fnCnt;

        double w;
        switch (crop) {
            case "水稻":  w = 0.20 * phF + 0.15 * slF + 0.30 * fertility + 0.25 * irF + 0.10 * txF; break;
            case "茶树":  w = 0.30 * phF + 0.20 * slF + 0.15 * fertility + 0.10 * elF + 0.15 * txF + 0.10 * irF; break;
            case "柑橘":  w = 0.25 * phF + 0.15 * slF + 0.20 * fertility + 0.15 * elF + 0.25 * txF; break;
            case "蔬菜":  w = 0.20 * phF + 0.05 * slF + 0.35 * fertility + 0.25 * irF + 0.15 * txF; break;
            default:      w = 50;
        }
        return (int) Math.round(w);
    }

    @Override
    public Result<Map<String, Object>> suitabilityEvaluation() {
        List<Map<String, Object>> rows = trshPartMapper.selectSuitabilityPolygons();

        int[] gradeCount = {0, 0, 0, 0, 0};
        List<Map<String, Object>> polygons = new java.util.ArrayList<>();
        int scored = 0;
        double sumScore = 0, sumPh = 0;
        int phCnt = 0;

        // 第一遍：仅计算茶树适宜分，暂不分等级
        for (Map<String, Object> r : rows) {
            BigDecimal ph = toBd(r.get("ph"));
            BigDecimal om = toBd(r.get("organicMatter"));
            BigDecimal n = toBd(r.get("totalNitrogen"));
            BigDecimal p = toBd(r.get("availablePhosphorus"));
            BigDecimal k = toBd(r.get("availablePotassium"));
            BigDecimal slope = toBd(r.get("slope"));
            BigDecimal elev = toBd(r.get("elevation"));
            String irr = r.get("irrigation") == null ? null : r.get("irrigation").toString();
            String tex = r.get("texture") == null ? null : r.get("texture").toString();

            int score = cropSuitability(EVAL_CROP, ph, om, n, p, k, slope, elev, irr, tex);
            scored++;
            sumScore += score;
            if (ph != null) { sumPh += ph.doubleValue(); phCnt++; }

            Map<String, Object> poly = new java.util.LinkedHashMap<>();
            poly.put("gid", r.get("gid"));
            poly.put("provinceName", r.get("provinceName"));
            poly.put("cityName", r.get("cityName"));
            poly.put("countyName", r.get("countyName"));
            poly.put("soilGroup", r.get("soilGroup"));
            poly.put("ph", ph);
            poly.put("organicMatter", om);
            poly.put("totalNitrogen", n);
            poly.put("availablePhosphorus", p);
            poly.put("availablePotassium", k);
            poly.put("geometry", r.get("geometry"));
            poly.put("crop", EVAL_CROP);
            poly.put("score", score);
            polygons.add(poly);
        }

        // 第二遍：区域内相对排名分级（避免绝对阈值导致全挤在一端）
        // 前 15% 一等、15%~50% 二等、50%~85% 三等、后 15% 四等
        int n = polygons.size();
        List<Integer> order = new java.util.ArrayList<>();
        for (int i = 0; i < n; i++) order.add(i);
        order.sort((a, b) ->
                Integer.compare((Integer) polygons.get(b).get("score"),
                                (Integer) polygons.get(a).get("score")));
        for (int rank = 0; rank < n; rank++) {
            int idx = order.get(rank);
            double pct = n == 1 ? 0 : (double) rank / (n - 1); // 0 最高分 ~ 1 最低分
            int grade;
            if (pct < 0.15) grade = 1;
            else if (pct < 0.50) grade = 2;
            else if (pct < 0.85) grade = 3;
            else grade = 4;
            Map<String, Object> poly = polygons.get(idx);
            poly.put("grade", grade);
            poly.put("gradeLabel", GRADE_LABELS[grade]);
            poly.put("color", GRADE_COLORS[grade]);
            gradeCount[grade]++;
        }

        // 一~四等统计
        List<Map<String, Object>> gradeMeta = new java.util.ArrayList<>();
        for (int g = 1; g <= 4; g++) {
            Map<String, Object> m = new java.util.LinkedHashMap<>();
            m.put("grade", g);
            m.put("label", GRADE_LABELS[g]);
            m.put("color", GRADE_COLORS[g]);
            m.put("count", gradeCount[g]);
            gradeMeta.add(m);
        }

        Map<String, Object> result = new java.util.LinkedHashMap<>();
        result.put("total", rows.size());
        result.put("evalCrop", EVAL_CROP);
        result.put("avgScore", scored == 0 ? 0 : Math.round(sumScore * 10 / scored) / 10.0);
        result.put("avgPh", phCnt == 0 ? null : Math.round(sumPh * 100 / phCnt) / 100.0);
        result.put("gradeMeta", gradeMeta);
        result.put("polygons", polygons);
        log.info("适宜性评价(茶树): total={}, 各等级数量={}",
                rows.size(), java.util.Arrays.toString(java.util.Arrays.copyOfRange(gradeCount, 1, 5)));
        return Result.success(result);
    }

}
