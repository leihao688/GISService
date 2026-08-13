package org.example.gisservice.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.SysCommunityPost;
import org.example.gisservice.mapper.SysCommunityPostMapper;
import org.example.gisservice.service.SysCommunityPostService;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;

@Slf4j
@Service
@RequiredArgsConstructor
public class SysCommunityPostServiceImp extends ServiceImpl<SysCommunityPostMapper, SysCommunityPost>
        implements SysCommunityPostService {

    @Override
    public Result<List<SysCommunityPost>> listActive() {
        LambdaQueryWrapper<SysCommunityPost> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(SysCommunityPost::getStatus, 1)
                .orderByDesc(SysCommunityPost::getCreatedAt);
        List<SysCommunityPost> list = this.list(wrapper);
        return Result.success(list);
    }

    @Override
    public Result<SysCommunityPost> create(Long userId, String author, String content) {
        if (content == null || content.trim().isEmpty()) {
            return Result.error("内容不能为空");
        }
        if (content.length() > 500) {
            return Result.error("内容不超过500字");
        }
        SysCommunityPost post = new SysCommunityPost();
        post.setUserId(userId != null ? userId : 0L);
        post.setAuthor(author != null ? author : "匿名用户");
        post.setContent(content.trim());
        post.setLikes(0);
        post.setComments(0);
        post.setStatus(1);
        post.setCreatedAt(LocalDateTime.now());
        post.setUpdatedAt(LocalDateTime.now());
        this.save(post);
        log.info("用户 {} 发布社区帖子: id={}", author, post.getId());
        return Result.success(post);
    }

    @Override
    public Result<Boolean> deleteById(Long id, Long userId) {
        SysCommunityPost post = this.getById(id);
        if (post == null) {
            return Result.error("帖子不存在");
        }
        // 简单校验：非管理员只能删自己的（后续可加权限判断）
        if (userId != null && !userId.equals(0L) && !post.getUserId().equals(userId)) {
            return Result.error("无权删除此帖子");
        }
        this.lambdaUpdate()
                .eq(SysCommunityPost::getId, id)
                .set(SysCommunityPost::getStatus, 0)
                .update();
        log.info("删除社区帖子: id={}", id);
        return Result.success(true);
    }

    @Override
    public Result<Integer> toggleLike(Long id) {
        SysCommunityPost post = this.getById(id);
        if (post == null) {
            return Result.error("帖子不存在");
        }
        // 点赞+1（简化：不记录谁点过，每次调用都+1）
        int newLikes = (post.getLikes() == null ? 0 : post.getLikes()) + 1;
        this.lambdaUpdate()
                .eq(SysCommunityPost::getId, id)
                .set(SysCommunityPost::getLikes, newLikes)
                .update();
        return Result.success(newLikes);
    }
}
