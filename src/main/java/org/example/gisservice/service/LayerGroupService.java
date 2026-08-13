package org.example.gisservice.service;

import com.baomidou.mybatisplus.extension.service.IService;
import org.example.gisservice.dto.LayerGroupDTO;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.GeoLayerGroup;
import org.example.gisservice.vo.LayerGroupVO;

import java.util.List;

public interface LayerGroupService extends IService<GeoLayerGroup> {

    /** 公开接口：返回所有启用的图层组（带图例） */
    Result<List<LayerGroupVO>> listActive();

    /** 公开接口：根据 id 查详情 */
    Result<LayerGroupVO> detail(Long id);

    /** 管理接口：全量列表（含未启用） */
    Result<List<LayerGroupVO>> listAll();

    /** 管理接口：新增 */
    Result<Void> create(LayerGroupDTO dto);

    /** 管理接口：更新 */
    Result<Void> update(Long id, LayerGroupDTO dto);

    /** 管理接口：删除 */
    Result<Void> delete(Long id);

    /** 上传 SLD 内容：解析后回填图例 */
    Result<List<org.example.gisservice.vo.LegendItem>> parseSld(String sldXml);

    /** 公开接口：直接根据 SLD XML 解析出图例（不需要先入库） */
    Result<List<org.example.gisservice.vo.LegendItem>> parseSldContent(String sldXml);
}
