INSERT INTO "coastal_locations" (name, state, lat, lng, elevation, distance_km, rainfall_mm, sea_level_rise, erosion_rate, pop_density, flood_freq, risk_level, risk_probability) VALUES
    ('Mangaluru Coast', 'Karnataka', 12.9141, 74.856, 4.2, 0.8, 3450.0, 3.8, 3.4, 4200, 7, 'High Risk', 88.5),
    ('Karwar Bay', 'Karnataka', 14.8185, 74.1416, 11.5, 2.5, 3100.0, 2.9, 1.8, 1800, 3, 'Medium Risk', 64.2),
    ('Udupi Malpe Beach', 'Karnataka', 13.3524, 74.7037, 3.8, 0.5, 3600.0, 3.9, 3.9, 3100, 8, 'High Risk', 91.2),
    ('Kochi Fort Shoreline', 'Kerala', 9.9658, 76.2421, 2.1, 0.4, 3050.0, 4.2, 4.5, 7800, 9, 'High Risk', 94.6),
    ('Alappuzha Coast', 'Kerala', 9.4981, 76.3388, 1.8, 0.3, 2980.0, 4.4, 4.8, 5400, 10, 'High Risk', 96.1),
    ('Kozhikode Beach', 'Kerala', 11.2588, 75.7804, 8.4, 1.9, 3200.0, 3.1, 2.2, 4900, 4, 'Medium Risk', 68.0),
    ('Marina Beach, Chennai', 'Tamil Nadu', 13.05, 80.2824, 3.5, 0.6, 1400.0, 4.1, 3.7, 9800, 8, 'High Risk', 89.4),
    ('Kanyakumari Cape', 'Tamil Nadu', 8.0883, 77.5385, 14.2, 2.2, 1150.0, 2.8, 2.1, 2600, 3, 'Medium Risk', 59.5),
    ('Rameswaram Island', 'Tamil Nadu', 9.2876, 79.3129, 2.5, 0.4, 980.0, 4.3, 4.1, 2200, 7, 'High Risk', 85.7),
    ('Panaji Miramar', 'Goa', 15.482, 73.8075, 6.5, 1.2, 2900.0, 3.2, 2.4, 3300, 4, 'Medium Risk', 66.8),
    ('Palolem South Cove', 'Goa', 15.01, 74.0232, 18.0, 4.5, 2850.0, 2.1, 0.9, 950, 1, 'Low Risk', 82.4),
    ('Colaba Mumbai Coast', 'Maharashtra', 18.9067, 72.8147, 2.8, 0.3, 2400.0, 4.5, 3.2, 11500, 9, 'High Risk', 95.3),
    ('Ratnagiri Coastline', 'Maharashtra', 16.9902, 73.312, 15.6, 3.8, 3150.0, 2.4, 1.4, 1400, 2, 'Low Risk', 79.0),
    ('Alibaug Shore', 'Maharashtra', 18.6414, 72.8722, 5.2, 1.1, 2350.0, 3.5, 2.9, 2800, 5, 'Medium Risk', 71.4),
    ('Visakhapatnam RK Beach', 'Andhra Pradesh', 17.7143, 83.3236, 4.8, 0.7, 1250.0, 4.0, 4.3, 6200, 8, 'High Risk', 90.8),
    ('Kakinada Bay', 'Andhra Pradesh', 16.9891, 82.2475, 2.4, 0.5, 1180.0, 4.2, 3.8, 4100, 7, 'High Risk', 87.9),
    ('Nellore Pulicat Coast', 'Andhra Pradesh', 14.4426, 80.15, 16.5, 5.2, 1050.0, 2.0, 1.1, 1100, 1, 'Low Risk', 84.5);
--> statement-breakpoint
INSERT INTO "predictions" (location_name, state, elevation, distance_km, rainfall_mm, sea_level_rise, erosion_rate, pop_density, flood_freq, predicted_risk, probability, timestamp) VALUES
    ('Kochi Fort Shoreline', 'Kerala', 2.1, 0.4, 3050.0, 4.2, 4.5, 7800, 9, 'High Risk', 94.6, '2026-11-29 21:09'),
    ('Final check', 'Goa', 5.5, 1.2, 2200.5, 2.4, 1.3, 1000.5, 2.5, 'Medium Risk', 88.1, '2026-12-01 23:13:34'),
    ('Mangaluru Coast', 'Karnataka', 4.2, 0.8, 3450.0, 3.8, 3.4, 4200, 7, 'High Risk', 58.2, '2026-12-01 23:17:24'),
    ('Udupi Malpe Beach', 'Karnataka', 3.8, 0.5, 3600.0, 3.9, 3.9, 3100, 8, 'High Risk', 78.3, '2026-12-01 23:17:40'),
    ('Udupi Malpe Beach', 'Karnataka', 3.5, 0.2, 3677.0, 3.9, 3.9, 3100, 8, 'High Risk', 73.3, '2026-12-01 23:18:01'),
    ('Udupi Malpe Beach', 'Karnataka', 3.5, 0.2, 3677.0, 3.9, 4.1, 3180, 9, 'High Risk', 82.4, '2026-12-01 23:18:18'),
    ('Mangaluru Coast', 'Karnataka', 4.2, 0.8, 3450.0, 3.8, 3.4, 4200, 7, 'High Risk', 58.2, '2026-12-02 00:33:40');
