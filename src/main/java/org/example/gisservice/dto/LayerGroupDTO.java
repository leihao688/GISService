package org.example.gisservice.dto;

import jakarta.validation.constraints.NotBlank;
import lombok.Data;

import java.math.BigDecimal;

@Data
public class LayerGroupDTO {

    @NotBlank(message = "编码不能为空")
    private String code;

    @NotBlank(message = "名称不能为空")
    private String name;

    private String color;

    @NotBlank(message = "workspace 不能为空")
    private String workspace;

    @NotBlank(message = "图层名不能为空")
    private String layerName;

    /** SLD 风格 URL（GeoServer REST） */
    private String sldUrl;

    /** SLD XML 内容（LLM 上传） */
    private String sldContent;

    private BigDecimal centerLng;
    private BigDecimal centerLat;
    private Integer zoom;
    private Integer sortOrder;
    private Integer isActive;
    private String description;
}
