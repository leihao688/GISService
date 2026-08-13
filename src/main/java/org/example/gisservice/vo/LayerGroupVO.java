package org.example.gisservice.vo;

import lombok.Data;

import java.math.BigDecimal;
import java.util.List;

@Data
public class LayerGroupVO {
    private Long id;
    private String code;
    private String name;
    private String color;
    private String workspace;
    private String layerName;
    private String sldUrl;
    private BigDecimal centerLng;
    private BigDecimal centerLat;
    private Integer zoom;
    private String description;

    /** 解析后的图例（label + color） */
    private List<LegendItem> legend;
}
