package ua.lpnu.kzp.direi.tomash;

import java.io.IOException;
import java.lang.reflect.Field;
import java.lang.reflect.InaccessibleObjectException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/**
 * Універсально записує об'єкти з анотованими полями у CSV-файл.
 */
public final class CsvExporter {
    /** Прихований конструктор утилітного класу. */
    private CsvExporter() {
    }

    /**
     * Записує заголовок і рядки даних у файл з кодуванням UTF-8.
     *
     * @param <T> тип записів
     * @param path шлях до CSV-файла
     * @param type клас записів
     * @param records записи для експорту
     * @throws DataStorageException якщо немає анотованих полів, рефлексія
     *         недоступна або файл неможливо записати
     */
    public static <T> void write(
            Path path, Class<T> type, List<? extends T> records)
            throws DataStorageException {
        if (path == null) {
            throw new DataStorageException("Шлях CSV-файла не може бути null");
        }
        if (type == null) {
            throw new DataStorageException("Клас записів не може бути null");
        }
        if (records == null) {
            throw new DataStorageException("Список записів для експорту не може бути null");
        }

        List<Field> fields = annotatedFields(type);
        if (fields.isEmpty()) {
            throw new DataStorageException(
                    "Клас " + type.getName() + " не містить анотованих полів @CsvColumn");
        }

        StringBuilder csv = new StringBuilder();
        for (int index = 0; index < fields.size(); index++) {
            if (index > 0) {
                csv.append(',');
            }
            CsvColumn column = fields.get(index).getAnnotation(CsvColumn.class);
            csv.append(escape(column.value()));
        }
        csv.append(System.lineSeparator());

        for (T record : records) {
            if (record == null) {
                throw new DataStorageException("Запис для експорту не може бути null");
            }
            for (int index = 0; index < fields.size(); index++) {
                if (index > 0) {
                    csv.append(',');
                }
                Field field = fields.get(index);
                try {
                    Object value = field.get(record);
                    csv.append(escape(value == null ? "" : String.valueOf(value)));
                } catch (IllegalAccessException exception) {
                    throw new DataStorageException(
                            "Не вдалося прочитати поле " + field.getName() + " під час експорту",
                            exception);
                } catch (InaccessibleObjectException exception) {
                    throw new DataStorageException(
                            "Доступ до поля " + field.getName() + " заборонено рефлексією",
                            exception);
                }
            }
            csv.append(System.lineSeparator());
        }

        try {
            Path parent = path.getParent();
            if (parent != null) {
                Files.createDirectories(parent);
            }
            Files.writeString(path, csv.toString(), StandardCharsets.UTF_8,
                    StandardOpenOption.CREATE, StandardOpenOption.TRUNCATE_EXISTING,
                    StandardOpenOption.WRITE);
        } catch (IOException exception) {
            throw new DataStorageException(
                    "Не вдалося записати CSV-файл " + path, exception);
        }
    }

    /**
     * Екранує CSV-поле комою, лапками або переносом рядка.
     *
     * @param value текстове значення поля
     * @return екранований фрагмент CSV-поля
     */
    public static String escape(String value) {
        if (value == null) {
            return "";
        }
        if (value.indexOf(',') >= 0 || value.indexOf('"') >= 0
                || value.indexOf('\n') >= 0 || value.indexOf('\r') >= 0) {
            return '"' + value.replace("\"", "\"\"") + '"';
        }
        return value;
    }

    /**
     * Збирає анотовані поля класу й його суперкласів у детермінованому порядку.
     *
     * @param type клас записів для пошуку анотованих полів
     * @return поля з анотацією {@link CsvColumn}, відсортовані за Java-іменем
     * @throws DataStorageException якщо доступ до поля неможливо отримати
     */
    private static List<Field> annotatedFields(Class<?> type)
            throws DataStorageException {
        List<Field> fields = new ArrayList<>();
        Class<?> current = type;
        while (current != null && current != Object.class) {
            for (Field field : current.getDeclaredFields()) {
                if (field.isAnnotationPresent(CsvColumn.class)) {
                    if (!field.trySetAccessible()) {
                        throw new DataStorageException(
                                "Не вдалося отримати доступ до поля " + field.getName()
                                        + " у класі " + current.getName());
                    }
                    fields.add(field);
                }
            }
            current = current.getSuperclass();
        }
        fields.sort(Comparator.comparing(Field::getName));
        return fields;
    }
}
