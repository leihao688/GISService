package org.example.gisservice.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.math.BigDecimal;

/**
 * 土壤普查地块实体（映射 trsh_part 表）
 * SRID: 21480 (CGCS2000 / 3-degree Gauss-Kruger zone 40)
 */
@Data
@TableName("trsh_part")
public class TrshPart {

    @TableId(type = IdType.AUTO)
    private Long gid;

    private Integer joinCount;
    private Integer targetFid;

    // ========== 行政区划 ==========
    @TableField("省名称")
    private String provinceName;
    @TableField("市名称")
    private String cityName;
    @TableField("县名称")
    private String countyName;
    @TableField("乡名称")
    private String townName;
    @TableField("xiang")
    private String xiang;

    // ========== 土壤分类 ==========
    @TableField("地类名称")
    private String landTypeName;
    @TableField("省土壤代码")
    private String provinceSoilCode;
    @TableField("省土壤名称")
    private String provinceSoilName;
    @TableField("省土类名称")
    private String provinceSoilGroup;
    @TableField("省亚类名称")
    private String provinceSoilSubgroup;
    @TableField("省土属名称")
    private String provinceSoilGenus;
    @TableField("省土种名称")
    private String provinceSoilSpecies;
    @TableField("县土壤代码")
    private String countySoilCode;
    @TableField("国际制质地")
    private String textureIntl;

    // ========== 养分指标 ==========
    @TableField("有机质")
    private BigDecimal organicMatter;
    @TableField("全氮")
    private BigDecimal totalNitrogen;
    @TableField("碱解氮")
    private BigDecimal alkaliNitrogen;
    @TableField("有效磷")
    private BigDecimal availablePhosphorus;
    @TableField("速效钾")
    private BigDecimal availablePotassium;
    @TableField("缓效钾")
    private BigDecimal slowPotassium;
    @TableField("cec")
    private BigDecimal cec;
    @TableField("交换性钙")
    private BigDecimal exchangeableCalcium;
    @TableField("交换性镁")
    private BigDecimal exchangeableMagnesium;
    @TableField("氮肥施用量")
    private BigDecimal nitrogenFertilizer;
    @TableField("磷肥施用量")
    private BigDecimal phosphorusFertilizer;

    // ========== pH 酸化 ==========
    @TableField("降雨ph")
    private BigDecimal rainfallPh;
    @TableField("降水ph")
    private BigDecimal precipitationPh;
    @TableField("\"82ph\"")
    private BigDecimal ph1982;
    @TableField("\"08ph\"")
    private BigDecimal ph2008;
    @TableField("\"16ph\"")
    private BigDecimal ph2016;
    @TableField("\"82pa\"")
    private BigDecimal pa1982;
    @TableField("\"08pa\"")
    private BigDecimal pa2008;
    @TableField("\"16pa\"")
    private BigDecimal pa2016;
    @TableField("\"82_16ph\"")
    private BigDecimal phChange8216;
    @TableField("\"82_16pa\"")
    private BigDecimal paChange8216;
    @TableField("\"82_08\"")
    private BigDecimal phChange8208;
    @TableField("\"08_16\"")
    private BigDecimal phChange0816;
    @TableField("酸化分区")
    private String acidZone;
    @TableField("pa分区8208")
    private String paZone8208;
    @TableField("pa分区0816")
    private String paZone0816;

    // ========== 物理性质 ==========
    @TableField("耕层厚度")
    private BigDecimal topsoilThickness;
    @TableField("耕层厚度1")
    private BigDecimal topsoilThickness1;
    @TableField("耕层厚度2")
    private BigDecimal topsoilThickness2;
    @TableField("障碍层厚度")
    private BigDecimal obstacleLayerThickness;
    @TableField("容重")
    private BigDecimal bulkDensity;
    @TableField("土壤容重")
    private BigDecimal soilBulkDensity;
    @TableField("密度")
    private BigDecimal density;
    @TableField("粉粒")
    private BigDecimal silt;
    @TableField("粘粒")
    private BigDecimal clay;
    @TableField("砂砾")
    private BigDecimal gravel;
    @TableField("耕层含盐量")
    private BigDecimal topsoilSalt;

    // ========== 地形 ==========
    @TableField("坡度")
    private BigDecimal slope;
    @TableField("坡向")
    private String aspect;

    @TableField("海拔")
    private BigDecimal elevation;
    @TableField("海拔分区")
    private String elevationZone;
    @TableField("海拔异常")
    private String elevationAbnormal;
    @TableField("地貌")
    private String landform;
    @TableField("坡度2016")
    private BigDecimal slope2016;
    @TableField("坡向2016")
    private String aspect2016;
    @TableField("gt_10_degr")
    private String gt10Degree;

    // ========== 气候 ==========
    @TableField("年均温")
    private BigDecimal annualTemp;
    @TableField("年降水量")
    private BigDecimal annualPrecipitation;
    @TableField("极端低温jz")
    private BigDecimal extremeLowTemp;
    @TableField("气候带")
    private String climateZone;

    // ========== 生产条件 ==========
    @TableField("灌溉条件")
    private String irrigation;
    @TableField("排涝能力")
    private String drainage;
    @TableField("熟制")
    private String croppingSystem;
    @TableField("道路间距")
    private String roadSpacing;
    @TableField("道路分区")
    private String roadZone;

    // ========== 施肥改良 ==========
    @TableField("石灰用量")
    private BigDecimal limeAmount;
    @TableField("石灰")
    private String lime;
    @TableField("石灰分区")
    private String limeZone;
    @TableField("石灰分区1")
    private String limeZone1;
    @TableField("石灰分区12")
    private String limeZone12;
    @TableField("石灰23")
    private String lime23;

    // ========== 面积 ==========
    @TableField("f_area")
    private BigDecimal fArea;
    @TableField("平差面积16")
    private BigDecimal adjustedArea2016;
    @TableField("单位面积")
    private BigDecimal unitArea;

    // ========== 空间信息（非数据库字段，XML 查询时动态计算） ==========
    @TableField(exist = false)
    private BigDecimal centerLng;
    @TableField(exist = false)
    private BigDecimal centerLat;
    @TableField(exist = false)
    private String geomWKT;


    // ========== 其他 ==========
    @TableField("bsm")
    private String bsm;
    @TableField("bsm1113")
    private String bsm1113;
    @TableField("hb")
    private BigDecimal hb;
    @TableField("xm")
    private BigDecimal xm;
    @TableField("n")
    private BigDecimal n;
    @TableField("p")
    private BigDecimal p;

    /**
     * PostGIS 几何字段（SRID 21480）
     * 不参与 MyBatis-Plus 自动映射，通过 XML 手动处理
     */
    @TableField(exist = false)
    private String geom;
}
