package org.example.gisservice.util;

public class RedisConstants {

    // ===== 登录相关 =====
    public static final String CODE_KEY_PREFIX = "login:code:";
    public static final Long CODE_EXPIRE_MINUTES = 5L;

    public static final String LOGIN_USER_KEY = "login:token:";
    public static final Long LOGIN_USER_TTL = 2L;

    // ===== 首页内容缓存（公告/资讯） =====
    /** 公告列表缓存 Key */
    public static final String ANNOUNCEMENT_LIST_KEY = "sys:announcement:list";
    /** 公告缓存 TTL: 10 分钟 */
    public static final Long ANNOUNCEMENT_TTL_MINUTES = 10L;

    /** 资讯列表缓存 Key */
    public static final String NEWS_LIST_KEY = "sys:news:list";
    /** 资讯详情缓存 Key 前缀 */
    public static final String NEWS_DETAIL_KEY_PREFIX = "sys:news:detail:";
    /** 资讯缓存 TTL: 10 分钟 */
    public static final Long NEWS_TTL_MINUTES = 10L;
}