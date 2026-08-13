package org.example.gisservice.controller;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.SysCommunityPost;
import org.example.gisservice.service.SysCommunityPostService;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@Slf4j
@RestController
@RequestMapping("/api/sys/community")
@RequiredArgsConstructor
public class SysCommunityPostController {

    private final SysCommunityPostService communityPostService;

    /** 帖子列表 */
    @GetMapping("/list")
    public Result<List<SysCommunityPost>> list() {
        return communityPostService.listActive();
    }

    /** 发布帖子 */
    @PostMapping("/create")
    public Result<SysCommunityPost> create(@RequestBody Map<String, String> body) {
        Long userId = body.containsKey("userId") ? Long.parseLong(body.get("userId")) : null;
        String author = body.getOrDefault("author", "匿名用户");
        String content = body.get("content");
        return communityPostService.create(userId, author, content);
    }

    /** 删除帖子 */
    @DeleteMapping("/{id}")
    public Result<Boolean> delete(@PathVariable Long id,
                                  @RequestParam(required = false) Long userId) {
        return communityPostService.deleteById(id, userId);
    }

    /** 点赞 */
    @PostMapping("/{id}/like")
    public Result<Integer> like(@PathVariable Long id) {
        return communityPostService.toggleLike(id);
    }
}
