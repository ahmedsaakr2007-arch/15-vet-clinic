# PawsCare

A veterinary clinic and pet adoption centre in one system: a resource calendar with real appointment slots, a pet-first clinical record (visits, vaccines, prescriptions, lab results and weight on one page with tabs), a pharmacy with refills and stock, boarding, billing, and an adoption pipeline.

The pet is the record. The owner hangs off the pet, and the visits, vaccines, prescriptions and lab results hang off the pet too, so the clinic opens one page and sees the whole animal.

| Screenshot | What it shows |
| --- | --- |
| ![Today](docs/screenshots/01-today.png) | Today at the clinic: the day's appointments with their pet, reason and actions, the vaccines due list with overdue marks, work waiting to be signed, and who is boarding. |
| ![The pet record](docs/screenshots/02-pet-record.png) | A pet record: owner, allergies and tags at the top, then Summary, Visits, Vaccines, Medications, Lab results and Weight as tabs. |
| ![A booking confirmation](docs/screenshots/03-booking-confirmation.png) | The confirmation after booking, naming the vaccine the pet is due for. |
| ![A prescription](docs/screenshots/04-prescription.png) | A printable prescription for one medication, with the dose, the days and what to dispense. |
| ![Today at phone width](docs/screenshots/05-today-phone.png) | The same day at 390 px wide: the schedule and the side cards stack, and the page holds the screen width. |
| ![A pet record at phone width](docs/screenshots/06-pet-record-phone.png) | The pet record at 390 px wide. |

The database that ships with the app is made-up sample data: invented pets, owners, vets and visits for a fictional clinic. Nothing in it is a real animal or a real person.

---

## Desktop window

`python app.py` opens the app in a window of its own, never in a browser tab:

1. **pywebview** - a real desktop window (WebView2 on Windows). Install it once with
   `pip install pywebview`. The app still runs without it.
2. **Microsoft Edge or Google Chrome in app mode** - a window with no tabs and no
   address bar, used when pywebview is not installed.
3. **Your default browser** - the last resort, so the app always opens.

The server picks a free port every time, so all the projects can run at the same
time. Closing the window stops the server.

| Switch | What it does |
|---|---|
| `python app.py` | open the app window (the normal way) |
| `python app.py --browser` | use the default browser instead of a window |
| `python app.py --no-window` | serve only, open nothing (tests, servers) |
| `python app.py --check` | build everything and exit |

Building the .exe with auto-py-to-exe: **One File**, **Window Based**, Script
Location `app.py`, Additional Files `web` -> `web` and `data` -> `data`, an icon of your own
(this repository does not ship one), and in Advanced -> Hidden Imports add `webview`,
`webview.platforms.winforms`, `webview.platforms.edgechromium`, `clr` and
`clr_loader`. PyInstaller's bundled hooks then copy the WebView2 and .NET files
by themselves.

## Diagrams

The four design diagrams for the project, drawn before the build, are in `docs/`:

![Use case diagram](docs/01-use-case-diagram.png)
![Activity diagram](docs/02-activity-diagram.png)
![Sequence diagram](docs/03-sequence-diagram.png)
![Data flow diagram](docs/04-data-flow-diagram.png)

## Licence

MIT, in [LICENSE](LICENSE).
