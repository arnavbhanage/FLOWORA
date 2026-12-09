"""Summarize VED trip coverage without extrapolating sparse telemetry."""
import pandas as pd
from flowora.data_engine.preprocess import publish


def summarize(db, raw, out, report):
    static = pd.concat([
        pd.read_excel(p).rename(columns={'EngineType': 'Vehicle Type'})
        for p in sorted(raw.glob('VED_Static*.xlsx'))
    ])
    static = static[['VehId','Vehicle Type']].drop_duplicates()
    if static.VehId.duplicated().any():
        raise ValueError('Conflicting static vehicle labels')
    db.register('vehicle_types', static)
    results = []
    for path in sorted(raw.glob('VED_DynamicData*/*.csv')):
        frame = pd.read_csv(path, usecols=['VehId','Trip','DayNum','Timestamp(ms)',
                                          'Vehicle Speed[km/h]','Engine RPM[RPM]','Fuel Rate[L/hr]'])
        db.register('week_samples', frame)
        results.append(db.execute("""
            SELECT VehId vehicle_id, Trip trip_id, min(DayNum) day_number,
                   count(*) samples, count(DISTINCT "Timestamp(ms)") unique_offsets,
                   count("Fuel Rate[L/hr]") recorded_fuel_rate,
                   count(*) FILTER (WHERE "Fuel Rate[L/hr]" < 0) negative_fuel_rate,
                   count(*) FILTER (WHERE "Vehicle Speed[km/h]" < 0 OR "Vehicle Speed[km/h]" > 250) flagged_speed,
                   count(*) FILTER (WHERE "Engine RPM[RPM]" < 0 OR "Engine RPM[RPM]" > 10000) flagged_rpm,
                   min("Timestamp(ms)") first_offset_ms, max("Timestamp(ms)") last_offset_ms
            FROM week_samples GROUP BY VehId, Trip
        """).fetchdf())
        db.unregister('week_samples')
    db.register('weekly_trip_parts', pd.concat(results, ignore_index=True))
    query = """
        SELECT vehicle_id, trip_id,
               DATE '2017-11-01' + CAST(floor(min(day_number))-1 AS INT) trip_start_day,
               max("Vehicle Type") powertrain, sum(samples) samples,
               sum(recorded_fuel_rate) recorded_fuel_rate,
               sum(samples-unique_offsets) repeated_offsets_within_file,
               sum(negative_fuel_rate) negative_fuel_rate, sum(flagged_speed) flagged_speed,
               sum(flagged_rpm) flagged_rpm, count(*) source_file_parts,
               min(first_offset_ms) first_offset_ms, max(last_offset_ms) last_offset_ms,
               CAST(NULL AS DOUBLE) fuel_litres
        FROM weekly_trip_parts LEFT JOIN vehicle_types ON vehicle_id=VehId GROUP BY vehicle_id, trip_id
    """
    publish(db,out,report,'ved_trips',query)
    for freq in ('day','week','month'):
        publish(db,out,report,'ved_'+freq,f"""
            SELECT vehicle_id, CAST(date_trunc('{freq}', trip_start_day) AS DATE) period,
                   count(*) observed_trip_starts, sum(samples) samples,
                   sum(recorded_fuel_rate) recorded_fuel_rate,
                   'recorded_telemetry_only' coverage_basis
            FROM ({query}) GROUP BY ALL
        """)
