package org.example.gisservice.vo;

import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class SoilDataVO {
    private Long id;
    private String plotCode;
    private String plotName;
    private String adminCode;
    private String adminName;
    private String soilType;
    private BigDecimal ph;
    private BigDecimal organicMatter;
    private BigDecimal nitrogen;
    private BigDecimal phosphorus;
    private BigDecimal potassium;
    private BigDecimal area;
    private BigDecimal longitude;
    private BigDecimal latitude;
    private String remark;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
