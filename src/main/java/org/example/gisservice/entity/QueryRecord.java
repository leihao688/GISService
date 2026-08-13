package org.example.gisservice.entity;

import com.baomidou.mybatisplus.annotation.*;
import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
@TableName(value = "query_record", autoResultMap = true)
public class QueryRecord {

    @TableId(type = IdType.AUTO)
    private Long id;

    /** 用户ID */
    private Long userId;

    /** 查询记录名称（用户可自定义） */
    private String recordName;

    /** 数据源：trsh_part / soil_data */
    private String source;

    /** 查询条件 JSON 字符串 */
    private String queryParams;

    /** 查询结果条数 */
    private Integer resultCount;

    /** 结果总面积（km²） */
    private BigDecimal totalArea;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createdAt;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updatedAt;
}
