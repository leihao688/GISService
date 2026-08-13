package org.example.gisservice.dto;

import jakarta.validation.constraints.NotBlank;
import lombok.Data;

import java.math.BigDecimal;

@Data
public class QueryRecordDTO {

    /** 查询记录名称（可选，默认自动生成） */
    private String recordName;

    /** 数据源：trsh_part / soil_data */
    @NotBlank(message = "数据源不能为空")
    private String source;

    /** 查询条件 JSON 字符串 */
    @NotBlank(message = "查询条件不能为空")
    private String queryParams;

    /** 查询结果条数 */
    private Integer resultCount;

    /** 结果总面积（km²） */
    private BigDecimal totalArea;
}
