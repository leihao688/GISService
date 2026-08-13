package org.example.gisservice.controller;

import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.example.gisservice.dto.QueryRecordDTO;
import org.example.gisservice.dto.Result;
import org.example.gisservice.service.QueryRecordService;
import org.example.gisservice.vo.QueryRecordVO;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/query-record")
@RequiredArgsConstructor
public class QueryRecordController {

    private final QueryRecordService queryRecordService;

    @PostMapping
    public Result<QueryRecordVO> save(@RequestBody @Valid QueryRecordDTO dto) {
        return queryRecordService.save(dto);
    }

    @GetMapping("/list")
    public Result<List<QueryRecordVO>> list() {
        return queryRecordService.listCurrentUser();
    }

    @DeleteMapping("/{id}")
    public Result<Void> delete(@PathVariable Long id) {
        return queryRecordService.delete(id);
    }
}
