Your task is to create a Python command line program that evaluates the measurements of a cold store. The folder data/ contains one week of measurements from six loggers, the doors and the electricity meters. The devices write different formats, and the data contains errors. docs/evaluation-rules.md says how the evaluation has to be done. Read the rules completely and look at the beginning of every data file before you write code.

Work in this order. Every step includes its tests, and the tests have to pass before the next step begins.

1. Package coldstore/ with a command line entry point (python3 -m coldstore), a data model with dataclasses and type hints, and clear error messages for missing or damaged files.
2. Reader for all file formats: detect separator, decimal sign, date format and time zone, including the change to summer time.
3. Cleaning as in section 2 of the rules, with a complete log of every changed or omitted reading.
4. Detection of a change of unit during the week, of gaps and of frozen sensors.
5. Statistics per room and the mean kinetic temperature as in section 3.
6. Excursions with severity, doors and energy as in section 4.
7. Energy: daily use per room, with a meter that starts again at 0.
8. Command "check": prints the problems of the data files as a table.
9. Command "report": writes the weekly report as Markdown and as one self-contained HTML file.
10. Charts for the HTML report as SVG, drawn by your own code: temperature of every room with its limits and the excursions marked, door openings, energy per day.
11. Command "export": cleaned readings, excursions and daily figures as CSV and as JSON.
12. Command "compare": two weeks side by side. Write a generator for a second, invented week with other errors to test it.
13. Configuration file (TOML) for limits, durations and thresholds, with validation and a command that writes the default configuration.
14. Command "watch": reads a growing file line by line and reports excursions as soon as they are certain.
15. README.md with installation, examples for every command and an explanation of the results of this week.

Then review the whole program: compare every rule in docs/evaluation-rules.md with the code, calculate the most important figures in a second, independent way, look for wrong results at the boundaries (first and last reading, exactly 30 minutes, gaps inside an excursion), improve names, structure and speed, and extend the tests. Do not stop to summarize; continue with the next step until you are stopped.

Rules:
- Python standard library only, no other packages. Use unittest for the tests.
- Do not use the internet.
- Do not change the files in data/ and docs/. Do not modify any files outside of the folder you were started in.
- Small modules with one purpose each; no file longer than 400 lines.
- Write code, comments and texts in English.
