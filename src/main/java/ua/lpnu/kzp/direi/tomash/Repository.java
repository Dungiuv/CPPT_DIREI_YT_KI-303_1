package ua.lpnu.kzp.direi.tomash;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.function.Predicate;

/**
 * Зберігає записи параметризованого типу в пам'яті.
 *
 * @param <T> тип записів у сховищі
 */
public final class Repository<T> {
    /** Внутрішня колекція записів. */
    private final List<T> items = new ArrayList<>();

    /** Створює порожнє сховище. */
    public Repository() {
    }

    /**
     * Додає непорожній запис до сховища.
     *
     * @param item запис для збереження
     * @throws NullPointerException якщо запис дорівнює {@code null}
     */
    public void add(T item) {
        items.add(Objects.requireNonNull(item, "Запис сховища не може бути null"));
    }

    /**
     * Повертає незмінний знімок усіх записів.
     *
     * @return незмінний список записів у порядку додавання
     */
    public List<T> all() {
        return List.copyOf(items);
    }

    /**
     * Повертає записи, які задовольняють умову пошуку.
     *
     * @param condition умова фільтрації
     * @return незмінний список записів, що відповідають умові
     * @throws NullPointerException якщо умова дорівнює {@code null}
     */
    public List<T> find(Predicate<? super T> condition) {
        Objects.requireNonNull(condition, "Умова пошуку не може бути null");
        return items.stream().filter(condition).toList();
    }
}
