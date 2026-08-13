package org.example.gisservice.util;

import java.util.regex.Pattern;

public class RegexUtils {

    private static final Pattern MOBILE_PATTERN = Pattern.compile("^1[3-9]\\d{9}$");

    public static boolean isMobile(String phone) {
        if (phone == null) return false;
        return MOBILE_PATTERN.matcher(phone).matches();
    }
}