@@ -1,20 +1,42 @@
# GoComics Scraper V2

Local GoComics archive downloader and EPUB/CBZ creator.
Windows desktop app for downloading GoComics strips by date range and exporting them for local reading.

## What it does
## Features

- Downloads comic strips by date range
- Supports retry, cache, validation, and duplicate detection
- Exports to EPUB and CBZ
- Runs as a Windows desktop app
- Download strips by comic slug and date range
- Retry failed or missing dates
- Cache results locally
- Validate image files
- Detect duplicate images
- Export to EPUB and CBZ
- Save and load settings locally
- Built-in Windows GUI

## Release 1.00

The Windows build is stored locally in `release/GocomicScraper V2.exe`.
That file is intended as the GitHub Release asset for version `1.00`.
This repository includes the source code and the first public Windows release.

## Source
- Source: `src/gocomics_downloader_v2.py`
- App icon: `gocomic_ico.ico`
- Release asset: `release/GocomicScraper V2.exe`

The editable source lives in `src/gocomics_downloader_v2.py`.
## Running the app

If you want to run from source:

1. Install Python 3.10+.
2. Install dependencies if needed.
3. Run `src/gocomics_downloader_v2.py`.

The Windows release is also attached in GitHub Releases for version `v1.00`.

## Repository layout

- `src/` - editable source
- `release/` - packaged release artifact
- `gocomic_ico.ico` - app icon

## Notes

This app is intended for local use and personal archives. It does not include any hosted comic content.
