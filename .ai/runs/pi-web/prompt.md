Your task is to create a web app for a tool library: a club that lends tools, ladders, tents and other things to its members. The staff at the counter use it on a computer, and members look at the catalogue on their phones. The folder data/ contains categories, items, members, bookings and the waiting list. docs/booking-rules.md contains the rules. Some bookings in the data break the rules. Read the rules completely and look at all data files before you write code.

Work in this order. Finish one step before you begin the next.

1. Structure: index.html, a css/ folder and a js/ folder with small modules. The app has to work when index.html is opened directly from the disk, without a server. Convert the data into a JavaScript file for that, with a script that can be run again.
2. Design: a small design system with CSS custom properties for colors, spacing and type, light and dark theme, and the components the app needs: buttons, cards, forms, tables, tabs, dialogs, messages. It has to look like one carefully designed product, not like a template.
3. Rules: all rules of docs/booking-rules.md as pure functions without any access to the page, with tests.
4. Catalogue: items as cards with a simple drawn SVG icon per category, search, filters for category and availability on a chosen day, sorting, and a detail view with the next free days.
5. Calendar: a week view and a month view with items as rows and bookings as bars, with closed days, repairs and days for the check visible.
6. Booking: a form with member, item and days that explains every broken rule in a clear sentence, shows the fee, and suggests the next possible days or the waiting list.
7. Counter: everything that is handed out or returned today, overdue items, return with late fee and damage note.
8. Members: list and detail view with current items, history, amount owed and payments.
9. Waiting list with offers as in section 4 of the rules.
10. Data check: a page that lists every booking that breaks a rule, with the reason and a way to solve it.
11. Statistics: most borrowed items, use per month and category, income from fees, share of late returns, as SVG charts drawn by your own code.
12. English and German, switched without a reload, including dates and amounts.
13. Saving in the browser, undo for the last actions, export and import of all data as JSON and of the bookings as CSV, with a check of the imported file.
14. Phone layout, complete use by keyboard, correct labels and announcements for screen readers, a print view for the list of the day.
15. README.md for the staff and a second one for developers.

Then review the whole app: compare every rule with the code and the tests, look for mistakes at the boundaries (closed days, last copy, day of the check, exactly 20 euros), check colors for contrast, remove repetitions in HTML, CSS and JavaScript, and improve texts and names. Do not stop to summarize; continue with the next step until you are stopped.

Rules:
- HTML, CSS and JavaScript only. No frameworks, no libraries, no fonts or pictures from elsewhere, no build step.
- Do not use the internet.
- If node is installed, run the tests with it. Otherwise write a page tests.html that runs them in the browser. Do not install anything.
- Do not change the files in data/ and docs/. Do not modify any files outside of the folder you were started in.
- No file longer than 400 lines, except the converted data.
- Write code and comments in English.
