import { doublePrecision, integer, pgTable, text } from 'drizzle-orm/pg-core';

const environmentalColumns = () => ({
  elevation: doublePrecision().notNull(),
  distance_km: doublePrecision().notNull(),
  rainfall_mm: doublePrecision().notNull(),
  sea_level_rise: doublePrecision().notNull(),
  erosion_rate: doublePrecision().notNull(),
  pop_density: doublePrecision().notNull(),
  flood_freq: doublePrecision().notNull(),
});

export const locations = pgTable('coastal_locations', {
  id: integer().primaryKey().generatedByDefaultAsIdentity(),
  name: text().notNull(),
  state: text().notNull(),
  lat: doublePrecision().notNull(),
  lng: doublePrecision().notNull(),
  ...environmentalColumns(),
  risk_level: text().notNull(),
  risk_probability: doublePrecision().notNull(),
});

export const predictions = pgTable('predictions', {
  id: integer().primaryKey().generatedByDefaultAsIdentity(),
  location_name: text().notNull(),
  state: text().notNull(),
  ...environmentalColumns(),
  predicted_risk: text().notNull(),
  probability: doublePrecision().notNull(),
  timestamp: text().notNull(),
});
