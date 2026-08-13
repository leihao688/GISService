package org.example.gisservice;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * 数字土壤 WebGIS 应用
 *
 * 架构说明：
 * - Service 层：UserService/SoilDataService 接口 + ServiceImpl 实现
 * - Redis 使用 StringRedisTemplate 自动注入
 * - 验证码通过 Util/CodeUtil 管理
 * - JWT Token 通过 Util/JwtUtil 管理
 * - ThreadLocal 通过 Util/UserHolder 管理
 */
@SpringBootApplication
public class GisServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(GisServiceApplication.class, args);
    }
}
