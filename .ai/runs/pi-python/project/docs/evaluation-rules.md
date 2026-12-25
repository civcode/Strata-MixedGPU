# Evaluation Rules for the Cold Store

Valid from 1 January 2028. The weekly report is made from the files in `data/`.

## 1. The files

- `loggers.csv`: one line per logger with room, kind of room, limits in degrees Celsius, unit of the logger and clock (`UTC` or `local`).
- `readings-LNN.csv`: one reading every 10 minutes: time, temperature, relative humidity in per cent, battery in volts. The format differs between the devices: separator, decimal sign and date format have to be detected.
- `doors.csv`: opening and closing of the doors, UTC.
- `energy.csv`: readings of the electricity meters every hour, UTC. The meters have five digits before the decimal point and start again at 0 after 99,999.9.

Local time is Central European Time. Summer time begins on 26 March 2028 at 02:00, when the clock goes to 03:00. The report is written in UTC.

## 2. Cleaning

Nothing is dropped silently. Every reading that is changed or left out is listed with logger, time, original value and reason.

1. **Sensor error:** text instead of a number, an empty field, or exactly 85.00 degrees. The reading counts as missing.
2. **Duplicates:** the same time and the same values count once. The same time with different values is an error that is reported.
3. **Order:** readings are sorted by time. The number of readings out of order is reported.
4. **Unit:** everything is converted to degrees Celsius. A logger may change its unit during the week (after an update); such a change shows as a jump that is not physically possible, and has to be detected and reported.
5. **Gap:** more than 15 minutes between two valid readings.
6. **Frozen sensor:** the same temperature to two decimals for at least 3 hours. The readings are marked as unreliable and do not count for the statistics.
7. **Battery:** a warning below 3.00 V, an alarm below 2.90 V.

## 3. Figures per room

- Number of expected, received and valid readings, coverage in per cent (valid / expected).
- Minimum, maximum, mean, median, standard deviation, 5th and 95th percentile (linear interpolation).
- **Mean kinetic temperature** with an activation energy of 83.144 kJ/mol and R = 8.3144 J/(mol K):
  T_K = (dH/R) / (-ln(mean(exp(-dH / (R T_i))))), temperatures in kelvin, result in degrees Celsius.
- Energy per day in kWh, and energy per degree of difference to the loading dock.
- Door openings per day, total and longest time open. A door that was never closed is reported; it counts as open until the end of the week.

## 4. Excursions

- An excursion is an unbroken series of valid readings outside the limits. Its duration is the number of readings times 10 minutes.
- Only a series **longer than 30 minutes** is an excursion. Shorter ones (defrosting) are counted separately.
- A missing reading ends a series, unless the readings on both sides are outside the limits and the gap is at most 20 minutes.
- For each one: begin, end, duration, highest deviation from the limit, degree minutes (sum of the deviations times 10 minutes), doors that were open at the time or up to 15 minutes before, and the energy used in these hours compared with the
  same hours of the other days.
- **Severity:** minor up to 60 minutes and up to 2 degrees; critical above 120 minutes or above 5 degrees; otherwise major.

## 5. The report

It begins with the decision for each room: in order, to be checked, or not acceptable. Not acceptable: a critical excursion, or coverage below 90 per cent. To be checked: any other excursion, a frozen sensor, a unit change, a battery alarm, or a door that was never closed.
