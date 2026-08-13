package org.example.gisservice.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.SysNews;
import org.example.gisservice.mapper.SysNewsMapper;
import org.example.gisservice.service.SysNewsService;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.concurrent.TimeUnit;

import static org.example.gisservice.util.RedisConstants.NEWS_DETAIL_KEY_PREFIX;
import static org.example.gisservice.util.RedisConstants.NEWS_LIST_KEY;
import static org.example.gisservice.util.RedisConstants.NEWS_TTL_MINUTES;

@Slf4j
@Service
@RequiredArgsConstructor
public class SysNewsServiceImp extends ServiceImpl<SysNewsMapper, SysNews> implements SysNewsService {

    private final StringRedisTemplate stringRedisTemplate;
    private final ObjectMapper objectMapper;

    @Override
    public Result<List<SysNews>> listActive() {
        // 1. 先查 Redis 缓存
        String cached = stringRedisTemplate.opsForValue().get(NEWS_LIST_KEY);
        if (cached != null) {
            try {
                List<SysNews> list = objectMapper.readValue(cached,
                        objectMapper.getTypeFactory().constructCollectionType(List.class, SysNews.class));
                log.info("资讯列表命中 Redis 缓存");
                return Result.success(list);
            } catch (JsonProcessingException e) {
                log.warn("资讯列表缓存反序列化失败，重新查询", e);
                stringRedisTemplate.delete(NEWS_LIST_KEY);
            }
        }

        // 2. 缓存未命中，查数据库
        LambdaQueryWrapper<SysNews> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(SysNews::getStatus, 1)
                .orderByAsc(SysNews::getSortOrder);
        List<SysNews> list = this.list(wrapper);

        // 3. 写入 Redis 缓存（10 分钟过期）
        try {
            String json = objectMapper.writeValueAsString(list);
            stringRedisTemplate.opsForValue().set(NEWS_LIST_KEY, json,
                    NEWS_TTL_MINUTES, TimeUnit.MINUTES);
            log.info("资讯列表已写入 Redis 缓存，TTL={}分钟", NEWS_TTL_MINUTES);
        } catch (JsonProcessingException e) {
            log.warn("资讯列表写入 Redis 缓存失败", e);
        }

        return Result.success(list);
    }

    @Override
    public Result<SysNews> getByIdWithView(Long id) {
        String cacheKey = NEWS_DETAIL_KEY_PREFIX + id;

        // 1. 先查 Redis 缓存
        String cached = stringRedisTemplate.opsForValue().get(cacheKey);
        if (cached != null) {
            try {
                SysNews news = objectMapper.readValue(cached, SysNews.class);
                log.info("资讯详情命中 Redis 缓存: id={}", id);

                // 浏览量+1（数据库更新）
                this.lambdaUpdate()
                        .eq(SysNews::getId, id)
                        .setSql("view_count = view_count + 1")
                        .update();
                news.setViewCount((news.getViewCount() == null ? 0 : news.getViewCount()) + 1);

                return Result.success(news);
            } catch (JsonProcessingException e) {
                log.warn("资讯详情缓存反序列化失败，重新查询", e);
                stringRedisTemplate.delete(cacheKey);
            }
        }

        // 2. 缓存未命中，查数据库
        SysNews news = this.getById(id);
        if (news == null) {
            return Result.error("资讯不存在");
        }

        // 浏览量+1
        this.lambdaUpdate()
                .eq(SysNews::getId, id)
                .setSql("view_count = view_count + 1")
                .update();
        news.setViewCount((news.getViewCount() == null ? 0 : news.getViewCount()) + 1);

        // 3. 写入 Redis 缓存（10 分钟过期）
        try {
            String json = objectMapper.writeValueAsString(news);
            stringRedisTemplate.opsForValue().set(cacheKey, json,
                    NEWS_TTL_MINUTES, TimeUnit.MINUTES);
            log.info("资讯详情已写入 Redis 缓存: id={}, TTL={}分钟", id, NEWS_TTL_MINUTES);
        } catch (JsonProcessingException e) {
            log.warn("资讯详情写入 Redis 缓存失败", e);
        }

        return Result.success(news);
    }
}
