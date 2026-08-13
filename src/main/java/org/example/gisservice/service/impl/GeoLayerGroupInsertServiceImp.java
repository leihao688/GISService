package org.example.gisservice.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import cn.hutool.core.bean.BeanUtil;
import org.example.gisservice.entity.GeoLayerGroup;
import org.example.gisservice.mapper.GeoLayerGroupMapper;
import org.example.gisservice.service.GeoLayerGroupInsertService;
import org.springframework.stereotype.Service;

@Service
public class GeoLayerGroupInsertServiceImp extends ServiceImpl<GeoLayerGroupMapper, GeoLayerGroup>
        implements GeoLayerGroupInsertService {

    @Override
    public void upsert(GeoLayerGroup entity, boolean overwrite) {
        GeoLayerGroup existing = getOne(
                new QueryWrapper<GeoLayerGroup>().eq("code", entity.getCode()));
        if (existing == null) {
            save(entity);
            return;
        }
        if (!overwrite) return; // 跳过
        // 覆盖：保留 id，更新其他字段
        entity.setId(existing.getId());
        BeanUtil.copyProperties(entity, existing, "id", "createdAt");
        updateById(existing);
    }
}
