package org.example.gisservice.controller;

import lombok.extern.slf4j.Slf4j;
import org.example.gisservice.dto.Result;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

/**
 * 监控大屏接口 —— 查询 RisingWave 物化视图
 */
@Slf4j
@RestController
@RequestMapping("/api/monitor")
public class MonitorController {

    @Autowired
    @Qualifier("monitorJdbcTemplate")
    private JdbcTemplate jdbc;

    /** 1. 每分钟对话量 */
    @GetMapping("/chat-qpm")
    public Result<List<Map<String, Object>>> chatQpm() {
        String sql = "SELECT window_start, window_end, chat_count, active_sessions, active_users, avg_duration_ms, success_rate FROM mv_chat_qpm ORDER BY window_start DESC LIMIT 60";
        return Result.success(jdbc.queryForList(sql));
    }

    /** 2. 工具性能统计 */
    @GetMapping("/tools")
    public Result<List<Map<String, Object>>> toolPerformance() {
        String sql = "SELECT tool_name, call_count, avg_duration_ms, p99_duration_ms, max_duration_ms, success_rate FROM mv_tool_performance ORDER BY call_count DESC";
        return Result.success(jdbc.queryForList(sql));
    }

    /** 3. Skill/模式 使用统计 */
    @GetMapping("/skills")
    public Result<List<Map<String, Object>>> skillStats() {
        String sql = "SELECT skill_or_mode, total_count, success_count, success_rate, avg_duration_ms, max_duration_ms, last_used FROM mv_skill_stats ORDER BY total_count DESC";
        return Result.success(jdbc.queryForList(sql));
    }

    /** 4. 最近1小时慢调用 */
    @GetMapping("/slow-tools")
    public Result<List<Map<String, Object>>> slowTools() {
        String sql = "SELECT event_time, session_id, agent_name, tool_name, duration_ms, error_msg FROM mv_slow_tools_1h ORDER BY duration_ms DESC";
        return Result.success(jdbc.queryForList(sql));
    }

    /** 5. RAG 检索质量 */
    @GetMapping("/rag")
    public Result<List<Map<String, Object>>> ragQuality() {
        String sql = "SELECT total_queries, hit_count, hit_rate, avg_retrieved, avg_top_score, avg_duration_ms FROM mv_rag_quality";
        return Result.success(jdbc.queryForList(sql));
    }

    /** 6. 会话级链路追踪 */
    @GetMapping("/sessions")
    public Result<List<Map<String, Object>>> sessionTrace() {
        String sql = "SELECT session_id, event_time, agent_name, tool_name, duration_ms, success, step FROM mv_session_trace ORDER BY session_id, step LIMIT 200";
        return Result.success(jdbc.queryForList(sql));
    }

    /** 总览：最近对话 + 工具调用概况 */
    @GetMapping("/overview")
    public Result<Map<String, Object>> overview() {
        Integer totalChats = jdbc.queryForObject("SELECT COUNT(*) FROM mv_chat_qpm", Integer.class);
        Integer totalTools = jdbc.queryForObject("SELECT COALESCE(SUM(call_count),0) FROM mv_tool_performance", Integer.class);
        Integer slowToolCount = jdbc.queryForObject("SELECT COUNT(*) FROM mv_slow_tools_1h", Integer.class);
        Integer totalSessions = jdbc.queryForObject("SELECT COUNT(DISTINCT session_id) FROM mv_session_trace", Integer.class);
        return Result.success(Map.of(
                "total_chats", totalChats != null ? totalChats : 0,
                "total_tool_calls", totalTools != null ? totalTools : 0,
                "slow_tool_count", slowToolCount != null ? slowToolCount : 0,
                "traced_sessions", totalSessions != null ? totalSessions : 0
        ));
    }
}
