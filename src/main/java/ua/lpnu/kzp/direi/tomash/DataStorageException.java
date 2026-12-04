package ua.lpnu.kzp.direi.tomash;

/**
 * Повідомляє про помилку зберігання або обробки предметних даних.
 */
public class DataStorageException extends Exception {
    /**
     * Створює виняток із зрозумілим повідомленням.
     *
     * @param message опис незавершеної операції
     */
    public DataStorageException(String message) {
        super(message);
    }

    /**
     * Створює виняток із повідомленням і першопричиною.
     *
     * @param message опис незавершеної операції
     * @param cause початкове джерело помилки
     */
    public DataStorageException(String message, Throwable cause) {
        super(message, cause);
    }
}
