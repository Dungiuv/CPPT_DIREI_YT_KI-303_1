package ua.lpnu.kzp.direi.tomash;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.DoubleSummaryStatistics;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.junit.jupiter.api.Test;

/** Verifies Stream API queries over mixed trip subtypes. */
class TripQueriesTest {
    /** Verifies the distance filter uses a strict threshold at 100 kilometers. */
    @Test
    void distanceFilterExcludesBoundaryAndKeepsLongerTrips() {
        List<Trip> trips = sampleTrips();

        assertEquals(
                List.of(trips.get(1), trips.get(2), trips.get(3), trips.get(6)),
                TripQueries.tripsOver100Km(trips));
    }

    /** Verifies mapping and distinct preserve first-seen vehicle-name order. */
    @Test
    void mapReturnsVehicleNamesInEncounterOrder() {
        List<Trip> trips = sampleTrips();

        assertEquals(
                List.of("Toyota", "MAN", "Volvo", "Honda", "Mercedes"),
                TripQueries.vehicleNames(trips));
    }

    /** Verifies grouping calculates weighted consumption and handles zero distance. */
    @Test
    void groupingCalculatesConsumptionPerVehicle() {
        Map<String, Double> consumption =
                TripQueries.fuelConsumptionPer100KmByVehicle(sampleTrips());

        assertEquals(Map.of(
                "Toyota", 10.0,
                "MAN", 25.0,
                "Volvo", 0.0,
                "Honda", 10.0,
                "Mercedes", 15.0), consumption);
        assertEquals(Map.of(), TripQueries.fuelConsumptionPer100KmByVehicle(List.of()));
    }

    /** Verifies mileage statistics and their documented empty-input values. */
    @Test
    void mileageStatisticsSummarizeTripsAndEmptyInput() {
        DoubleSummaryStatistics statistics = TripQueries.mileageStatistics(sampleTrips());

        assertEquals(7, statistics.getCount());
        assertEquals(850.0, statistics.getSum());
        assertEquals(0.0, statistics.getMin());
        assertEquals(200.0, statistics.getMax());
        assertEquals(850.0 / 7.0, statistics.getAverage());

        DoubleSummaryStatistics empty = TripQueries.mileageStatistics(List.of());
        assertEquals(0, empty.getCount());
        assertEquals(0.0, empty.getSum());
        assertEquals(0.0, empty.getAverage());
        assertEquals(Double.POSITIVE_INFINITY, empty.getMin());
        assertEquals(Double.NEGATIVE_INFINITY, empty.getMax());
    }

    /** Verifies top-N ordering, tie-breaker, and boundary limits. */
    @Test
    void topTripsSortByDistanceThenDateAndRespectLimit() {
        List<Trip> trips = sampleTrips();
        List<Trip> topFive = TripQueries.topTrips(trips, 5);
        List<Trip> sortedTrips = List.of(
                trips.get(3), trips.get(1), trips.get(2), trips.get(6),
                trips.get(0), trips.get(5), trips.get(4));

        assertEquals(List.of(trips.get(3), trips.get(1), trips.get(2), trips.get(6), trips.get(0)),
                topFive);
        assertEquals(List.of(), TripQueries.topTrips(trips, 0));
        assertEquals(sortedTrips, TripQueries.topTrips(trips, 20));
        assertEquals(sortedTrips, TripQueries.topTrips(trips, trips.size()));
        assertThrows(IllegalArgumentException.class, () -> TripQueries.topTrips(trips, -1));
    }

    /** Verifies search returns the first matching composite key or an empty result. */
    @Test
    void searchReturnsFirstMatchingVehicleAndDateOrEmpty() {
        List<Trip> trips = sampleTrips();
        LocalDate duplicateDate = LocalDate.parse("2026-09-10");

        assertEquals(trips.get(0),
                TripQueries.findByVehicleAndDate(trips, "Toyota", duplicateDate).orElseThrow());
        assertTrue(TripQueries.findByVehicleAndDate(
                trips, "Unknown", LocalDate.parse("2026-09-10")).isEmpty());
    }

    /** Verifies queries leave a mutable source list unchanged. */
    @Test
    void queriesDoNotModifySourceCollection() {
        List<Trip> trips = new ArrayList<>(sampleTrips());
        List<Trip> original = List.copyOf(trips);

        TripQueries.tripsOver100Km(trips);
        TripQueries.vehicleNames(trips);
        TripQueries.fuelConsumptionPer100KmByVehicle(trips);
        TripQueries.mileageStatistics(trips);
        TripQueries.totalFuelLiters(trips);
        TripQueries.topTrips(trips, 5);
        TripQueries.findByVehicleAndDate(trips, "Toyota", LocalDate.parse("2026-09-10"));

        assertEquals(original, trips);
    }

