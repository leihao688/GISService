package org.example.gisservice.vo;

import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class QueryRecordVO {

    private Long id;
    private Long userId;
    private String recordName;
    private String source;
    private String queryParams;
    private Integer resultCount;
    private BigDecimal totalArea;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;

    /** 数据源中文 */
    public String getSourceText() {
        return "trsh_part".equals(source) ? "土壤普查数据" : "soil_data".equals(source) ? "土壤样点数据" : source;
    }
}
