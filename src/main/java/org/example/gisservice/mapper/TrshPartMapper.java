package org.example.gisservice.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.example.gisservice.entity.TrshPart;
import org.example.gisservice.vo.SoilStatVO;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

/**
 * trsh_part 土壤普查数据 Mapper
 */
@Mapper
public interface TrshPartMapper extends BaseMapper<TrshPart> {

        // ========== 分页查询 ==========

        Page<TrshPart> queryPage(Page<TrshPart> page,
                        @Param("provinceName") String provinceName,
                        @Param("cityName") String cityName,
                        @Param("countyName") String countyName,
                        @Param("soilGroup") String soilGroup,
                        @Param("soilSubgroup") String soilSubgroup,
                        @Param("phMin") BigDecimal phMin,
                        @Param("phMax") BigDecimal phMax,
                        @Param("organicMatterMin") BigDecimal organicMatterMin,
                        @Param("organicMatterMax") BigDecimal organicMatterMax,
                        @Param("conditions") java.util.List<org.example.gisservice.dto.TrshPartCondition> conditions);

        /** 按相同条件汇总面积（f_area 为空时用 平差面积16，再空用 单位面积） */
        BigDecimal sumArea(@Param("provinceName") String provinceName,
                        @Param("cityName") String cityName,
                        @Param("countyName") String countyName,
                        @Param("soilGroup") String soilGroup,
                        @Param("soilSubgroup") String soilSubgroup,
                        @Param("phMin") BigDecimal phMin,
                        @Param("phMax") BigDecimal phMax,
                        @Param("organicMatterMin") BigDecimal organicMatterMin,
                        @Param("organicMatterMax") BigDecimal organicMatterMax,
                        @Param("conditions") java.util.List<org.example.gisservice.dto.TrshPartCondition> conditions);

        // ========== 统计查询 ==========

        /** 按土类统计 */
        List<SoilStatVO> countBySoilGroup();

        /** 按亚类统计 */
        List<SoilStatVO> countBySoilSubgroup();

        /** 按地类统计 */
        List<SoilStatVO> countByLandType();

        /** 按省统计 */
        List<SoilStatVO> countByProvince();

        /** 按市统计 */
        List<SoilStatVO> countByCity();

        /** 按县统计 */
        List<SoilStatVO> countByCounty();

        /** pH 分布统计 */
        List<SoilStatVO> statPhDistribution();

        /** pH 细粒度分布统计（4.5-5.5 步长 0.2 + 两侧汇总桶） */
        List<SoilStatVO> statPhFineDistribution();

        /** 有机质分布统计 */
        List<SoilStatVO> statOrganicMatterDistribution();

        /** 全氮分布统计 */
        List<SoilStatVO> statTotalNitrogenDistribution();

        /** 酸化分析（按土类） */
        List<SoilStatVO> statAcidSoil(@Param("phThreshold") BigDecimal phThreshold,
                        @Param("provinceName") String provinceName,
                        @Param("cityName") String cityName);

        /** 酸化分析（按行政区划） */
        List<SoilStatVO> statAcidSoilByAdmin(@Param("phThreshold") BigDecimal phThreshold,
                        @Param("provinceName") String provinceName,
                        @Param("cityName") String cityName);

        /** 多年 pH 变化统计 */
        List<SoilStatVO> statPhChange();

        /** 气候带分布 */
        List<SoilStatVO> countByClimateZone();

        /** 地貌分布 */
        List<SoilStatVO> countByLandform();

        /** 坡度等级分布 */
        List<SoilStatVO> statSlopeDistribution();

        /** 灌溉条件分布 */
        List<SoilStatVO> countByIrrigation();

        /** 仪表盘总览 */
        List<java.util.Map<String, Object>> dashboard();

        /** 获取 GeoJSON 数据（带属性 + geom） */
        List<java.util.Map<String, Object>> getGeoJSON(@Param("limit") Integer limit,
                        @Param("provinceName") String provinceName,
                        @Param("cityName") String cityName);

        /** 获取字段去重值列表（支持级联） */
        List<String> getFieldValues(@Param("column") String column,
                        @Param("parentColumn") String parentColumn,
                        @Param("parentValue") String parentValue);

        /** 面积单位排查：返回样本数据 + 几何面积（平方米） */
        List<Map<String, Object>> areaUnitCheck();

        /** 根据坐标查询土壤数据（空间查询） */
        List<TrshPart> selectByCoord(@Param("lng") Double lng, @Param("lat") Double lat);

        /** 拉框查询酸化地块（空间范围 + pH阈值） */
        List<TrshPart> selectAcidByBbox(@Param("minLng") Double minLng,
                        @Param("minLat") Double minLat,
                        @Param("maxLng") Double maxLng,
                        @Param("maxLat") Double maxLat,
                        @Param("phThreshold") BigDecimal phThreshold);

        /** 统计酸化地块总面积 */
        BigDecimal sumAcidArea(@Param("minLng") Double minLng,
                        @Param("minLat") Double minLat,
                        @Param("maxLng") Double maxLng,
                        @Param("maxLat") Double maxLat,
                        @Param("phThreshold") BigDecimal phThreshold);

        /** 按区县统计酸化地块 */
        List<Map<String, Object>> statAcidByCounty(@Param("phThreshold") BigDecimal phThreshold);

        /** 按土类统计酸化地块 */
        List<Map<String, Object>> statAcidBySoilGroup(@Param("phThreshold") BigDecimal phThreshold);

        /** 养分等级统计（有机质） */
        List<Map<String, Object>> statNutrientLevel(@Param("field") String field);

        /** 土壤质地统计 */
        List<Map<String, Object>> statSoilTexture();

        /** pH变化趋势分析 */
        List<Map<String, Object>> statPhTrend();

        /** 酸化风险预警 */
        List<Map<String, Object>> statAcidRisk();

        /** 拉框查询指定条件的地块 */
        List<TrshPart> selectByBboxAndCondition(@Param("minLng") Double minLng,
                        @Param("minLat") Double minLat,
                        @Param("maxLng") Double maxLng,
                        @Param("maxLat") Double maxLat,
                        @Param("condition") String condition,
                        @Param("value") BigDecimal value);

        /** 统计拉框范围内地块总面积 */
        BigDecimal sumAreaByBbox(@Param("minLng") Double minLng,
                        @Param("minLat") Double minLat,
                        @Param("maxLng") Double maxLng,
                        @Param("maxLat") Double maxLat);
    /** 创建缓冲区并返回 GeoJSON */
        Map<String, Object> createBuffer(@Param("plotId") Long plotId,
                                         @Param("distance") Double distance);

    /** 基于坐标的缓冲区分析 */
    Map<String, Object> createBufferByCoord(@Param("lng") Double lng,
                                            @Param("lat") Double lat,
                                            @Param("distance") Double distance);

    /** 查询缓冲区内的地块及相交面积 */
    List<Map<String, Object>> findPlotsInBuffer(@Param("lng") Double lng,
                                                 @Param("lat") Double lat,
                                                 @Param("distance") Double distance);

    /** 多边形相交裁剪：返回落入多边形内并按多边形裁剪后的地块 */
    List<Map<String, Object>> intersectByPolygon(@Param("wkt") String wkt);

    /** 多边形合并：返回融合后的单一几何与汇总 */
    Map<String, Object> unionByPolygon(@Param("wkt") String wkt);

    /** 土壤适宜性评价：取出养分指标 + 几何（转 4326） */
    List<Map<String, Object>> selectSuitabilityPolygons();

}
