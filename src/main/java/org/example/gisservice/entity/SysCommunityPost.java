package org.example.gisservice.entity;

import com.baomidou.mybatisplus.annotation.*;
import lombok.Data;

import java.time.LocalDateTime;

@Data
@TableName("sys_community_post")
public class SysCommunityPost {

    @TableId(type = IdType.AUTO)
    private Long id;

    /** 发布用户ID */
    private Long userId;

    /** 作者显示名 */
    private String author;

    /** 内容 */
    private String content;

    /** 点赞数 */
    private Integer likes;

    /** 回复数 */
    private Integer comments;

    /** 状态: 1正常 0已删除 */
    private Integer status;

    @TableField(fill = FieldFill.INSERT)
    private LocalDateTime createdAt;

    @TableField(fill = FieldFill.INSERT_UPDATE)
    private LocalDateTime updatedAt;
}
