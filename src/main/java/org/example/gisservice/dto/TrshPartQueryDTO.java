package org.example.gisservice.dto;

import lombok.Data;

import java.math.BigDecimal;
import java.util.List;

/**
 * 土壤普查数据查询 DTO
 */
@Data
public class TrshPartQueryDTO {

    private String provinceName;
    private String cityName;
    private String countyName;
    private String soilGroup;       // 土类名称
    private String soilSubgroup;    // 亚类名称
    private BigDecimal phMin;
    private BigDecimal phMax;
    private BigDecimal organicMatterMin;
    private BigDecimal organicMatterMax;

    /** 动态查询条件 */
    private List<TrshPartCondition> conditions;

    private Integer page = 1;
    private Integer size = 10;
}
