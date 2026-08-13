package org.example.gisservice.service;

import com.baomidou.mybatisplus.extension.service.IService;
import org.example.gisservice.dto.Result;
import org.example.gisservice.dto.UserRegisterDTO;
import org.example.gisservice.dto.UserUpdateDTO;
import org.example.gisservice.entity.User;
import org.example.gisservice.vo.UserVO;

public interface UserService extends IService<User> {

    Result<String> sendCode(String phone);

    Result<Void> register(UserRegisterDTO dto);

    Result<String> loginByPassword(String phone, String password);

    Result<UserVO> getUserInfo();

    Result<Void> logout();

    Result<Void> updateUserInfo(UserUpdateDTO dto);

    Result<Void> changePassword(String oldPassword, String newPassword);

    void updateAvatar(Long userId, String avatarUrl);
}