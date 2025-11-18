package com.nextstop.auth.service;

import com.nextstop.auth.dto.IntrospectResponse;
import com.nextstop.auth.dto.TokenResponse;
import com.nextstop.auth.model.*;
import com.nextstop.auth.repository.AccountRepository;
import com.nextstop.auth.repository.RefreshTokenRepository;
import io.jsonwebtoken.Claims;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

@Service
@RequiredArgsConstructor
public class AuthService {

    private final AccountRepository accountRepository;
    private final RefreshTokenRepository refreshTokenRepository;
    private final JwtService jwtService;
    private final BCryptPasswordEncoder encoder = new BCryptPasswordEncoder();

    @Value("${auth.jwt.access-minutes}")
    private long accessMinutes;
    @Value("${auth.jwt.refresh-days}")
    private long refreshDays;

    public Account register(String email, String password, Role role) {
        Account account = Account.builder()
                .email(email.toLowerCase())
                .passwordHash(encoder.encode(password))
                .role(role == null ? Role.USER : role)
                .status(AccountStatus.ACTIVE)
                .createdAt(Instant.now())
                .build();
        return accountRepository.save(account);
    }

    public TokenResponse login(String email, String password) {
        Account acc = accountRepository.findByEmail(email.toLowerCase())
                .orElseThrow(() -> new RuntimeException("Cuenta no encontrada"));
        if (acc.getStatus() != AccountStatus.ACTIVE) throw new RuntimeException("Cuenta bloqueada");
        if (!encoder.matches(password, acc.getPasswordHash())) throw new RuntimeException("Credenciales inválidas");

        Map<String, Object> claims = new HashMap<>();
        claims.put("sub", acc.getId());
        claims.put("email", acc.getEmail());
        claims.put("role", acc.getRole().name());

        long accessSeconds = accessMinutes * 60;
        String access = jwtService.generate(claims, accessSeconds);

        String refreshTokenStr = UUID.randomUUID().toString() + "." + UUID.randomUUID();
        RefreshToken rt = RefreshToken.builder()
                .accountId(acc.getId())
                .token(refreshTokenStr)
                .expiresAt(Instant.now().plusSeconds(refreshDays * 24 * 3600))
                .revoked(false)
                .build();
        refreshTokenRepository.save(rt);

        return new TokenResponse(access, refreshTokenStr, "Bearer", accessSeconds);
    }

    public TokenResponse refresh(String refreshToken) {
        RefreshToken rt = refreshTokenRepository.findByToken(refreshToken)
                .filter(t -> !t.isRevoked() && t.getExpiresAt().isAfter(Instant.now()))
                .orElseThrow(() -> new RuntimeException("Refresh inválido"));

        Account acc = accountRepository.findById(rt.getAccountId())
                .orElseThrow(() -> new RuntimeException("Cuenta no encontrada"));

        Map<String, Object> claims = new HashMap<>();
        claims.put("sub", acc.getId());
        claims.put("email", acc.getEmail());
        claims.put("role", acc.getRole().name());

        long accessSeconds = accessMinutes * 60;
        String access = jwtService.generate(claims, accessSeconds);
        return new TokenResponse(access, refreshToken, "Bearer", accessSeconds);
    }

    public IntrospectResponse introspect(String token) {
        try {
            Claims c = jwtService.parse(token);
            return new IntrospectResponse(true,
                    c.get("sub", String.class),
                    c.get("email", String.class),
                    c.get("role", String.class),
                    c.getExpiration().toInstant().getEpochSecond());
        } catch (Exception e) {
            return new IntrospectResponse(false, null, null, null, 0);
        }
    }
}
