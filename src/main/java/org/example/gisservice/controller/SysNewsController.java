package org.example.gisservice.controller;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.SysNews;
import org.example.gisservice.service.SysNewsService;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@Slf4j
@RestController
@RequestMapping("/api/sys/news")
@RequiredArgsConstructor
public class SysNewsController {

    private final SysNewsService sysNewsService;

    /** 获取启用的资讯列表 */
    @GetMapping("/list")
    public Result<List<SysNews>> list() {
        log.info("获取资讯列表");
        return sysNewsService.listActive();
    }

    /** 获取资讯详情（浏览量+1） */
    @GetMapping("/{id}")
    public Result<SysNews> detail(@PathVariable Long id) {
        log.info("获取资讯详情: id={}", id);
        return sysNewsService.getByIdWithView(id);
    }
}
