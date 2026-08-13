package org.example.gisservice.service;

import com.baomidou.mybatisplus.extension.service.IService;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.SysCommunityPost;

import java.util.List;

/**
 * 社区讨论帖子服务
 */
public interface SysCommunityPostService extends IService<SysCommunityPost> {

    /** 查询帖子列表（按时间倒序） */
    Result<List<SysCommunityPost>> listActive();

    /** 发布帖子 */
    Result<SysCommunityPost> create(Long userId, String author, String content);

    /** 删除帖子（逻辑删除） */
    Result<Boolean> deleteById(Long id, Long userId);

    /** 点赞/取消点赞 */
    Result<Integer> toggleLike(Long id);
}
