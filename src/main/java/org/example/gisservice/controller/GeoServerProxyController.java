package org.example.gisservice.controller;

import jakarta.servlet.http.HttpServletRequest;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestTemplate;

import java.net.URI;
import java.util.Enumeration;

@Slf4j
@RestController
@RequestMapping("/api/geoserver")
public class GeoServerProxyController {

    @Value("${geoserver.url}")
    private String geoserverUrl;

    private final RestTemplate restTemplate = new RestTemplate();

    @RequestMapping(value = "/**", method = {RequestMethod.GET, RequestMethod.POST})
    public ResponseEntity<?> proxy(HttpServletRequest request, @RequestBody(required = false) String body) {
        String path = request.getRequestURI().replace(request.getContextPath() + "/api/geoserver", "");
        String query = request.getQueryString();
        String url = geoserverUrl + path + (query != null ? "?" + query : "");
        log.debug("浠ｇ悊 GeoServer: {} -> {}", request.getMethod(), url);

        try {
            HttpHeaders headers = new HttpHeaders();
            Enumeration<String> names = request.getHeaderNames();
            while (names.hasMoreElements()) {
                String name = names.nextElement();
                if (!"host".equalsIgnoreCase(name) && !"content-length".equalsIgnoreCase(name))
                    headers.add(name, request.getHeader(name));
            }
            HttpEntity<String> entity = new HttpEntity<>(body, headers);
            ResponseEntity<byte[]> resp = restTemplate.exchange(
                    URI.create(url), HttpMethod.valueOf(request.getMethod()), entity, byte[].class);
            return ResponseEntity.status(resp.getStatusCode()).headers(resp.getHeaders()).body(resp.getBody());
        } catch (Exception e) {
            log.error("GeoServer浠ｇ悊澶辫触: {}", e.getMessage());
            return ResponseEntity.status(HttpStatus.BAD_GATEWAY).build();
        }
    }
}