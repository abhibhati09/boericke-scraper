# Boericke Materia Medica Scraper

Python scraper for Boericke's Homeopathic Materia Medica.

## Features

- Scrapes all A–Z remedy pages
- Extracts:
  - abbreviation
  - full name
  - common name
  - general description
  - organ sections
  - relationships
- Resumable scraping
- Failed URL logging

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
python scraper.py
```

## Output

- boericke_remedies.json
- sample_output.json
- failed_urls.txt