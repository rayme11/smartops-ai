package com.smartops.core.controller;

import com.smartops.core.model.HealthResponse;
import org.springframework.web.bind.annotation.GetMapping;  
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.bind.annotation.RequestMapping;


@RestController
@RequestMapping("/api/health")
public class HealthController {
    
    @GetMapping
    public HealthResponse healthCheck() {
        return new HealthResponse("UP", "Smart Ops Java Service is running");
    }
}