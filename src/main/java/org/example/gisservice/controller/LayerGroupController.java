package org.example.gisservice.controller;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.LayerGroupDTO;
import org.example.gisservice.dto.Result;
import org.example.gisservice.service.GeoserverSyncService;
import org.example.gisservice.service.LayerGroupService;
import org.example.gisservice.vo.LayerGroupVO;
import org.example.gisservice.vo.LegendItem;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/**
 * 图层组管理 Controller
 * - 公开接口（无需鉴权）：/api/geo/layer-groups/active
 * - 管理接口（需鉴权）：/api/geo/layer-groups/**
 */
@Slf4j
@RestController
@RequestMapping("/api/geo/layer-groups")
@RequiredArgsConstructor
public class LayerGroupController {

    private final LayerGroupService layerGroupService;
    private final GeoserverSyncService geoserverSyncService;

    /** 公开：返回所有启用的图层组（前端地图使用） */
    @GetMapping("/active")
    public Result<List<LayerGroupVO>> listActive() {
        return layerGroupService.listActive();
    }

    /** 公开：详情 */
    @GetMapping("/{id}")
    public Result<LayerGroupVO> detail(@PathVariable Long id) {
        return layerGroupService.detail(id);
    }

    /** 公开：解析 SLD XML（不依赖入库） */
    @PostMapping("/parse-sld")
    public Result<List<LegendItem>> parseSld(@RequestBody Map<String, String> body) {
        String sldXml = body.get("sld");
        return layerGroupService.parseSldContent(sldXml);
    }

    /** 管理：全量列表（含未启用） */
    @GetMapping
    public Result<List<LayerGroupVO>> listAll() {
        return layerGroupService.listAll();
    }

    /** 管理：新增 */
    @PostMapping
    public Result<Void> create(@RequestBody LayerGroupDTO dto) {
        return layerGroupService.create(dto);
    }

    /** 管理：更新 */
    @PutMapping("/{id}")
    public Result<Void> update(@PathVariable Long id, @RequestBody LayerGroupDTO dto) {
        return layerGroupService.update(id, dto);
    }

    /** 管理：删除 */
    @DeleteMapping("/{id}")
    public Result<Void> delete(@PathVariable Long id) {
        return layerGroupService.delete(id);
    }

    /**
     * 管理：从 GeoServer REST API 同步所有图层组 + SLD 到数据库
     * @param overwrite true=覆盖已有；false=仅新增
     */
    @PostMapping("/sync-from-geoserver")
    public Result<GeoserverSyncService.SyncResult> syncFromGeoserver(
            @RequestParam(defaultValue = "false") boolean overwrite) {
        return geoserverSyncService.syncFromGeoserver(overwrite);
    }
}
