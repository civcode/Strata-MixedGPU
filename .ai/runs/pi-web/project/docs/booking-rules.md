# Booking Rules of the Tool Library

Valid from 1 January 2028. The data in `data/` is the state of **16 May 2028**; the app uses this day as "today", and the user can change it in the settings.

## 1. Opening days

- Items are handed out and returned only on open days: Tuesday to Saturday.
- Also closed: 25 May and 15 June 2028.

## 2. Bookings

1. The first and the last day both count. A booking from Tuesday to Thursday is three days long.
2. The first and the last day have to be open days. Closed days in between are allowed and count.
3. The maximum length depends on the category (`max_days`).
4. A booking can be made at most 90 days in advance.
5. An item has one or several copies. On no day may more copies be booked than there are.
6. Some categories need a check after the return (`check_after_return`). The copy is then not available on the **next open day** after the return, and can be handed out again on the open day after that.
   In all other categories a copy can be handed out again on the day **after** the last day of the booking.
7. An item that is being repaired cannot be booked for days up to and including `repair_until`.
8. A member of the type `basic` may have 2 items at the same time, a member of the type `plus` 5. Reservations count.
9. A member who owes **more than** 20 euros cannot book until it is paid.
10. If two bookings do not fit together, the one with the higher number is wrong.

## 3. Fees

- Fee: `fee_per_day` for every day of the booking on which the library is open.
- Members of the type `plus` pay 20 per cent less. The result is rounded to 10 cents.
- Late return: `fee_per_day` for every open day after the last day of the booking, without the reduction, at most half of the item's `value`.
- Damage: the amount is entered by hand, with a note. It cannot be higher than the value.

## 4. Waiting list

- If no copy is free, a member can go on the waiting list of the item. The order is the time of the entry.
- When a copy becomes free, it is offered to the first member on the list who is allowed to book. The offer is valid until the end of the third open day.
- Members who cannot book at the moment keep their place, but are passed over.

## 5. States of a booking

`reserved` → `out` → `returned`, or `reserved` → `cancelled`. A booking is overdue if it is `out` and its last day is over. Nothing is deleted.
