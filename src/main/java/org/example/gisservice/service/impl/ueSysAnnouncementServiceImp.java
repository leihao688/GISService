package org.example.gisservice.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.SysAnnouncement;
import org.example.gisservice.mapper.SysAnnouncementMapper;
import org.example.gisservice.service.SysAnnouncementService;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.concurrent.TimeUnit;

import static org.example.gisservice.util.RedisConstants.ANNOUNCEMENT_LIST_KEY;
import static org.example.gisservice.util.RedisConstants.ANNOUNCEMENT_TTL_MINUTES;

@Slf4j
@Service
@RequiredArgsConstructor
public class ueSysAnnouncementServiceImp extends ServiceImpl<SysAnnouncementMapper, SysAnnouncement>
        implements SysAnnouncementService {

    private final StringRedisTemplate stringRedisTemplate;
    private final ObjectMapper objectMapper;

    @Override
    public Result<List<SysAnnouncement>> listActive() {
        // 1. 先查 Redis 缓存
        String cached = stringRedisTemplate.opsForValue().get(ANNOUNCEMENT_LIST_KEY);
        if (cached != null) {
            try {
                List<SysAnnouncement> list = objectMapper.readValue(cached,
                        objectMapper.getTypeFactory().constructCollectionType(List.class, SysAnnouncement.class));
                log.info("公告列表命中 Redis 缓存");
                return Result.success(list);
            } catch (JsonProcessingException e) {
                log.warn("公告缓存反序列化失败，重新查询", e);
                stringRedisTemplate.delete(ANNOUNCEMENT_LIST_KEY);
            }
        }

        // 2. 缓存未命中，查数据库
        LambdaQueryWrapper<SysAnnouncement> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(SysAnnouncement::getStatus, 1)
                .orderByAsc(SysAnnouncement::getSortOrder);
        List<SysAnnouncement> list = this.list(wrapper);

        // 3. 写入 Redis 缓存（10 分钟过期）
        try {
            String json = objectMapper.writeValueAsString(list);
            stringRedisTemplate.opsForValue().set(ANNOUNCEMENT_LIST_KEY, json,
                    ANNOUNCEMENT_TTL_MINUTES, TimeUnit.MINUTES);
            log.info("公告列表已写入 Redis 缓存，TTL={}分钟", ANNOUNCEMENT_TTL_MINUTES);
        } catch (JsonProcessingException e) {
            log.warn("公告列表写入 Redis 缓存失败", e);
        }

        return Result.success(list);
    }
}
