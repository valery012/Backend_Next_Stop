package com.nextstop.auth.controller;

import com.nextstop.auth.dto.*;
import com.nextstop.auth.model.Role;
import com.nextstop.auth.service.AuthService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/auth")
@RequiredArgsConstructor
public class AuthController {

    private final AuthService authService;

    @PostMapping("/register")
    public ResponseEntity<?> register(@RequestBody RegisterRequest req) {
        var role = req.getRole() != null ? Role.valueOf(req.getRole().toUpperCase()) : Role.USER;
        var acc = authService.register(req.getEmail(), req.getPassword(), role);
        return ResponseEntity.ok(Map.of("id", acc.getId(), "email", acc.getEmail(), "role", acc.getRole()));
    }

    @PostMapping("/login")
    public ResponseEntity<TokenResponse> login(@RequestBody LoginRequest req) {
        return ResponseEntity.ok(authService.login(req.getEmail(), req.getPassword()));
    }

    @PostMapping("/refresh")
    public ResponseEntity<TokenResponse> refresh(@RequestBody Map<String, String> body) {
        return ResponseEntity.ok(authService.refresh(body.get("refreshToken")));
    }

    @PostMapping("/introspect")
    public ResponseEntity<IntrospectResponse> introspect(@RequestBody Map<String, String> body) {
        var token = body.get("token");
        return ResponseEntity.ok(authService.introspect(token));
    }
}
