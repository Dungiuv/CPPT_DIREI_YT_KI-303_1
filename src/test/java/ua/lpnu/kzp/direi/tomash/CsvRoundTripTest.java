package ua.lpnu.kzp.direi.tomash;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.lang.annotation.ElementType;
import java.lang.annotation.RetentionPolicy;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

/** Перевіряє анотацію, CSV-експорт, імпорт і граничні помилки. */
class CsvRoundTripTest {
    @TempDir
    Path tempDir;

    /** Перевіряє RUNTIME/FIELD і детермінований заголовок підтипів Trip. */
    @Test
    void annotationAndHeaderUseInheritedTripFields() throws Exception {
        var annotation = CsvColumn.class;
        assertEquals(RetentionPolicy.RUNTIME,
                annotation.getAnnotation(java.lang.annotation.Retention.class).value());
        assertArrayEquals(new ElementType[]{ElementType.FIELD},
                annotation.getAnnotation(java.lang.annotation.Target.class).value());

        assertEquals("дата",
                Trip.class.getDeclaredField("date").getAnnotation(CsvColumn.class).value());
    }

    /** Перевіряє екранування ком, лапок і перенесень рядка. */
    @Test
    void escapeHandlesSpecialCsvCharacters() {
        assertEquals("\"Маршрут, \"\"міський\"\" рейс\"",
                CsvExporter.escape("Маршрут, \"міський\" рейс"));
        assertEquals("\"Toyota\nLine 2\"",
                CsvExporter.escape("Toyota\nLine 2"));
        assertEquals("MAN", CsvExporter.escape("MAN"));
    }

    /** Перевіряє повний CSV round-trip п'яти змішаних записів. */
    @Test
    void mixedTripsRoundTripFromUtf8Csv() throws Exception {
        List<Trip> original = List.of(
                new PassengerTrip("Toyota", "Маршрут, \"міський\" рейс",
                        100.0, 10.0, LocalDate.parse("2026-09-10")),
                new CargoTrip("MAN", "Driver B", 200.0, 50.0,
                        LocalDate.parse("2026-09-12")),
                new PassengerTrip("Toyota", "Driver C", 150.0, 15.0,
                        LocalDate.parse("2026-09-08")),
                new PassengerTrip("Mercedes", "Driver\nSecond line", 120.0, 18.0,
                        LocalDate.parse("2026-09-15")),
                new CargoTrip("Volvo", "Driver E", 0.0, 4.0,
                        LocalDate.parse("2026-09-20")));
        Path csv = tempDir.resolve("trips.csv");

        CsvExporter.write(csv, Trip.class, original);

        String text = Files.readString(csv, StandardCharsets.UTF_8);
        assertTrue(text.startsWith("дата,водій,пальне,кілометраж,авто"));
        assertTrue(text.contains("\"Маршрут, \"\"міський\"\" рейс\""));

        List<List<String>> rows = CsvParser.parseDocument(text);
        assertEquals(6, rows.size());
        List<Trip> restored = new ArrayList<>();
        for (int index = 1; index < rows.size(); index++) {
            restored.add(Trip.fromCsvFields(rows.get(index)));
        }

        assertEquals(original, restored);
    }

    /** Перевіряє документний парсер із перенесенням усередині лапок. */
    @Test
    void parserKeepsQuotedMultilineFieldWithinOneRow() throws Exception {
        List<List<String>> rows = CsvParser.parseDocument(
                "дата,водій\r\n2026-09-10,\"Driver\nSecond line\"\r\n");

        assertEquals(2, rows.size());
        assertEquals(List.of("2026-09-10", "Driver\nSecond line"), rows.get(1));
    }

    /** Перевіряє порожній експорт і порожній CSV-документ. */
    @Test
    void emptyExportWritesOnlyHeaderAndEmptyDocumentIsAllowed() throws Exception {
        Path csv = tempDir.resolve("empty.csv");

        CsvExporter.write(csv, Trip.class, List.of());

        assertEquals("дата,водій,пальне,кілометраж,авто" + System.lineSeparator(),
                Files.readString(csv, StandardCharsets.UTF_8));
        assertEquals(List.of(), CsvParser.parseDocument(""));
    }

    /** Перевіряє хибну кількість полів і причину формату. */
    @Test
    void wrongFieldCountThrowsDataStorageException() {
        DataStorageException exception = assertThrows(DataStorageException.class,
                () -> Trip.fromCsvFields(List.of("2026-09-10", "Driver")));

        assertTrue(exception.getMessage().contains("Очікується 5 полів"));
    }

    /** Перевіряє хибне число та збереження NumberFormatException як причини. */
    @Test
    void badNumberPreservesCause() {
        DataStorageException exception = assertThrows(DataStorageException.class,
                () -> Trip.fromCsvFields(List.of(
                        "2026-09-10", "Driver", "not-a-number", "100", "Toyota")));

        assertInstanceOf(NumberFormatException.class, exception.getCause());
    }

    /** Перевіряє хибну enum-категорію та cause. */
    @Test
    void badEnumPreservesCause() {
        DataStorageException exception = assertThrows(DataStorageException.class,
                () -> TripKind.fromCsv("UNKNOWN"));

        assertInstanceOf(IllegalArgumentException.class, exception.getCause());
    }

    /** Перевіряє, що помилка запису зберігає IOException як cause. */
    @Test
    void fileWriteErrorPreservesIOExceptionCause() {
        DataStorageException exception = assertThrows(DataStorageException.class,
                () -> CsvExporter.write(tempDir, Trip.class, List.of()));

        assertInstanceOf(java.io.IOException.class, exception.getCause());
    }

    /** Перевіряє виняток для класу без анотованих полів. */
    @Test
    void classWithoutAnnotatedFieldsIsRejected() {
        DataStorageException exception = assertThrows(DataStorageException.class,
                () -> CsvExporter.write(tempDir.resolve("plain.csv"), PlainRecord.class,
                        List.of(new PlainRecord())));

        assertTrue(exception.getMessage().contains("не містить анотованих полів"));
    }

    static final class PlainRecord {
    }
}
