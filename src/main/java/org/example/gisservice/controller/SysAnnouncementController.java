package org.example.gisservice.controller;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.SysAnnouncement;
import org.example.gisservice.service.SysAnnouncementService;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@Slf4j
@RestController
@RequestMapping("/api/sys/announcement")
@RequiredArgsConstructor
public class SysAnnouncementController {

    private final SysAnnouncementService sysAnnouncementService;

    /** 获取启用的公告列表 */
    @GetMapping("/list")
    public Result<List<SysAnnouncement>> list() {
        log.info("获取公告列表");
        return sysAnnouncementService.listActive();
    }
}
