package org.example.gisservice.config;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.UserDTO;
import org.example.gisservice.entity.User;
import org.example.gisservice.mapper.UserMapper;
import org.example.gisservice.util.JwtUtil;
import org.example.gisservice.util.UserHolder;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.Collections;
import java.util.concurrent.TimeUnit;

import static org.example.gisservice.util.RedisConstants.LOGIN_USER_KEY;
import static org.example.gisservice.util.RedisConstants.LOGIN_USER_TTL;

@Slf4j
@Component
@RequiredArgsConstructor
public class JwtAuthenticationFilter extends OncePerRequestFilter {

    private final StringRedisTemplate stringRedisTemplate;
    private final JwtUtil jwtUtil;
    private final UserMapper userMapper;

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain filterChain)
            throws ServletException, IOException {
        String authHeader = request.getHeader("Authorization");
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            filterChain.doFilter(request, response);
            return;
        }

        String token = authHeader.substring(7);
        try {
            // 解析 JWT 获取用户信息（不检查过期，以 Redis TTL 为准）
            String phone = jwtUtil.getPhoneFromToken(token);
            String redisToken = stringRedisTemplate.opsForValue().get(LOGIN_USER_KEY + phone);
            if (redisToken == null || !redisToken.equals(token)) {
                filterChain.doFilter(request, response);
                return;
            }

            Long userId = jwtUtil.getUserIdFromToken(token);
            User user = userMapper.selectById(userId);
            if (user == null || user.getStatus() != 1) {
                filterChain.doFilter(request, response);
                return;
            }

            // 滑动过期：每次请求刷新 Redis 中 token 的有效期
            stringRedisTemplate.expire(LOGIN_USER_KEY + phone, LOGIN_USER_TTL, TimeUnit.HOURS);

            UserDTO userDTO = new UserDTO();
            userDTO.setId(user.getId());
            userDTO.setPhone(user.getPhone());
            userDTO.setNickname(user.getNickname());
            userDTO.setRole(1);
            UserHolder.setUser(userDTO);

            UsernamePasswordAuthenticationToken authentication = new UsernamePasswordAuthenticationToken(userDTO, null,
                    Collections.singletonList(new SimpleGrantedAuthority("ROLE_" + user.getRole())));
            SecurityContextHolder.getContext().setAuthentication(authentication);
        } catch (Exception e) {
            log.debug("JWT璁よ瘉澶辫触: {}", e.getMessage());
        }

        filterChain.doFilter(request, response);
        UserHolder.removeUser();
    }
}