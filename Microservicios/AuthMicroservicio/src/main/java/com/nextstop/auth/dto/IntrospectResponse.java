package com.nextstop.auth.dto;

import lombok.AllArgsConstructor;
import lombok.Data;

@Data
@AllArgsConstructor
public class IntrospectResponse {
    private boolean active;
    private String sub;
    private String email;
    private String role;
    private long exp;
}
