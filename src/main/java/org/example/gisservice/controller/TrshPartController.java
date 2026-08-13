package org.example.gisservice.controller;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.dto.TrshPartQueryDTO;
import org.example.gisservice.entity.TrshPart;
import org.example.gisservice.service.TrshPartService;
import org.example.gisservice.vo.SoilStatVO;
import org.example.gisservice.vo.TrshPartVO;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

/**
 * 土壤普查数据 Controller
 * 统一前缀: /api/soil/survey
 */
@Slf4j
@RestController
@RequestMapping("/api/soil/survey")
@RequiredArgsConstructor
public class TrshPartController {

    private final TrshPartService trshPartService;

    // ========== 查询 ==========

    @PostMapping("/query")
    public Result<Map<String, Object>> query(@RequestBody TrshPartQueryDTO dto) {
        log.info("土壤普查数据查询");
        return trshPartService.queryPage(dto);
    }

    @PutMapping("/update")
    public Result<Boolean> update(@RequestBody TrshPart trshPart) {
        log.info("更新土壤普查数据: gid={}", trshPart.getGid());
        return trshPartService.updateRecord(trshPart);
    }

    // ========== 分类统计 ==========

    @GetMapping("/stat/soil-group")
    public Result<List<SoilStatVO>> statBySoilGroup() {
        return trshPartService.statBySoilGroup();
    }

    @GetMapping("/stat/soil-subgroup")
    public Result<List<SoilStatVO>> statBySoilSubgroup() {
        return trshPartService.statBySoilSubgroup();
    }

    @GetMapping("/stat/land-type")
    public Result<List<SoilStatVO>> statByLandType() {
        return trshPartService.statByLandType();
    }

    // ========== 行政区划统计 ==========

    @GetMapping("/stat/province")
    public Result<List<SoilStatVO>> statByProvince() {
        return trshPartService.statByProvince();
    }

    @GetMapping("/stat/city")
    public Result<List<SoilStatVO>> statByCity() {
        return trshPartService.statByCity();
    }

    // ========== 指标分布 ==========

    @GetMapping("/stat/ph")
    public Result<List<SoilStatVO>> statPhDistribution() {
        return trshPartService.statPhDistribution();
    }

    @GetMapping("/stat/ph-fine")
    public Result<List<SoilStatVO>> statPhFineDistribution() {
        return trshPartService.statPhFineDistribution();
    }

    @GetMapping("/stat/organic-matter")
    public Result<List<SoilStatVO>> statOrganicMatterDistribution() {
        return trshPartService.statOrganicMatterDistribution();
    }

    @GetMapping("/stat/total-nitrogen")
    public Result<List<SoilStatVO>> statTotalNitrogenDistribution() {
        return trshPartService.statTotalNitrogenDistribution();
    }

    @GetMapping("/stat/nutrient-avg")
    public Result<List<SoilStatVO>> statNutrientAvg() {
        return trshPartService.statNutrientAvg();
    }

    // ========== 酸化分析 ==========

    @GetMapping("/stat/acid")
    public Result<List<SoilStatVO>> statAcidSoil(
            @RequestParam(required = false, defaultValue = "5.5") BigDecimal phThreshold,
            @RequestParam(required = false) String provinceName,
            @RequestParam(required = false) String cityName) {
        log.info("酸化分析: ph<{}", phThreshold);
        return trshPartService.statAcidSoil(phThreshold, provinceName, cityName);
    }

    @GetMapping("/stat/acid-admin")
    public Result<List<SoilStatVO>> statAcidSoilByAdmin(
            @RequestParam(required = false, defaultValue = "5.5") BigDecimal phThreshold,
            @RequestParam(required = false) String provinceName,
            @RequestParam(required = false) String cityName) {
        return trshPartService.statAcidSoilByAdmin(phThreshold, provinceName, cityName);
    }

    @GetMapping("/stat/ph-change")
    public Result<List<SoilStatVO>> statPhChange() {
        return trshPartService.statPhChange();
    }

    // ========== 环境因子 ==========

