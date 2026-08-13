package org.example.gisservice.entity;

import com.baomidou.mybatisplus.annotation.*;
import lombok.Data;

import java.time.LocalDateTime;

@Data
@TableName(value = "sys_announcement", autoResultMap = true)
public class SysAnnouncement {

    @TableId(type = IdType.AUTO)
    private Long id;

    /** 标题 */
    private String title;

    /** 描述/副标题 */
    private String description;

    /** 标签(公告/活动等) */
    private String tag;

    /** 背景色 */
    private String color;

    /** 排序号 */
    private Integer sortOrder;

    /** 状态:1启用 0禁用 */
    private Integer status;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createdAt;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updatedAt;
}
