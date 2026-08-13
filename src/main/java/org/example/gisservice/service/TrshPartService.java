package org.example.gisservice.service;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.baomidou.mybatisplus.extension.service.IService;
import org.example.gisservice.dto.Result;
import org.example.gisservice.dto.TrshPartQueryDTO;
import org.example.gisservice.entity.TrshPart;
import org.example.gisservice.vo.SoilStatVO;
import org.example.gisservice.vo.TrshPartVO;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

/**
 * trsh_part 土壤普查数据服务
 */
public interface TrshPartService extends IService<TrshPart> {

        /** 分页查询（返回结果含总面积 totalArea） */
        Result<Map<String, Object>> queryPage(TrshPartQueryDTO dto);

        /** 按土类统计 */
        Result<List<SoilStatVO>> statBySoilGroup();

        /** 按亚类统计 */
        Result<List<SoilStatVO>> statBySoilSubgroup();

        /** 按地类统计 */
        Result<List<SoilStatVO>> statByLandType();

        /** 按省统计 */
        Result<List<SoilStatVO>> statByProvince();

        /** 按市统计 */
        Result<List<SoilStatVO>> statByCity();

        /** pH 分布统计 */
        Result<List<SoilStatVO>> statPhDistribution();

        /** pH 细粒度分布统计（4.5-5.5 步长 0.2 + 两侧汇总桶） */
        Result<List<SoilStatVO>> statPhFineDistribution();

        /** 有机质分布统计 */
        Result<List<SoilStatVO>> statOrganicMatterDistribution();

        /** 全氮分布统计 */
        Result<List<SoilStatVO>> statTotalNitrogenDistribution();

        /** 养分均值统计（pH/有机质/全氮/有效磷/速效钾） */
        Result<List<SoilStatVO>> statNutrientAvg();

        /** 酸化分析 */
        Result<List<SoilStatVO>> statAcidSoil(BigDecimal phThreshold,
                        String provinceName, String cityName);

        /** 酸化分析（按行政区划） */
        Result<List<SoilStatVO>> statAcidSoilByAdmin(BigDecimal phThreshold,
                        String provinceName, String cityName);

        /** 多年 pH 变化 */
        Result<List<SoilStatVO>> statPhChange();

        /** 气候带分布 */
        Result<List<SoilStatVO>> statByClimateZone();

        /** 地貌分布 */
        Result<List<SoilStatVO>> statByLandform();

        /** 坡度分布 */
        Result<List<SoilStatVO>> statSlopeDistribution();

        /** 灌溉条件分布 */
        Result<List<SoilStatVO>> statByIrrigation();

        /** 仪表盘总览 */
        Result<Map<String, Object>> dashboard();

        /** 获取 GeoJSON 数据 */
        Result<List<Map<String, Object>>> getGeoJSON(Integer limit, String provinceName, String cityName);

        /**
         * 获取字段去重值
         * 
         * @param field 字段英文名：provinceName/cityName/countyName/soilGroup/soilSubgroup
         */
        Result<List<String>> getFieldValues(String field);

        /**
         * 根据父级字段值获取级联去重值
         * 
         * @param field       当前字段
         * @param parentField 父级字段
         * @param parentValue 父级字段值
         */
        Result<List<String>> getFieldValues(String field, String parentField, String parentValue);

        /** 面积单位排查：对比 f_area/平差面积16/单位面积 与 几何面积 */
        Result<List<Map<String, Object>>> areaUnitCheck();

        /** 更新土壤普查数据 */
        Result<Boolean> updateRecord(TrshPart trshPart);

        /** 根据坐标查询土壤普查数据（地图点击查询用） */
        Result<List<TrshPart>> getByCoord(Double lng, Double lat);

        /** 拉框查询酸化地块 */
        Result<List<TrshPart>> queryAcidByBbox(Double minLng, Double minLat, Double maxLng, Double maxLat,
                        BigDecimal phThreshold);

        /** 统计酸化地块总面积 */
        Result<BigDecimal> sumAcidArea(Double minLng, Double minLat, Double maxLng, Double maxLat,
                        BigDecimal phThreshold);

        /** 按区县统计酸化地块 */
        Result<List<Map<String, Object>>> statAcidByCounty(BigDecimal phThreshold);

        /** 按土类统计酸化地块 */
        Result<List<Map<String, Object>>> statAcidBySoilGroup(BigDecimal phThreshold);

        /** 养分等级统计 */
        Result<List<Map<String, Object>>> statNutrientLevel(String field);

        /** 土壤质地统计 */
        Result<List<Map<String, Object>>> statSoilTexture();

        /** pH变化趋势分析 */
        Result<List<Map<String, Object>>> statPhTrend();

        /** 酸化风险预警 */
        Result<List<Map<String, Object>>> statAcidRisk();

        /** 拉框查询指定条件的地块 */
        Result<List<TrshPart>> queryByBboxAndCondition(Double minLng, Double minLat, Double maxLng, Double maxLat,
                        String condition, BigDecimal value);

        /** 统计拉框范围内地块总面积 */
        Result<BigDecimal> sumAreaByBbox(Double minLng, Double minLat, Double maxLng, Double maxLat);
        /** 创建缓冲区分析 */
        Result<Map<String, Object>> createBuffer(Long plotId, Double distance);

        /** 基于坐标的缓冲区分析 */
        Result<Map<String, Object>> createBufferByCoord(Double lng, Double lat, Double distance);

    /** 查询缓冲区内的地块及相交面积 */
    Result<Map<String, Object>> findPlotsInBuffer(Double lng, Double lat, Double distance);

    /** 多边形叠加分析：相交裁剪(intersect) 或 合并(union) */
    Result<Map<String, Object>> overlayAnalysis(String wkt, String operation);

    /** 土壤适宜性评价（耕地质量等级 + 适宜作物） */
    Result<Map<String, Object>> suitabilityEvaluation();

}
