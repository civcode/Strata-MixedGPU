# Key: what is in the measurements

`reference.py` computes the right figures from the files alone; `make_data.py` makes the files. Times are UTC, March 2028.

| No. | Where | What | What the rules ask for |
|---:|---|---|---|
| 1 | L01 | 23, 01:30 to 03:40, 14 readings up to -11.84 °C | the only critical excursion: 140 minutes, 6.16 degrees above the limit, 584 degree minutes; the compressor stood still (energy) |
| 2 | L01, L02 | every 8 hours two readings above the limit | defrosting, 21 short series each, no excursions |
| 3 | L02 | 22, 14:20 to 17:50: 22 readings missing | gap |
| 4 | L02 | four times 85.00 | sensor error, counts as missing; two of them side by side make a gap of 30 minutes |
| 5 | L03 | separator `;`, decimal comma, German date, local time | detected |
| 6 | L03 | 26: the clock jumps from 02:00 to 03:00 | no gap: 1,008 readings without interruption |
| 7 | L03 | 24, 12:00 to 12:40, 5 readings up to 9.10 °C | excursion, 50 minutes, 2.10 degrees, therefore major; the door was open from 11:48:10 to 12:41:30 |
| 8 | L04 | Fahrenheit until 24, 09:50, Celsius from 10:00 | change of unit |
| 9 | L04 | 21, 09:00 to 09:20, 3 readings above the limit | exactly 30 minutes: no excursion |
| 10 | L04 | battery down to 2.86 V | warning, later alarm |
| 11 | L05 | 22, 20:00 to 23, 04:50: always 13.52 | frozen sensor, 53 valid readings, with one `ERR` among them |
| 12 | L05 | four times `ERR` | sensor error |
| 13 | L06 | 12 readings twice | duplicates |
| 14 | L06 | two blocks of 30 lines in the wrong order | sorted and reported |
| 15 | L06 | two empty fields | missing |
| 16 | L06 | no limits | no excursions, no decision by limits |
| 17 | doors | Dairy, 25, 19:30:05: never closed | open until the end of the week, reported |
| 18 | energy | Ripening room: the meter passes 99,999.9 | 151.6 kWh in the week, not a negative number |

**Decisions:** Freezer A not acceptable; Chill room, Dairy and Ripening room to be checked; Freezer B in order (coverage 97.4 per cent). The loading dock has no limits.

| Room | Valid | Coverage % | Mean °C | MKT °C | Energy kWh |
|---|---:|---:|---:|---:|---:|
| Freezer A | 1,008 | 100.0 | -21.65 | -21.43 | 681.9 |
| Freezer B | 982 | 97.4 | -21.30 | -21.20 | 659.6 |
| Chill room | 1,008 | 100.0 | 4.43 | 4.44 | 368.9 |
| Dairy | 1,008 | 100.0 | 4.00 | 4.01 | 268.1 |
| Ripening room | 951 | 94.3 | 13.41 | 13.41 | 151.6 |
| Loading dock | 1,006 | 99.8 | 9.04 | 9.80 | - |