    @GetMapping("/stat/climate-zone")
    public Result<List<SoilStatVO>> statByClimateZone() {
        return trshPartService.statByClimateZone();
    }

    @GetMapping("/stat/landform")
    public Result<List<SoilStatVO>> statByLandform() {
        return trshPartService.statByLandform();
    }

    @GetMapping("/stat/slope")
    public Result<List<SoilStatVO>> statSlopeDistribution() {
        return trshPartService.statSlopeDistribution();
    }

    @GetMapping("/stat/irrigation")
    public Result<List<SoilStatVO>> statByIrrigation() {
        return trshPartService.statByIrrigation();
    }

    // ========== 仪表盘 ==========

    @GetMapping("/dashboard")
    public Result<Map<String, Object>> dashboard() {
        return trshPartService.dashboard();
    }

    // ========== GeoJSON ==========

    @GetMapping("/geojson")
    public Result<List<Map<String, Object>>> getGeoJSON(
            @RequestParam(required = false, defaultValue = "500") Integer limit,
            @RequestParam(required = false) String provinceName,
            @RequestParam(required = false) String cityName) {
        return trshPartService.getGeoJSON(limit, provinceName, cityName);
    }

    @GetMapping("/version")
    public Result<String> version() {
        return Result.success("query-dto-v2");
    }

    @GetMapping("/area-unit-check")
    public Result<List<Map<String, Object>>> areaUnitCheck() {
        return trshPartService.areaUnitCheck();
    }

    // ========== 地图点击查询 ==========

    /** 根据坐标查询土壤普查数据（地图点击查询用） */
    @GetMapping("/by-coord")
    public Result<List<TrshPart>> getByCoord(
            @RequestParam Double lng,
            @RequestParam Double lat) {
        log.info("地图点击查询土壤数据: lng={}, lat={}", lng, lat);
        return trshPartService.getByCoord(lng, lat);
    }

    // ========== 酸化分析（拉框统计） ==========

    /** 拉框查询酸化地块 */
    @GetMapping("/acid/bbox")
    public Result<List<TrshPart>> queryAcidByBbox(
            @RequestParam Double minLng,
            @RequestParam Double minLat,
            @RequestParam Double maxLng,
            @RequestParam Double maxLat,
            @RequestParam(defaultValue = "5.5") BigDecimal phThreshold) {
        log.info("拉框查询酸化地块: bbox=[{},{},{},{}], phThreshold={}", minLng, minLat, maxLng, maxLat, phThreshold);
        return trshPartService.queryAcidByBbox(minLng, minLat, maxLng, maxLat, phThreshold);
    }

    /** 统计酸化地块总面积 */
    @GetMapping("/acid/area")
    public Result<BigDecimal> sumAcidArea(
            @RequestParam Double minLng,
            @RequestParam Double minLat,
            @RequestParam Double maxLng,
            @RequestParam Double maxLat,
            @RequestParam(defaultValue = "5.5") BigDecimal phThreshold) {
        log.info("统计酸化地块面积: bbox=[{},{},{},{}], phThreshold={}", minLng, minLat, maxLng, maxLat, phThreshold);
        return trshPartService.sumAcidArea(minLng, minLat, maxLng, maxLat, phThreshold);
    }

    /** 按区县统计酸化地块 */
    @GetMapping("/acid/county")
    public Result<List<Map<String, Object>>> statAcidByCounty(
            @RequestParam(defaultValue = "5.5") BigDecimal phThreshold) {
        log.info("按区县统计酸化地块: phThreshold={}", phThreshold);
        return trshPartService.statAcidByCounty(phThreshold);
    }

    /** 按土类统计酸化地块 */
    @GetMapping("/acid/soil-group")
    public Result<List<Map<String, Object>>> statAcidBySoilGroup(
            @RequestParam(defaultValue = "5.5") BigDecimal phThreshold) {
        log.info("按土类统计酸化地块: phThreshold={}", phThreshold);
        return trshPartService.statAcidBySoilGroup(phThreshold);
    }

