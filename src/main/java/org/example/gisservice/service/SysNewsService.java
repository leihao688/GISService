package org.example.gisservice.service;

import com.baomidou.mybatisplus.extension.service.IService;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.SysNews;

import java.util.List;

public interface SysNewsService extends IService<SysNews> {

    /** 获取启用的资讯列表（按排序号升序） */
    Result<List<SysNews>> listActive();

    /** 根据ID获取资讯详情（浏览量+1） */
    Result<SysNews> getByIdWithView(Long id);
}
