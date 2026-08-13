package org.example.gisservice.controller;

import cn.hutool.core.util.StrUtil;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.dto.UserRegisterDTO;
import org.example.gisservice.dto.UserUpdateDTO;
import org.example.gisservice.service.UserService;
import org.example.gisservice.util.UserHolder;
import org.example.gisservice.vo.UserVO;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.File;
import java.io.IOException;
import java.util.Map;
import java.util.UUID;

@Slf4j
@RestController
@RequestMapping("/user")
@RequiredArgsConstructor
public class UserController {

    private final UserService userService;

    @Value("${app.upload.dir:uploads}")
    private String uploadDir;

    @PostMapping("/code")
    public Result<String> sendCode(@RequestBody Map<String, String> params) {
        String phone = params.get("phone");
        if (StrUtil.isBlank(phone)) return Result.error("Invalid phone number");
        return userService.sendCode(phone);
    }

    @PostMapping("/register")
    public Result<Void> register(@RequestBody UserRegisterDTO dto) {
        return userService.register(dto);
    }

    @PostMapping("/login/password")
    public Result<String> loginByPassword(@RequestBody Map<String, String> params) {
        String phone = params.get("phone");
        String password = params.get("password");
        if (StrUtil.isBlank(phone)) return Result.error("Invalid phone number");
        if (StrUtil.isBlank(password)) return Result.error("Invalid password");
        return userService.loginByPassword(phone, password);
    }

    @GetMapping("/info")
    public Result<UserVO> getUserInfo() {
        return userService.getUserInfo();
    }

    @PostMapping("/logout")
    public Result<Void> logout() {
        return userService.logout();
    }

    @PostMapping("/update")
    public Result<Void> updateUserInfo(@RequestBody UserUpdateDTO dto) {
        return userService.updateUserInfo(dto);
    }

    @PostMapping("/password")
    public Result<Void> changePassword(@RequestBody Map<String, String> params) {
        String oldPassword = params.get("oldPassword");
        String newPassword = params.get("newPassword");
        if (StrUtil.isBlank(oldPassword)) return Result.error("Old password required");
        if (StrUtil.isBlank(newPassword)) return Result.error("New password required");
        return userService.changePassword(oldPassword, newPassword);
    }

    @PostMapping("/avatar")
    public Result<Map<String, String>> uploadAvatar(@RequestParam("file") MultipartFile file) {
        Long userId = UserHolder.getUserId();
        if (userId == null) return Result.error("User not logged in");
        if (file.isEmpty()) return Result.error("Please select a file");

        String originalName = file.getOriginalFilename();
        String ext = "";
        if (originalName != null && originalName.contains(".")) {
            ext = originalName.substring(originalName.lastIndexOf("."));
        }
        if (!ext.matches("\\.(jpg|jpeg|png|gif|webp)")) {
            return Result.error("Only jpg/png/gif/webp images supported");
        }
        if (file.getSize() > 5 * 1024 * 1024) {
            return Result.error("Image size cannot exceed 5MB");
        }

        String fileName = UUID.randomUUID().toString() + ext;
        // 用绝对路径：transferTo 对相对路径会按 Tomcat 临时目录解析，
        // 导致写入 tempdir 下不存在的目录而失败；绝对路径则写入真实上传目录，
        // 且与静态资源映射 file:uploads/ 指向同一目录，图片可正常访问。
        File dir = new File(uploadDir).getAbsoluteFile();
        if (!dir.exists()) dir.mkdirs();

        try {
            file.transferTo(new File(dir, fileName));
        } catch (IOException e) {
            log.error("Avatar upload failed", e);
            return Result.error("Avatar upload failed");
        }

        String avatarUrl = "/uploads/" + fileName;
        userService.updateAvatar(userId, avatarUrl);

        return Result.success(Map.of("avatar", avatarUrl));
    }
}