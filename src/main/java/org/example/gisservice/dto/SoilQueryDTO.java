package org.example.gisservice.dto;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class SoilQueryDTO {

    private String plotCode;
    private String plotName;
    private String adminCode;
    private String soilType;
    private BigDecimal phMin;
    private BigDecimal phMax;
    private BigDecimal organicMatterMin;
    private BigDecimal organicMatterMax;
    private BigDecimal minLng;
    private BigDecimal maxLng;
    private BigDecimal minLat;
    private BigDecimal maxLat;
    private Integer page = 1;
    private Integer size = 10;
}