    /** 养分等级统计 */
    @GetMapping("/stat/nutrient-level")
    public Result<List<Map<String, Object>>> statNutrientLevel(
            @RequestParam(defaultValue = "有机质") String field) {
        log.info("养分等级统计: field={}", field);
        return trshPartService.statNutrientLevel(field);
    }

    /** 土壤质地统计 */
    @GetMapping("/stat/texture")
    public Result<List<Map<String, Object>>> statSoilTexture() {
        log.info("土壤质地统计");
        return trshPartService.statSoilTexture();
    }

    /** pH变化趋势分析 */
    @GetMapping("/stat/ph-trend")
    public Result<List<Map<String, Object>>> statPhTrend() {
        log.info("pH变化趋势分析");
        return trshPartService.statPhTrend();
    }

    /** 酸化风险预警 */
    @GetMapping("/stat/acid-risk")
    public Result<List<Map<String, Object>>> statAcidRisk() {
        log.info("酸化风险预警");
        return trshPartService.statAcidRisk();
    }

    /** 拉框查询指定条件的地块 */
    @GetMapping("/bbox/query")
    public Result<List<TrshPart>> queryByBboxAndCondition(
            @RequestParam Double minLng,
            @RequestParam Double minLat,
            @RequestParam Double maxLng,
            @RequestParam Double maxLat,
            @RequestParam String condition,
            @RequestParam BigDecimal value) {
        log.info("拉框查询: bbox=[{},{},{},{}], condition={}, value={}", minLng, minLat, maxLng, maxLat, condition, value);
        return trshPartService.queryByBboxAndCondition(minLng, minLat, maxLng, maxLat, condition, value);
    }

    /** 统计拉框范围内地块总面积 */
    @GetMapping("/bbox/area")
    public Result<BigDecimal> sumAreaByBbox(
            @RequestParam Double minLng,
            @RequestParam Double minLat,
            @RequestParam Double maxLng,
            @RequestParam Double maxLat) {
        log.info("统计拉框面积: bbox=[{},{},{},{}]", minLng, minLat, maxLng, maxLat);
        return trshPartService.sumAreaByBbox(minLng, minLat, maxLng, maxLat);
    }
    /** 缓冲区分析 */
    @PostMapping("/analysis/buffer")
    public Result<Map<String, Object>> createBuffer(
            @RequestParam Long plotId,
            @RequestParam Double distance) {
        log.info("缓冲区分析: plotId={}, distance={}米", plotId, distance);
        return trshPartService.createBuffer(plotId, distance);
    }

    /** 基于坐标的缓冲区分析 */
    @PostMapping("/analysis/buffer-by-coord")
    public Result<Map<String, Object>> createBufferByCoord(
            @RequestParam Double lng,
            @RequestParam Double lat,
            @RequestParam Double distance) {
        log.info("基于坐标的缓冲区分析: lng={}, lat={}, distance={}米", lng, lat, distance);
        return trshPartService.createBufferByCoord(lng, lat, distance);
    }

    /** 查询缓冲区内的地块及相交面积 */
    @PostMapping("/analysis/plots-in-buffer")
    public Result<Map<String, Object>> findPlotsInBuffer(
            @RequestParam Double lng,
            @RequestParam Double lat,
            @RequestParam Double distance) {
        log.info("查询缓冲区内地块: lng={}, lat={}, distance={}米", lng, lat, distance);
        return trshPartService.findPlotsInBuffer(lng, lat, distance);
    }

    /** 多边形叠加分析：相交裁剪(intersect) / 合并(union) */
    @PostMapping("/analysis/overlay")
    public Result<Map<String, Object>> overlayAnalysis(
            @RequestParam String wkt,
            @RequestParam String operation) {
        log.info("多边形叠加分析: operation={}", operation);
        return trshPartService.overlayAnalysis(wkt, operation);
    }

    /** 土壤适宜性评价（耕地质量等级 + 适宜作物），返回按等级分级的图斑几何 */
    @PostMapping("/analysis/suitability")
    public Result<Map<String, Object>> suitabilityEvaluation() {
        log.info("土壤适宜性评价");
        return trshPartService.suitabilityEvaluation();
    }

}
