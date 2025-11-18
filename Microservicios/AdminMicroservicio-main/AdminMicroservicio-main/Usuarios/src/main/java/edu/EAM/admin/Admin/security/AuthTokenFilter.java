package edu.EAM.admin.Admin.security;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.annotation.Order;
import org.springframework.http.HttpMethod;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.Map;

@Component
@Order(1)
public class AuthTokenFilter extends OncePerRequestFilter {

    @Value("${auth.introspect.url:http://auth:8085/auth/introspect}")
    private String introspectUrl;

    private final RestClient client = RestClient.create();

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) throws ServletException {
        // Permitir GET públicos; proteger escrituras (POST/PUT/PATCH/DELETE)
        return HttpMethod.GET.matches(request.getMethod());
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain filterChain)
            throws ServletException, IOException {

        String authHeader = request.getHeader("Authorization");
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            response.sendError(HttpServletResponse.SC_UNAUTHORIZED, "Falta Authorization Bearer");
            return;
        }

        String token = authHeader.substring(7);
        try {
            var resp = client.post()
                    .uri(introspectUrl)
                    .body(Map.of("token", token))
                    .retrieve()
                    .body(Map.class);

            boolean active = resp != null && Boolean.TRUE.equals(resp.get("active"));
            if (!active) {
                response.sendError(HttpServletResponse.SC_UNAUTHORIZED, "Token inválido");
                return;
            }
            filterChain.doFilter(request, response);
        } catch (Exception e) {
            response.sendError(HttpServletResponse.SC_UNAUTHORIZED, "Error validando token");
        }
    }
}
