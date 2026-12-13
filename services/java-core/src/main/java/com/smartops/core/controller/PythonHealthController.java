package com.smartops.core.controller;

import com.smartops.core.model.PythonServiceHealthResponse;
import com.smartops.core.service.PythonServiceClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/python")
public class PythonHealthController {

    private final PythonServiceClient pythonServiceClient;

    public PythonHealthController(PythonServiceClient pythonServiceClient) {
        this.pythonServiceClient = pythonServiceClient;
    }

    @GetMapping("/health")
    public PythonServiceHealthResponse health() {
        return pythonServiceClient.getHealth();
    }
}
