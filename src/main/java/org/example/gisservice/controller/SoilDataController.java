package org.example.gisservice.controller;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.dto.SoilQueryDTO;
import org.example.gisservice.entity.SoilData;
import org.example.gisservice.service.SoilDataService;
import org.example.gisservice.vo.SoilDataVO;
import org.example.gisservice.vo.SoilStatVO;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

@Slf4j
@RestController
@RequestMapping("/api/soil")
@RequiredArgsConstructor
public class SoilDataController {

    private final SoilDataService soilDataService;

    @PostMapping("/query")
    public Result<Page<SoilDataVO>> query(@RequestBody SoilQueryDTO dto) {
        log.info("鍦熷￥鏁版嵁鏌ヨ");
        return soilDataService.queryPage(dto);
    }

    @PostMapping("/add")
    public Result<Long> add(@RequestBody SoilData soilData) {
        return soilDataService.addSample(soilData);
    }

    @DeleteMapping("/{id}")
    public Result<Boolean> delete(@PathVariable Long id) {
        return soilDataService.deleteSample(id);
    }

    @GetMapping("/stat/soil-type")
    public Result<List<SoilStatVO>> statBySoilType() {
        return soilDataService.statBySoilType();
    }

    @GetMapping("/stat/admin")
    public Result<List<SoilStatVO>> statByAdmin() {
        return soilDataService.statByAdmin();
    }

    @GetMapping("/stat/ph")
    public Result<List<SoilStatVO>> statPhDistribution() {
        return soilDataService.statPhDistribution();
    }

    @GetMapping("/stat/organic-matter")
    public Result<List<SoilStatVO>> statOrganicMatterDistribution() {
        return soilDataService.statOrganicMatterDistribution();
    }

    @GetMapping("/stat/acid")
    public Result<List<SoilStatVO>> statAcidSoil(
            @RequestParam(required = false, defaultValue = "5.5") BigDecimal phThreshold,
            @RequestParam(required = false) BigDecimal minLng,
            @RequestParam(required = false) BigDecimal maxLng,
            @RequestParam(required = false) BigDecimal minLat,
            @RequestParam(required = false) BigDecimal maxLat) {
        log.info("閰稿寲鍦熷￥缁熻: ph<{}", phThreshold);
        return soilDataService.statAcidSoil(phThreshold, minLng, maxLng, minLat, maxLat);
    }

    @GetMapping("/dashboard")
    public Result<Map<String, Object>> dashboard() {
        return soilDataService.dashboard();
    }

    @GetMapping("/summary")
    public Result<Map<String, Object>> summary() {
        return soilDataService.summary();
    }
}