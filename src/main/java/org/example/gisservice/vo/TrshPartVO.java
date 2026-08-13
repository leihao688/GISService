package org.example.gisservice.vo;

import lombok.Data;

import java.math.BigDecimal;

/**
 * 土壤普查数据 VO（精简版，只返回关键字段给前端）
 */
@Data
public class TrshPartVO {

    private Long gid;

    // 行政区划
    private String provinceName;
    private String cityName;
    private String countyName;
    private String townName;

    // 土壤分类
    private String landTypeName;
    private String provinceSoilGroup;
    private String provinceSoilSubgroup;
    private String provinceSoilName;
    private String textureIntl;

    // 养分（关键指标）
    private BigDecimal organicMatter;
    private BigDecimal totalNitrogen;
    private BigDecimal availablePhosphorus;
    private BigDecimal availablePotassium;
    private BigDecimal cec;

    // pH 酸化
    private BigDecimal ph2016;
    private BigDecimal ph2008;
    private BigDecimal ph1982;
    private BigDecimal phChange8216;
    private String acidZone;

    // 物理
    private BigDecimal topsoilThickness;
    private BigDecimal bulkDensity;
    private BigDecimal silt;
    private BigDecimal clay;
    private BigDecimal gravel;

    // 地形
    private BigDecimal slope;
    private BigDecimal elevation;
    private String landform;

    // 气候
    private BigDecimal annualTemp;
    private BigDecimal annualPrecipitation;
    private String climateZone;

    // 面积
    private BigDecimal fArea;
    private BigDecimal adjustedArea2016;
    private BigDecimal unitArea;

    // 空间信息（WGS84 中心点 + WKT）
    private BigDecimal centerLng;
    private BigDecimal centerLat;
    private String geomWKT;


    // 施肥
    private BigDecimal limeAmount;
    private String limeZone;
    private BigDecimal nitrogenFertilizer;
    private BigDecimal phosphorusFertilizer;

    // 灌溉
    private String irrigation;
}
