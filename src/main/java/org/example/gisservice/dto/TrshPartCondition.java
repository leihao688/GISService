package org.example.gisservice.dto;

import lombok.Data;

/**
 * 动态查询条件
 */
@Data
public class TrshPartCondition {

    /** 字段名（英文） */
    private String field;

    /** 操作符：eq, ne, gt, gte, lt, lte, like */
    private String operator;

    /** 字段值 */
    private String value;

    /** 数据库列名（服务层填充） */
    private String column;

    /** SQL 操作符（服务层填充） */
    private String sqlOperator;

    /** 是否数值型字段（服务层填充） */
    private Boolean numeric;
}
