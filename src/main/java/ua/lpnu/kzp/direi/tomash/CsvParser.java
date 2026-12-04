package ua.lpnu.kzp.direi.tomash;

import java.util.ArrayList;
import java.util.List;

/**
 * Розбирає повний CSV-документ за правилами лапок і перенесень рядка.
 */
public final class CsvParser {
    /** Прихований конструктор утилітного класу. */
    private CsvParser() {
    }

    /**
     * Перетворює текст CSV-документа на рядки і поля записів.
     *
     * @param document повний текст CSV-документа
     * @return розібрані рядки документу
     * @throws DataStorageException якщо лапки не закриті або документ некоректний
     */
    public static List<List<String>> parseDocument(String document)
            throws DataStorageException {
        if (document == null) {
            throw new DataStorageException("CSV-документ не може бути null");
        }
        if (document.isEmpty()) {
            return List.of();
        }

        List<List<String>> rows = new ArrayList<>();
        List<String> row = new ArrayList<>();
        StringBuilder field = new StringBuilder();
        boolean inQuotes = false;

        for (int index = 0; index < document.length(); index++) {
            char character = document.charAt(index);
            if (inQuotes) {
                if (character == '"') {
                    if (index + 1 < document.length()
                            && document.charAt(index + 1) == '"') {
                        field.append('"');
                        index++;
                    } else {
                        inQuotes = false;
                    }
                } else {
                    field.append(character);
                }
            } else if (character == '"') {
                if (!field.isEmpty()) {
                    throw new DataStorageException(
                            "Лапка всередині неекранованого поля CSV недопустима");
                }
                inQuotes = true;
            } else if (character == ',') {
                row.add(field.toString());
                field.setLength(0);
            } else if (character == '\n' || character == '\r') {
                if (character == '\r' && index + 1 < document.length()
                        && document.charAt(index + 1) == '\n') {
                    index++;
                }
                row.add(field.toString());
                field.setLength(0);
                rows.add(List.copyOf(row));
                row.clear();
            } else {
                field.append(character);
            }
        }

        if (inQuotes) {
            throw new DataStorageException("У CSV-документі є незакриті лапки");
        }

        if (!field.isEmpty() || !row.isEmpty()) {
            row.add(field.toString());
            rows.add(List.copyOf(row));
        }

        return List.copyOf(rows);
    }
}
