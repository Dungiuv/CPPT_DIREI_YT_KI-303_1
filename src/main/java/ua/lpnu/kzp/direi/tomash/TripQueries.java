package ua.lpnu.kzp.direi.tomash;

import java.time.LocalDate;
import java.util.Comparator;
import java.util.DoubleSummaryStatistics;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/**
 * Provides declarative Stream API queries over trip collections.
 *
 * <p>Each query creates a new stream from the supplied collection and leaves
 * the source collection unchanged.</p>
 */
public final class TripQueries {
    /** Strict lower bound for the distance query, in kilometers. */
    private static final double DISTANCE_THRESHOLD_KM = 100.0;

    /** Orders longer trips first and earlier dates first when distances tie. */
    private static final Comparator<Trip> TOP_TRIP_ORDER =
            Comparator.comparingDouble(Trip::getKilometers)
                    .reversed()
                    .thenComparing(Trip::getDate);

    /** Prevents instantiation of this stateless query utility. */
    private TripQueries() {
    }

    /**
     * Selects trips whose distance is strictly greater than 100 kilometers.
     *
     * @param trips source trips
     * @return matching trips in their original encounter order
     * @throws NullPointerException if {@code trips} is {@code null}
     */
    public static List<Trip> tripsOver100Km(List<Trip> trips) {
        return stream(trips)
                .filter(trip -> trip.getKilometers() > DISTANCE_THRESHOLD_KM)
                .toList();
    }

    /**
     * Maps trips to unique vehicle names in their first-encounter order.
     *
     * @param trips source trips
     * @return distinct vehicle names in their original encounter order
     * @throws NullPointerException if {@code trips} is {@code null}
     */
    public static List<String> vehicleNames(List<Trip> trips) {
        return stream(trips)
                .map(Trip::getVehicle)
                .distinct()
                .toList();
    }

    /**
     * Groups trips by vehicle and calculates each vehicle's weighted fuel
     * consumption per 100 kilometers from its total fuel and distance.
     *
     * <p>A vehicle with zero total distance has a reported consumption of
     * {@code 0.0}, matching the fleet report's zero-distance convention.</p>
     *
     * @param trips source trips
     * @return map from vehicle name to fuel consumption in liters per 100 km
     * @throws NullPointerException if {@code trips} is {@code null}
     */
    public static Map<String, Double> fuelConsumptionPer100KmByVehicle(List<Trip> trips) {
        return stream(trips)
                .collect(Collectors.groupingBy(
                        Trip::getVehicle,
                        Collectors.teeing(
                                Collectors.summingDouble(Trip::getKilometers),
                                Collectors.summingDouble(Trip::getFuelLiters),
                                (totalKm, totalFuel) -> totalKm == 0.0
                                        ? 0.0 : totalFuel / totalKm * 100.0)));
    }

    /**
     * Summarizes trip distances.
     *
     * <p>For an empty collection the statistics have count, sum and average
     * {@code 0.0}, minimum {@link Double#POSITIVE_INFINITY}, and maximum
     * {@link Double#NEGATIVE_INFINITY}.</p>
     *
     * @param trips source trips
     * @return count, sum, average, minimum, and maximum distance statistics
     * @throws NullPointerException if {@code trips} is {@code null}
     */
    public static DoubleSummaryStatistics mileageStatistics(List<Trip> trips) {
        return stream(trips)
                .collect(Collectors.summarizingDouble(Trip::getKilometers));
    }

    /**
     * Sums the actual fuel values recorded for the trips.
     *
     * @param trips source trips
     * @return total actual fuel in liters, or {@code 0.0} for an empty collection
     * @throws NullPointerException if {@code trips} is {@code null}
     */
    public static double totalFuelLiters(List<Trip> trips) {
        return stream(trips)
                .mapToDouble(Trip::getFuelLiters)
                .sum();
    }

    /**
     * Returns up to {@code limit} trips ordered by descending distance and then
     * ascending date.
     *
     * @param trips source trips
     * @param limit maximum number of results
     * @return the first trips under the composed ordering
     * @throws NullPointerException if {@code trips} is {@code null}
     * @throws IllegalArgumentException if {@code limit} is negative
     */
    public static List<Trip> topTrips(List<Trip> trips, int limit) {
        if (limit < 0) {
            throw new IllegalArgumentException("Кількість результатів не може бути від'ємною");
        }

        return stream(trips)
                .sorted(TOP_TRIP_ORDER)
                .limit(limit)
                .toList();
    }

    /**
     * Finds the first trip matching the vehicle name and date.
     *
     * @param trips source trips
     * @param vehicle vehicle name to find
     * @param date trip date to find
     * @return the first matching trip, or {@link Optional#empty()} if none exists
     * @throws NullPointerException if any argument is {@code null}
     */
    public static Optional<Trip> findByVehicleAndDate(
            List<Trip> trips, String vehicle, LocalDate date) {
        Objects.requireNonNull(vehicle, "Назва транспортного засобу не може бути null");
        Objects.requireNonNull(date, "Дата поїздки не може бути null");

        return stream(trips)
                .filter(trip -> trip.getVehicle().equals(vehicle) && trip.getDate().equals(date))
                .findFirst();
    }

    /**
     * Creates a fresh stream for a query without retaining or consuming it.
     *
     * @param trips source trips
     * @return a new stream over the source collection
     * @throws NullPointerException if {@code trips} is {@code null}
     */
    private static Stream<Trip> stream(List<Trip> trips) {
        return Objects.requireNonNull(trips, "Список поїздок не може бути null").stream();
    }
}
