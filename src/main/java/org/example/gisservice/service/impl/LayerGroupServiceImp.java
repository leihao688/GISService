package org.example.gisservice.service.impl;

import cn.hutool.core.bean.BeanUtil;
import cn.hutool.core.util.StrUtil;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import lombok.RequiredArgsConstructor;
import org.example.gisservice.dto.LayerGroupDTO;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.GeoLayerGroup;
import org.example.gisservice.mapper.GeoLayerGroupMapper;
import org.example.gisservice.service.LayerGroupService;
import org.example.gisservice.util.DefaultLegends;
import org.example.gisservice.util.SldLegendParser;
import org.example.gisservice.vo.LayerGroupVO;
import org.example.gisservice.vo.LegendItem;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class LayerGroupServiceImp extends ServiceImpl<GeoLayerGroupMapper, GeoLayerGroup>
        implements LayerGroupService {

    @Override
    public Result<List<LayerGroupVO>> listActive() {
        QueryWrapper<GeoLayerGroup> qw = new QueryWrapper<>();
        qw.eq("is_active", 1).orderByAsc("sort_order", "id");
        List<GeoLayerGroup> list = list(qw);
        return Result.success(list.stream().map(this::toVO).collect(Collectors.toList()));
    }

    @Override
    public Result<LayerGroupVO> detail(Long id) {
        GeoLayerGroup entity = getById(id);
        if (entity == null) return Result.error("图层组不存在");
        return Result.success(toVO(entity));
    }

    @Override
    public Result<List<LayerGroupVO>> listAll() {
        QueryWrapper<GeoLayerGroup> qw = new QueryWrapper<>();
        qw.orderByAsc("sort_order", "id");
        List<GeoLayerGroup> list = list(qw);
        return Result.success(list.stream().map(this::toVO).collect(Collectors.toList()));
    }

    @Override
    @Transactional
    public Result<Void> create(LayerGroupDTO dto) {
        if (StrUtil.isBlank(dto.getCode()) || StrUtil.isBlank(dto.getName())) {
            return Result.error("编码和名称不能为空");
        }
        if (StrUtil.isBlank(dto.getWorkspace()) || StrUtil.isBlank(dto.getLayerName())) {
            return Result.error("workspace 和图层名不能为空");
        }
        Long count = lambdaQuery().eq(GeoLayerGroup::getCode, dto.getCode()).count();
        if (count > 0) return Result.error("编码已存在: " + dto.getCode());

        GeoLayerGroup entity = new GeoLayerGroup();
        BeanUtil.copyProperties(dto, entity, "id", "createdAt", "updatedAt");
        if (entity.getIsActive() == null) entity.setIsActive(1);
        if (entity.getSortOrder() == null) entity.setSortOrder(0);
        save(entity);
        return Result.success();
    }

    @Override
    @Transactional
    public Result<Void> update(Long id, LayerGroupDTO dto) {
        GeoLayerGroup entity = getById(id);
        if (entity == null) return Result.error("图层组不存在");

        // code 唯一性校验（修改时不能与其他记录冲突）
        if (StrUtil.isNotBlank(dto.getCode()) && !dto.getCode().equals(entity.getCode())) {
            Long count = lambdaQuery().eq(GeoLayerGroup::getCode, dto.getCode()).ne(GeoLayerGroup::getId, id).count();
            if (count > 0) return Result.error("编码已被占用: " + dto.getCode());
        }

        BeanUtil.copyProperties(dto, entity, "id", "createdAt", "updatedAt");
        updateById(entity);
        return Result.success();
    }

    @Override
    @Transactional
    public Result<Void> delete(Long id) {
        if (!removeById(id)) return Result.error("图层组不存在");
        return Result.success();
    }

    @Override
    public Result<List<LegendItem>> parseSld(String sldXml) {
        // 兼容旧方法：直接解析
        return Result.success(SldLegendParser.parse(sldXml));
    }

    @Override
    public Result<List<LegendItem>> parseSldContent(String sldXml) {
        return Result.success(SldLegendParser.parse(sldXml));
    }

    /** Entity -> VO 转换：自动解析图例 */
    private LayerGroupVO toVO(GeoLayerGroup entity) {
        LayerGroupVO vo = new LayerGroupVO();
        BeanUtil.copyProperties(entity, vo, "sldContent");
        // 优先用 SLD URL/Content 解析的图例
        List<LegendItem> legend = null;
        if (StrUtil.isNotBlank(entity.getSldContent())) {
            legend = SldLegendParser.parse(entity.getSldContent());
        }
        // SLD 解析为空时回退到内置默认图例
        if (legend == null || legend.isEmpty()) {
            legend = DefaultLegends.get(entity.getCode());
        }
        vo.setLegend(legend);
        return vo;
    }
}
