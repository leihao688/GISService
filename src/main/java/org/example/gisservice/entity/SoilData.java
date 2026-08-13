package org.example.gisservice.entity;

import com.baomidou.mybatisplus.annotation.*;
import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
@TableName("soil_data")
public class SoilData {

    @TableId(type = IdType.AUTO)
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

    @TableLogic
    private Integer deleted;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createTime;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updateTime;
}
