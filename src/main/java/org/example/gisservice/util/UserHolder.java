package org.example.gisservice.util;

import org.example.gisservice.dto.UserDTO;

public class UserHolder {

    private static final ThreadLocal<UserDTO> USER_THREAD_LOCAL = new ThreadLocal<>();

    public static void setUser(UserDTO user) {
        USER_THREAD_LOCAL.set(user);
    }

    public static UserDTO getUser() {
        return USER_THREAD_LOCAL.get();
    }

    public static Long getUserId() {
        UserDTO user = getUser();
        return user != null ? user.getId() : null;
    }

    public static void removeUser() {
        USER_THREAD_LOCAL.remove();
    }
}