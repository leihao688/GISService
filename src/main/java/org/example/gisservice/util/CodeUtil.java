package org.example.gisservice.util;

import cn.hutool.core.util.RandomUtil;
import lombok.RequiredArgsConstructor;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;

import java.util.concurrent.TimeUnit;

import static org.example.gisservice.util.RedisConstants.CODE_EXPIRE_MINUTES;
import static org.example.gisservice.util.RedisConstants.CODE_KEY_PREFIX;

@Component
@RequiredArgsConstructor
public class CodeUtil {

    private final StringRedisTemplate stringRedisTemplate;

    public void sendCode(String phone) {
        String code = RandomUtil.randomNumbers(6);
        stringRedisTemplate.opsForValue().set(
                CODE_KEY_PREFIX + phone,
                code,
                CODE_EXPIRE_MINUTES,
                TimeUnit.MINUTES
        );
    }

    public boolean verifyCode(String phone, String code) {
        String key = CODE_KEY_PREFIX + phone;
        String storedCode = stringRedisTemplate.opsForValue().get(key);
        if (storedCode == null || !storedCode.equals(code)) {
            return false;
        }
        stringRedisTemplate.delete(key);
        return true;
    }

    public boolean isCodeExists(String phone) {
        return Boolean.TRUE.equals(stringRedisTemplate.hasKey(CODE_KEY_PREFIX + phone));
    }

    public Long getCodeExpireTime(String phone) {
        return stringRedisTemplate.getExpire(CODE_KEY_PREFIX + phone, TimeUnit.SECONDS);
    }
}