package eamelectiva.microserviciolugar.service;

import java.util.List;
import java.util.Map;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import eamelectiva.microserviciolugar.model.Place;
import eamelectiva.microserviciolugar.model.PlaceStatus;
import eamelectiva.microserviciolugar.repository.PlaceRepository;
import java.math.BigDecimal;

@Service
public class PlaceService {

    private final PlaceRepository repository;

    @Autowired
    public PlaceService(PlaceRepository repository) {
        this.repository = repository;
    }

    // Crear un nuevo lugar
    public Place save(Place place) {
        // Si no tiene status, asignar PENDING por defecto
        if (place.getStatus() == null) {
            place.setStatus(PlaceStatus.PENDING);
        }
        System.err.println("[PlaceService.save] Recibido lat=" + place.getLatitude() + ", lon=" + place.getLongitude());
        return repository.save(place);
    }

    // Buscar lugar por ID
    public Place findById(Long id) {
        return repository.findById(id).orElse(null);
    }

    // Obtener todos los lugares ordenados por más recientes
    public List<Place> findAll() {
        return repository.findAllByOrderByIdDesc();
    }

    // Actualizar un lugar existente
    public Place update(Place place) {
        return repository.save(place);
    }

    // Actualizar parcialmente un lugar
    public Place patch(Long id, Map<String, Object> updates) {
        Place place = findById(id);
        if (place != null) {
            updates.forEach((key, value) -> {
                switch (key) {
                    case "name" -> {
                        String newName = (String) value;
                        if (newName != null && !newName.trim().isEmpty()) {
                            place.setName(newName);
                        }
                    }
                    case "description" -> {
                        String newDescription = (String) value;
                        if (newDescription != null && !newDescription.trim().isEmpty()) {
                            place.setDescription(newDescription);
                        }
                    }
                    case "photoUrl" -> {
                        String newPhoto = (String) value;
                        if (newPhoto != null && !newPhoto.trim().isEmpty()) {
                            place.setPhotoUrl(newPhoto.trim());
                        }
                    }
                    case "latitude" -> {
                        if (value != null) {
                            if (value instanceof Number n) {
                                place.setLatitude(BigDecimal.valueOf(n.doubleValue()));
                            } else if (value instanceof String s && !s.isBlank()) {
                                try { place.setLatitude(new BigDecimal(s)); } catch (NumberFormatException ignored) {}
                            }
                        }
                    }
                    case "longitude" -> {
                        if (value != null) {
                            if (value instanceof Number n) {
                                place.setLongitude(BigDecimal.valueOf(n.doubleValue()));
                            } else if (value instanceof String s && !s.isBlank()) {
                                try { place.setLongitude(new BigDecimal(s)); } catch (NumberFormatException ignored) {}
                            }
                        }
                    }
                    case "status" -> {
                        String newStatus = (String) value;
                        if (newStatus != null && !newStatus.trim().isEmpty()) {
                            try {
                                place.setStatus(PlaceStatus.valueOf(newStatus.toUpperCase()));
                            } catch (IllegalArgumentException e) {
                            }
                        }
                    }
                }
            });
            return repository.save(place);
        }
        return null;
    }

    // Eliminar un lugar por ID
    public void deleteById(Long id) {
        repository.deleteById(id);
    }

    // Método para aceptar un lugar
    public boolean acceptPlace(Long placeId) {
        Place place = findById(placeId);
        if (place != null && place.getStatus() == PlaceStatus.PENDING) {
            place.setStatus(PlaceStatus.ACCEPTED);
            repository.save(place);
            return true;
        }
        return false;
    }

    // Método para rechazar un lugar
    public boolean rejectPlace(Long placeId) {
        Place place = findById(placeId);
        if (place != null && place.getStatus() == PlaceStatus.PENDING) {
            place.setStatus(PlaceStatus.REJECTED);
            repository.save(place);
            return true;
        }
        return false;
    }

    // Buscar lugares pendientes (más recientes primero)
    public List<Place> findPendingPlaces() {
        return repository.findAllByOrderByIdDesc().stream()
                .filter(place -> place.getStatus() == PlaceStatus.PENDING)
                .toList();
    }

    // Buscar lugares aceptados (más recientes primero)
    public List<Place> findAcceptedPlaces() {
        return repository.findAllByOrderByIdDesc().stream()
                .filter(place -> place.getStatus() == PlaceStatus.ACCEPTED)
                .toList();
    }

    // Buscar lugares rechazados (más recientes primero)
    public List<Place> findRejectedPlaces() {
        return repository.findAllByOrderByIdDesc().stream()
                .filter(place -> place.getStatus() == PlaceStatus.REJECTED)
                .toList();
    }
}
