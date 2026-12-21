# States Program

A Windows desktop lookup for the 50 U.S. states, written in Python with Tkinter. Explore population, mean elevation, state birds and flowers, capitals, and congressional delegations.

## Requirements

Windows and Python 3 with Tkinter. The image reader uses Windows GDI+, so the program is not currently portable to other operating systems. No third-party Python packages are required. The local project was tested with Python 3.15.

## Run

Download the repository as a ZIP and extract it, or clone it. Keep the Python files, CSV files, and the `birds` and `flowers` folders together. Open a terminal in the extracted project folder and run `py state_lookup.py`.

If `py` is not available, use the command for your Python 3 installation instead. On Windows, IDLE can also open `state_lookup.py` and run it with F5.

## Use

Look up a state by its number (1–50) or name, or select it from the chart. Use the Show and Order controls to change the chart's field and sort order. The state view includes local bird and flower images and information about its senators and representatives.

Select a member's name to open a popup with available background, education, birthplace, portrait, and biography. Member portraits and biographies are fetched from Wikipedia when requested, so those details require an internet connection and may be unavailable if the source changes or cannot be reached.

## Data and sources

`states.csv` contains the state data. Population is from the 2020 Census; mean elevations are rounded estimates. Congressional information is a dated snapshot and may no longer reflect current officeholders.

`sources.txt` and `extra_sources.txt` record the data sources. `bird_images.csv` and the image folders support the local images; `member_links.csv` maps members to Wikipedia articles. Consult source pages and image credits for attribution and reuse terms.
