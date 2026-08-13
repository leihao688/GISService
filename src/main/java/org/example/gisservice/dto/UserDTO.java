package org.example.gisservice.dto;

import lombok.Data;

@Data
public class UserDTO {
    private Long id;
    private String phone;
    private String nickname;
    private Integer role;
}
