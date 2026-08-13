package org.example.gisservice.entity;

import com.baomidou.mybatisplus.annotation.*;
import lombok.Data;

import java.time.LocalDateTime;

@Data
@TableName(value = "sys_news", autoResultMap = true)
public class SysNews {

    @TableId(type = IdType.AUTO)
    private Long id;

    /** 标题 */
    private String title;

    /** 摘要 */
    private String summary;

    /** 正文内容 */
    private String content;

    /** 标签(政策/科研/技术/动态) */
    private String tag;

    /** 来源 */
    private String source;

    /** 外链按钮文字 */
    private String linkLabel;

    /** 外链地址 */
    private String linkUrl;

    /** 封面图 */
    private String coverUrl;

    /** 排序号 */
    private Integer sortOrder;

    /** 状态:1启用 0禁用 */
    private Integer status;

    /** 浏览次数 */
    private Integer viewCount;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createdAt;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updatedAt;
}
