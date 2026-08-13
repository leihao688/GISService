package org.example.gisservice.service;

import com.baomidou.mybatisplus.extension.service.IService;
import org.example.gisservice.entity.GeoLayerGroup;

public interface GeoLayerGroupInsertService extends IService<GeoLayerGroup> {
    /**
     * 按 code upsert（已存在则更新；不存在则插入）
     * @param overwrite 为 true 时强制覆盖；false 时仅插入新记录
     */
    void upsert(GeoLayerGroup entity, boolean overwrite);
}
