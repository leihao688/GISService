package org.example.gisservice.vo;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class SoilStatVO {
    private String label;
    private BigDecimal value;
    private String unit;
    private Long count;
    private BigDecimal totalArea;
}