    /** Verifies every query handles an empty source without a null result. */
    @Test
    void allQueriesHandleEmptyCollection() {
        List<Trip> trips = List.of();

        assertEquals(List.of(), TripQueries.tripsOver100Km(trips));
        assertEquals(List.of(), TripQueries.vehicleNames(trips));
        assertEquals(Map.of(), TripQueries.fuelConsumptionPer100KmByVehicle(trips));
        assertEquals(0.0, TripQueries.totalFuelLiters(trips));
        assertEquals(List.of(), TripQueries.topTrips(trips, 5));
        assertTrue(TripQueries.findByVehicleAndDate(
                trips, "Toyota", LocalDate.parse("2026-09-10")).isEmpty());
    }

    /** Compares the stream queries with independent loop-based reference results. */
    @Test
    void streamQueriesMatchLoopBasedReference() {
        List<Trip> trips = sampleTrips();

        List<Trip> filtered = new ArrayList<>();
        LinkedHashSet<String> uniqueNames = new LinkedHashSet<>();
        Map<String, double[]> fuelAndMileageByVehicle = new LinkedHashMap<>();
        DoubleSummaryStatistics mileage = new DoubleSummaryStatistics();
        for (Trip trip : trips) {
            if (trip.getKilometers() > 100.0) {
                filtered.add(trip);
            }
            uniqueNames.add(trip.getVehicle());
            double[] totals = fuelAndMileageByVehicle.computeIfAbsent(
                    trip.getVehicle(), ignored -> new double[2]);
            totals[0] += trip.getKilometers();
            totals[1] += trip.getFuelLiters();
            mileage.accept(trip.getKilometers());
        }

        Map<String, Double> consumptionByVehicle = new LinkedHashMap<>();
        fuelAndMileageByVehicle.forEach((vehicle, totals) ->
                consumptionByVehicle.put(vehicle,
                        totals[0] == 0.0 ? 0.0 : totals[1] / totals[0] * 100.0));

        List<Trip> sortedTrips = new ArrayList<>(trips);
        sortedTrips.sort(Comparator.comparingDouble(Trip::getKilometers)
                .reversed()
                .thenComparing(Trip::getDate));
        List<Trip> topFive = sortedTrips.subList(0, Math.min(5, sortedTrips.size()));

        Optional<Trip> firstMatch = Optional.empty();
        for (Trip trip : trips) {
            if (trip.getVehicle().equals("Toyota")
                    && trip.getDate().equals(LocalDate.parse("2026-09-10"))) {
                firstMatch = Optional.of(trip);
                break;
            }
        }

        assertEquals(filtered, TripQueries.tripsOver100Km(trips));
        assertEquals(List.copyOf(uniqueNames), TripQueries.vehicleNames(trips));
        assertEquals(consumptionByVehicle,
                TripQueries.fuelConsumptionPer100KmByVehicle(trips));
        DoubleSummaryStatistics streamMileage = TripQueries.mileageStatistics(trips);
        assertEquals(mileage.getCount(), streamMileage.getCount());
        assertEquals(mileage.getSum(), streamMileage.getSum());
        assertEquals(mileage.getMin(), streamMileage.getMin());
        assertEquals(mileage.getMax(), streamMileage.getMax());
        assertEquals(mileage.getAverage(), streamMileage.getAverage());
        assertEquals(topFive, TripQueries.topTrips(trips, 5));
        assertEquals(firstMatch, TripQueries.findByVehicleAndDate(
                trips, "Toyota", LocalDate.parse("2026-09-10")));
    }

    private static List<Trip> sampleTrips() {
        return List.of(
                new PassengerTrip("Toyota", "Driver A", 100.0, 10.0,
                        LocalDate.parse("2026-09-10")),
                new CargoTrip("MAN", "Driver B", 200.0, 50.0,
                        LocalDate.parse("2026-09-12")),
                new PassengerTrip("Toyota", "Driver C", 150.0, 15.0,
                        LocalDate.parse("2026-09-08")),
                new PassengerTrip("Toyota", "Driver D", 200.0, 20.0,
                        LocalDate.parse("2026-09-10")),
                new CargoTrip("Volvo", "Driver E", 0.0, 4.0,
                        LocalDate.parse("2026-09-13")),
                new PassengerTrip("Honda", "Driver F", 80.0, 8.0,
                        LocalDate.parse("2026-09-14")),
                new PassengerTrip("Mercedes", "Driver G", 120.0, 18.0,
                        LocalDate.parse("2026-09-15")));
    }
}
