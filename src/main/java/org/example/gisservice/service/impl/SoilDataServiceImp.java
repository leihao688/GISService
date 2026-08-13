package org.example.gisservice.service.impl;

import cn.hutool.core.bean.BeanUtil;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.mapper.SoilDataMapper;
import org.example.gisservice.service.SoilDataService;
import org.example.gisservice.dto.Result;
import org.example.gisservice.dto.SoilQueryDTO;
import org.example.gisservice.entity.SoilData;
import org.example.gisservice.vo.SoilDataVO;
import org.example.gisservice.vo.SoilStatVO;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class SoilDataServiceImp extends ServiceImpl<SoilDataMapper, SoilData> implements SoilDataService {

    private final SoilDataMapper soilDataMapper;

    @Override
    public Result<Page<SoilDataVO>> queryPage(SoilQueryDTO dto) {
        Page<SoilData> page = new Page<>(dto.getPage(), dto.getSize());
        Page<SoilData> result = soilDataMapper.querySoilPage(
                page,
                dto.getPlotCode(), dto.getPlotName(), dto.getAdminCode(), dto.getSoilType(),
                dto.getPhMin(), dto.getPhMax(),
                dto.getOrganicMatterMin(), dto.getOrganicMatterMax(),
                dto.getMinLng(), dto.getMaxLng(), dto.getMinLat(), dto.getMaxLat()
        );

        Page<SoilDataVO> voPage = new Page<>(result.getCurrent(), result.getSize(), result.getTotal());
        List<SoilDataVO> records = result.getRecords().stream()
                .map(e -> BeanUtil.copyProperties(e, SoilDataVO.class))
                .collect(Collectors.toList());
        voPage.setRecords(records);

        return Result.success(voPage);
    }

    @Override
    public Result<List<SoilStatVO>> statBySoilType() {
        return Result.success(soilDataMapper.countBySoilType());
    }

    @Override
    public Result<Long> addSample(SoilData soilData) {
        soilData.setId(null);
        save(soilData);
        return Result.success(soilData.getId());
    }

    @Override
    public Result<Boolean> deleteSample(Long id) {
        return Result.success(removeById(id));
    }

    @Override
    public Result<List<SoilStatVO>> statByAdmin() {
        return Result.success(soilDataMapper.countByAdmin());
    }

    @Override
    public Result<List<SoilStatVO>> statPhDistribution() {
        return Result.success(soilDataMapper.statPhDistribution());
    }

    @Override
    public Result<List<SoilStatVO>> statOrganicMatterDistribution() {
        return Result.success(soilDataMapper.statOrganicMatterDistribution());
    }

    @Override
    public Result<List<SoilStatVO>> statAcidSoil(BigDecimal phThreshold,
                                                  BigDecimal minLng, BigDecimal maxLng,
                                                  BigDecimal minLat, BigDecimal maxLat) {
        if (phThreshold == null) {
            phThreshold = new BigDecimal("5.5");
        }
        return Result.success(soilDataMapper.statAcidSoil(phThreshold, minLng, maxLng, minLat, maxLat));
    }

    @Override
    public Result<Map<String, Object>> dashboard() {
        List<SoilStatVO> soilTypeStats = soilDataMapper.countBySoilType();
        List<SoilStatVO> adminStats = soilDataMapper.countByAdmin();
        List<SoilStatVO> phStats = soilDataMapper.statPhDistribution();
        List<SoilStatVO> omStats = soilDataMapper.statOrganicMatterDistribution();
        List<SoilStatVO> acidStats = soilDataMapper.statAcidSoil(
                new BigDecimal("5.5"), null, null, null, null);

        Map<String, Object> dashboard = Map.of(
                "soilTypeStats", soilTypeStats,
                "adminStats", adminStats,
                "phStats", phStats,
                "organicMatterStats", omStats,
                "acidSoilStats", acidStats
        );

        return Result.success(dashboard);
    }

    @Override
    public Result<Map<String, Object>> summary() {
        Map<String, Object> row = soilDataMapper.selectSummary();
        if (row == null) {
            row = Map.of(
                    "totalCount", 0,
                    "adminCount", 0,
                    "soilTypeCount", 0,
                    "avgPh", null,
                    "avgOrganicMatter", null
            );
        }
        return Result.success(row);
    }

}
