package ua.lpnu.kzp.direi.tomash;

/**
 * Фіксовані категорії поїздок автопарку.
 */
public enum TripKind {
    /** Поїздка пасажирського транспортного засобу. */
    PASSENGER("пасажирська"),

    /** Поїздка вантажного транспортного засобу. */
    CARGO("вантажна");

    /** Людинозрозумілий підпис категорії. */
    private final String label;

    /**
     * Створює категорію з підписом для відображення.
     *
     * @param label текстовий підпис категорії
     */
    TripKind(String label) {
        this.label = label;
    }

    /**
     * Повертає текстовий підпис категорії.
     *
     * @return підпис категорії
     */
    public String label() {
        return label;
    }

    /**
     * Розбирає назву enum-категорії з CSV-поля.
     *
     * @param value текстове значення категорії
     * @return відповідна категорія поїздки
     * @throws DataStorageException якщо назва enum невідома
     */
    public static TripKind fromCsv(String value) throws DataStorageException {
        if (value == null) {
            throw new DataStorageException("Назва категорії поїздки не може бути null",
                    new NullPointerException("value"));
        }
        try {
            return valueOf(value);
        } catch (IllegalArgumentException exception) {
            throw new DataStorageException(
                    "Невідома категорія поїздки: " + value, exception);
        }
    }
}
