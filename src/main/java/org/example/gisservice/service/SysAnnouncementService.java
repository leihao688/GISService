package org.example.gisservice.service;

import com.baomidou.mybatisplus.extension.service.IService;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.SysAnnouncement;

import java.util.List;

public interface SysAnnouncementService extends IService<SysAnnouncement> {

    /** 获取启用的公告列表（按排序号升序） */
    Result<List<SysAnnouncement>> listActive();
}
