package org.example.gisservice.service.impl;

import cn.hutool.core.bean.BeanUtil;
import cn.hutool.core.util.RandomUtil;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.*;
import org.example.gisservice.entity.User;
import org.example.gisservice.mapper.UserMapper;
import org.example.gisservice.service.UserService;
import org.example.gisservice.util.CodeUtil;
import org.example.gisservice.util.JwtUtil;
import org.example.gisservice.util.RegexUtils;
import org.example.gisservice.util.UserHolder;
import org.example.gisservice.vo.UserVO;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.concurrent.TimeUnit;

import static org.example.gisservice.util.RedisConstants.LOGIN_USER_KEY;
import static org.example.gisservice.util.RedisConstants.LOGIN_USER_TTL;

@Slf4j
@Service
@RequiredArgsConstructor
public class UserServiceImp extends ServiceImpl<UserMapper, User> implements UserService {

    private final BCryptPasswordEncoder passwordEncoder = new BCryptPasswordEncoder();
    private final JwtUtil jwtUtil;
    private final CodeUtil codeUtil;
    private final StringRedisTemplate stringRedisTemplate;

    @Override
    public Result<String> sendCode(String phone) {
        if (!RegexUtils.isMobile(phone)) return Result.error("手机号格式不正确");
        if (codeUtil.isCodeExists(phone)) {
            Long expireTime = codeUtil.getCodeExpireTime(phone);
            return Result.error("验证码已发送，请" + expireTime + "秒后再试");
        }
        codeUtil.sendCode(phone);
        return Result.success("验证码发送成功");
    }

    @Override
    @Transactional
    public Result<Void> register(UserRegisterDTO dto) {
        String phone = dto.getPhone();
        String code = dto.getCode();
        if (!RegexUtils.isMobile(phone)) return Result.error("手机号格式不正确");
        if (!codeUtil.verifyCode(phone, code)) return Result.error("验证码错误或已过期");

        User existing = query().eq("phone", phone).one();
        if (existing != null) return Result.error("该手机号已注册");

        User user = new User();
        user.setPhone(phone);
        user.setNickname("用户" + RandomUtil.randomNumbers(6));
        user.setPassword(passwordEncoder.encode(dto.getPassword()));
        user.setRole("USER");
        user.setStatus(1);
        user.setGender(0);
        save(user);
        log.info("用户注册成功 - 手机号: {}", phone);
        return Result.success();
    }

    @Override
    public Result<String> loginByPassword(String phone, String password) {
        if (!RegexUtils.isMobile(phone)) return Result.error("手机号格式不正确");
        User user = query().eq("phone", phone).one();
        if (user == null) return Result.error("用户不存在");
        if (!passwordEncoder.matches(password, user.getPassword())) return Result.error("密码错误");

        String token = jwtUtil.generateToken(user.getId(), user.getPhone());
        stringRedisTemplate.opsForValue().set(LOGIN_USER_KEY + phone, token, LOGIN_USER_TTL, TimeUnit.HOURS);
        log.info("密码登录成功 - 手机号: {}", phone);
        return Result.success(token);
    }

    @Override
    public Result<UserVO> getUserInfo() {
        Long userId = UserHolder.getUserId();
        if (userId == null) return Result.error("用户未登录");
        User user = query().eq("id", userId).one();
        return Result.success(BeanUtil.copyProperties(user, UserVO.class));
    }

    @Override
    public Result<Void> logout() {
        Long userId = UserHolder.getUserId();
        if (userId == null) return Result.error("用户未登录");
        UserDTO userDTO = UserHolder.getUser();
        stringRedisTemplate.delete(LOGIN_USER_KEY + userDTO.getPhone());
        log.info("用户退出登录 - ID: {}", userId);
        return Result.success();
    }

    @Override
    public Result<Void> updateUserInfo(UserUpdateDTO dto) {
        Long userId = UserHolder.getUserId();
        if (userId == null) return Result.error("用户未登录");
        User user = query().eq("id", userId).one();
        if (user == null) return Result.error("用户不存在");

        // 邮箱格式校验
        if (dto.getEmail() != null && !dto.getEmail().isEmpty()) {
            String email = dto.getEmail().trim();
            if (!email.matches("^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$")) {
                return Result.error("邮箱格式不正确");
            }
            // 检查邮箱是否已被其他用户使用
            User existingEmail = query().eq("email", email).ne("id", userId).one();
            if (existingEmail != null) {
                return Result.error("该邮箱已被其他账号绑定");
            }
        }

        BeanUtil.copyProperties(dto, user);
        updateById(user);
        log.info("更新用户信息成功 - ID: {}", userId);
        return Result.success();
    }

    @Override
    public Result<Void> changePassword(String oldPassword, String newPassword) {
        Long userId = UserHolder.getUserId();
        if (userId == null) return Result.error("用户未登录");
        User user = query().eq("id", userId).one();
        if (user == null) return Result.error("用户不存在");
        if (!passwordEncoder.matches(oldPassword, user.getPassword())) return Result.error("原密码错误");
        user.setPassword(passwordEncoder.encode(newPassword));
        updateById(user);
        log.info("密码修改成功 - ID: {}", userId);
        return Result.success();
    }

    @Override
    public void updateAvatar(Long userId, String avatarUrl) {
        User user = new User();
        user.setId(userId);
        user.setAvatar(avatarUrl);
        updateById(user);
        log.info("头像更新成功 - ID: {}, avatar: {}", userId, avatarUrl);
    }
}
