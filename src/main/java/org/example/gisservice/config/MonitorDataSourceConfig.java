package org.example.gisservice.config;

import com.zaxxer.hikari.HikariDataSource;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.jdbc.core.JdbcTemplate;

import javax.sql.DataSource;

/**
 * RisingWave 监控数据源（独立于业务库）
 * 查询 RisingWave 物化视图，端口 4566
 */
@Configuration
public class MonitorDataSourceConfig {

    @Value("${monitor.risingwave.url}")
    private String rwUrl;

    @Value("${monitor.risingwave.username}")
    private String rwUsername;

    @Value("${monitor.risingwave.password}")
    private String rwPassword;

    @Value("${monitor.risingwave.driver-class-name:org.postgresql.Driver}")
    private String rwDriver;

    @Bean("monitorJdbcTemplate")
    public JdbcTemplate monitorJdbcTemplate() {
        HikariDataSource ds = new HikariDataSource();
        ds.setJdbcUrl(rwUrl);
        ds.setUsername(rwUsername);
        ds.setPassword(rwPassword);
        ds.setDriverClassName(rwDriver);
        ds.setMaximumPoolSize(5);
        ds.setMinimumIdle(1);
        ds.setPoolName("RisingWave-Monitor-Pool");
        return new JdbcTemplate(ds);
    }
}
