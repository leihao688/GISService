package org.example.gisservice.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.example.gisservice.entity.SoilData;
import org.example.gisservice.vo.SoilStatVO;

import java.math.BigDecimal;
import java.util.List;

@Mapper
public interface SoilDataMapper extends BaseMapper<SoilData> {

    Page<SoilData> querySoilPage(Page<SoilData> page,
                                  @Param("plotCode") String plotCode,
                                  @Param("plotName") String plotName,
                                  @Param("adminCode") String adminCode,
                                  @Param("soilType") String soilType,
                                  @Param("phMin") BigDecimal phMin,
                                  @Param("phMax") BigDecimal phMax,
                                  @Param("organicMatterMin") BigDecimal organicMatterMin,
                                  @Param("organicMatterMax") BigDecimal organicMatterMax,
                                  @Param("minLng") BigDecimal minLng,
                                  @Param("maxLng") BigDecimal maxLng,
                                  @Param("minLat") BigDecimal minLat,
                                  @Param("maxLat") BigDecimal maxLat);

    List<SoilStatVO> countBySoilType();

    List<SoilStatVO> countByAdmin();

    List<SoilStatVO> statPhDistribution();

    List<SoilStatVO> statOrganicMatterDistribution();

    List<SoilStatVO> statAcidSoil(@Param("phThreshold") BigDecimal phThreshold,
                                   @Param("minLng") BigDecimal minLng,
                                   @Param("maxLng") BigDecimal maxLng,
                                   @Param("minLat") BigDecimal minLat,
                                   @Param("maxLat") BigDecimal maxLat);

    java.util.Map<String, Object> selectSummary();
}
