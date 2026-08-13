package org.example.gisservice.vo;

import lombok.Data;
import java.util.Map;

@Data
public class BufferResultVO {
    private Long plotId;              // 地块ID
    private String plotName;          // 地块名称
    private Double bufferDistance;    // 缓冲距离（米）
    private String bufferGeometryWKT; // 缓冲区几何 WKT格式
    private Map<String, Object> properties; // 地块属性信息
}
