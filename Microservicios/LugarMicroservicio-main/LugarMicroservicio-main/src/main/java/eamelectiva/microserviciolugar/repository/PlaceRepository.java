package eamelectiva.microserviciolugar.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import eamelectiva.microserviciolugar.model.Place;
import java.util.List;

@Repository
public interface PlaceRepository extends JpaRepository<Place, Long>{
    // Ordenar lugares por ID descendente (más recientes primero)
    List<Place> findAllByOrderByIdDesc();
}
