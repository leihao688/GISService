package org.example.gisservice.service;

import org.example.gisservice.dto.QueryRecordDTO;
import org.example.gisservice.dto.Result;
import org.example.gisservice.vo.QueryRecordVO;

import java.util.List;

public interface QueryRecordService {

    /** 保存查询记录 */
    Result<QueryRecordVO> save(QueryRecordDTO dto);

    /** 当前用户的查询记录列表（最新在前） */
    Result<List<QueryRecordVO>> listCurrentUser();

    /** 删除记录 */
    Result<Void> delete(Long id);
}
