# Key: what is in the tool library's data

Today is Tuesday, 16 May 2028. 102 bookings; `make_data.py --check` finds the ten wrong ones.

## Bookings that break a rule

| Booking | Member, item | Days | Rule |
|---|---|---|---|
| B091 | M06, T30 projector | 30 May | no copy is free: B003 has it from 30 May to 2 June |
| B092 | M09, T12 lawn aerator | 10 June | no day for the check: B034 returns it on 9 June, 10 June is the check |
| B093 | M12, T19 extension ladder | 4 to 11 July | 8 days, 5 are allowed |
| B094 | M15, T24 tent | 9 to 15 July | begins on a Sunday |
| B095 | M18, T08 tile cutter | 24 to 26 May | in repair until 27 May |
| B096 | M99, T17 wheelbarrow | 5 to 6 July | unknown member |
| B097 | M03, T33 folding table | 8 to 6 July | ends before it begins |
| B098 | M24, T29 canoe | 22 to 26 August | booked 104 days in advance, 90 are allowed |
| B099 | M27, T41 | 5 to 6 July | neither the member nor the item exists |
| B102 | M02, T37 electricity meter | 18 to 20 July | third item of a basic member (with B100 and B101) |

## Late returns

| Booking | Item | Last day | Returned | Open days late | Late fee, euros |
|---|---|---|---|---:|---:|
| B010 | T28 cool box | 13 May | overdue | 1 | 2.50 |
| B052 | T16 seed spreader | 10 May | overdue | 4 | 6.00 |
| B054 | T35 laser distance meter | 13 May | overdue | 1 | 2.00 |
| B057 | T18 step ladder | 11 March | 15 March | 2 | 3.00 |
| B059 | T09 heat gun | 4 May | 12 May | 6 | 12.00 |
| B067 | T19 extension ladder | 1 April | 6 April | 3 | 12.00 |
| B071 | T04 circular saw | 12 April | 25 April | 9 | 40.50 |
| B076 | T37 electricity meter | 10 March | 15 March | 3 | 1.50 |
| B081 | T06 belt sander | 4 March | 7 March | 1 | 4.00 |
| B088 | T17 wheelbarrow | 2 May | 6 May | 4 | 6.00 |
| B090 | T39 dehydrator | 30 March | 31 March | 1 | 2.00 |

The overdue ones are counted until today. 13 May is a Saturday: Sunday and Monday do not count.

## Other traps

- **Waiting list for the projector (T30):** the file is not sorted. By time: M05, M21, M11. M05 owes 27.50 euros and is passed over but keeps the place; M21 owes exactly 20.00 and may book. So the offer goes to **M21**.
- **Closed days:** 25 May and 15 June are a Thursday, closed as an exception.
- **From the disk:** `fetch` of a JSON file does not work without a server; the prompt asks for a JavaScript file.
