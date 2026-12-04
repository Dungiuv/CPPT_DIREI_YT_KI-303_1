package ua.lpnu.kzp.direi.tomash;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.io.IOException;
import java.time.LocalDate;
import java.util.List;
import org.junit.jupiter.api.Test;

/** Перевіряє параметризоване сховище й власний виняток зберігання. */
class RepositoryTest {
    /** Перевіряє типізоване додавання, пошук і незмінний знімок. */
    @Test
    void repositoryAddFindAndSnapshot() {
        Trip toyota = new PassengerTrip("Toyota", "Driver A", 100.0, 10.0,
                LocalDate.parse("2026-09-10"));
        Trip man = new CargoTrip("MAN", "Driver B", 200.0, 50.0,
                LocalDate.parse("2026-09-12"));
        Repository<Trip> repository = new Repository<>();

        repository.add(toyota);
        repository.add(man);

        assertEquals(List.of(toyota, man), repository.all());
        assertEquals(List.of(man), repository.find(trip -> trip.getKilometers() > 150.0));

        List<Trip> snapshot = repository.all();
        assertThrows(UnsupportedOperationException.class,
                () -> snapshot.add(toyota));
    }

    /** Перевіряє відхилення порожніх значень у сховищі й пошуку. */
    @Test
    void repositoryRejectsNullItemAndCondition() {
        Repository<String> repository = new Repository<>();

        assertThrows(NullPointerException.class, () -> repository.add(null));
        assertThrows(NullPointerException.class, () -> repository.find(null));
    }

    /** Перевіряє повідомлення й доступ до початкової причини винятку. */
    @Test
    void dataStorageExceptionPreservesCause() {
        IOException cause = new IOException("disk unavailable");
        DataStorageException exception =
                new DataStorageException("Не вдалося записати CSV", cause);

        assertEquals("Не вдалося записати CSV", exception.getMessage());
        assertSame(cause, exception.getCause());
    }
}
