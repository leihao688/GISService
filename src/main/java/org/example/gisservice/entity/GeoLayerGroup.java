package org.example.gisservice.entity;

import com.baomidou.mybatisplus.annotation.*;
import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
@TableName("geo_layer_group")
public class GeoLayerGroup {

    @TableId(type = IdType.AUTO)
    private Long id;

    /** 唯一编码 */
    private String code;

    /** 显示名 */
    private String name;

    /** 列表前小圆点颜色 */
    private String color;

    /** GeoServer workspace */
    private String workspace;

    /** GeoServer 图层名（不含 workspace 前缀） */
    private String layerName;

    /** SLD 样式文件 URL（GeoServer REST） */
    private String sldUrl;

    /** SLD XML 内容（LLM 上传后保存） */
    private String sldContent;

    /** 默认中心经度 */
    private BigDecimal centerLng;

    /** 默认中心纬度 */
    private BigDecimal centerLat;

    /** 默认缩放 */
    private Integer zoom;

    /** 显示顺序 */
    private Integer sortOrder;

    /** 是否启用 */
    private Integer isActive;

    /** 描述 */
    private String description;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createdAt;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updatedAt;
}
