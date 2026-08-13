package org.example.gisservice.service.impl;

import cn.hutool.core.bean.BeanUtil;
import cn.hutool.json.JSONUtil;
import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import lombok.RequiredArgsConstructor;
import org.example.gisservice.dto.QueryRecordDTO;
import org.example.gisservice.dto.Result;
import org.example.gisservice.entity.QueryRecord;
import org.example.gisservice.mapper.QueryRecordMapper;
import org.example.gisservice.service.QueryRecordService;
import org.example.gisservice.util.UserHolder;
import org.example.gisservice.vo.QueryRecordVO;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class QueryRecordServiceImp implements QueryRecordService {

    private final QueryRecordMapper queryRecordMapper;

    @Override
    public Result<QueryRecordVO> save(QueryRecordDTO dto) {
        Long userId = UserHolder.getUserId();
        if (userId == null) {
            return Result.error("请先登录");
        }

        QueryRecord entity = new QueryRecord();
        BeanUtil.copyProperties(dto, entity);
        entity.setUserId(userId);

        if (entity.getRecordName() == null || entity.getRecordName().isBlank()) {
            entity.setRecordName(buildDefaultName(dto));
        }

        // 校验 queryParams 是否为合法 JSON
        try {
            JSONUtil.parseObj(dto.getQueryParams());
        } catch (Exception e) {
            return Result.error("查询条件格式错误");
        }

        entity.setCreatedAt(LocalDateTime.now());
        entity.setUpdatedAt(LocalDateTime.now());
        queryRecordMapper.insert(entity);

        return Result.success(toVO(entity));
    }

    @Override
    public Result<List<QueryRecordVO>> listCurrentUser() {
        Long userId = UserHolder.getUserId();
        if (userId == null) {
            return Result.success(List.of());
        }

        LambdaQueryWrapper<QueryRecord> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(QueryRecord::getUserId, userId)
                .orderByDesc(QueryRecord::getCreatedAt);
        List<QueryRecord> list = queryRecordMapper.selectList(wrapper);

        return Result.success(list.stream().map(this::toVO).collect(Collectors.toList()));
    }

    @Override
    public Result<Void> delete(Long id) {
        Long userId = UserHolder.getUserId();
        if (userId == null) {
            return Result.error("请先登录");
        }

        QueryRecord record = queryRecordMapper.selectById(id);
        if (record == null) {
            return Result.error("记录不存在");
        }
        if (!userId.equals(record.getUserId())) {
            return Result.error("无权删除");
        }

        queryRecordMapper.deleteById(id);
        return Result.success();
    }

    private String buildDefaultName(QueryRecordDTO dto) {
        String sourceText = "trsh_part".equals(dto.getSource()) ? "土壤普查" : "soil_data".equals(dto.getSource()) ? "土壤样点" : dto.getSource();
        return sourceText + "查询 " + LocalDateTime.now().toLocalTime().toString().substring(0, 8);
    }

    private QueryRecordVO toVO(QueryRecord entity) {
        QueryRecordVO vo = new QueryRecordVO();
        BeanUtil.copyProperties(entity, vo);
        return vo;
    }
}
