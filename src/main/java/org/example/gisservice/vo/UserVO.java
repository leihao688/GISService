package org.example.gisservice.vo;

import lombok.Data;

import java.time.LocalDateTime;

@Data
public class UserVO {
    private Long id;
    private String phone;
    private String nickname;
    private String avatar;
    private String email;
    private Integer gender;
    private String role;
    private Integer status;
    private LocalDateTime createTime;
}
