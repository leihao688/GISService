package org.example.gisservice.service;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.baomidou.mybatisplus.extension.service.IService;
import org.example.gisservice.dto.Result;
import org.example.gisservice.dto.SoilQueryDTO;
import org.example.gisservice.entity.SoilData;
import org.example.gisservice.vo.SoilDataVO;
import org.example.gisservice.vo.SoilStatVO;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

public interface SoilDataService extends IService<SoilData> {

    Result<Page<SoilDataVO>> queryPage(SoilQueryDTO dto);

    Result<Long> addSample(SoilData soilData);

    Result<Boolean> deleteSample(Long id);

    Result<List<SoilStatVO>> statBySoilType();

    Result<List<SoilStatVO>> statByAdmin();

    Result<List<SoilStatVO>> statPhDistribution();

    Result<List<SoilStatVO>> statOrganicMatterDistribution();

    Result<List<SoilStatVO>> statAcidSoil(BigDecimal phThreshold,
                                           BigDecimal minLng, BigDecimal maxLng,
                                           BigDecimal minLat, BigDecimal maxLat);

    Result<Map<String, Object>> dashboard();

    Result<Map<String, Object>> summary();
}