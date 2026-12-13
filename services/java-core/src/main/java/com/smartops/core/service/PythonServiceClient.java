package com.smartops.core.service;

import com.smartops.core.model.PythonServiceHealthResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;

@Service
public class PythonServiceClient {
 
    private final RestClient restClient;

    public PythonServiceClient(
            @Value("${PYTHON_AI_SERVICE_URL:http://localhost:8000}") String baseUrl
    ) {
        this.restClient = RestClient.create(baseUrl);
    }

    public PythonServiceHealthResponse getHealth() {
        PythonServiceHealthResponse response = restClient.get()
                .uri("/health")
                .retrieve()
                .body(PythonServiceHealthResponse.class);

        if (response == null) {
            throw new IllegalStateException("Python health endpoint returned an empty response");
        }

        return response;
    }
}
