#!/usr/bin/env python3
"""
Generate per-country channel TXT files from an existing M3U file in the repository.

Usage:
  - Place this script at repo root and run: python3 scripts/generate_country_txts.py
  - By default it uses a small built-in sample list of countries (for safety).
  - To generate all countries, provide a file named countries_list.csv with lines:
      continent,Country_Name
    Example:
      asia,China
      americas,United_States

Outputs are written under ./output/<continent>/<Country_Name>.txt
Each line in the output file has the format:
    Name | URL | group-title | tvg-logo

This script reads the source M3U at us/channels.m3u (relative to repo root).
"""

import os
import re
import csv
from pathlib import Path

REPO_M3U_PATH = Path('us/channels.m3u')
DEFAULT_OUTPUT_DIR = Path('output')

EXTINF_RE = re.compile(r'^#EXTINF:-?\d+\s*(.*),(.*)$')
ATTR_RE = re.compile(r'(\w+?)="(.*?)"')


def parse_m3u(m3u_path):
    entries = []
    if not m3u_path.exists():
        raise FileNotFoundError(f"M3U source file not found at {m3u_path}")

    with m3u_path.open('r', encoding='utf-8') as f:
        lines = [ln.rstrip('\n') for ln in f]

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith('#EXTINF'):
            m = EXTINF_RE.match(line)
            if m:
                attr_text = m.group(1)
                name = m.group(2).strip()
                attrs = {k: v for (k, v) in ATTR_RE.findall(attr_text)}
                # next non-empty line is URL
                j = i + 1
                url = ''
                while j < len(lines):
                    candidate = lines[j].strip()
                    if candidate == '' or candidate.startswith('#'):
                        j += 1
                        continue
                    url = candidate
                    break
                entries.append({
                    'name': attrs.get('tvg-name', name) or name,
                    'url': url,
                    'group': attrs.get('group-title', ''),
                    'logo': attrs.get('tvg-logo', ''),
                })
                i = j
        i += 1
    return entries


def load_countries_list(csv_path):
    """Expect CSV with two columns: continent,country (no header)"""
    if not csv_path.exists():
        return None
    mapping = {}
    with csv_path.open('r', encoding='utf-8') as fh:
        reader = csv.reader(fh)
        for row in reader:
            if not row: 
                continue
            if len(row) < 2:
                continue
            continent = row[0].strip()
            country = row[1].strip()
            mapping.setdefault(continent, []).append(country)
    return mapping


def make_output_files(entries, countries_by_continent, output_dir=DEFAULT_OUTPUT_DIR):
    created = []
    for continent, countries in countries_by_continent.items():
        for country in countries:
            # normalize country name to file-friendly (keep underscores/spaces as provided)
            out_dir = output_dir / continent
            out_dir.mkdir(parents=True, exist_ok=True)
            filename = out_dir / f"{country}.txt"
            with filename.open('w', encoding='utf-8') as fh:
                for e in entries:
                    line = f"{e['name']} | {e['url']} | {e['group']} | {e['logo']}\n"
                    fh.write(line)
            created.append(str(filename))
    return created


if __name__ == '__main__':
    # parse M3U
    try:
        entries = parse_m3u(REPO_M3U_PATH)
    except Exception as exc:
        print('Error parsing M3U:', exc)
        raise

    # attempt to load countries_list.csv from repo root
    csv_path = Path('countries_list.csv')
    countries = load_countries_list(csv_path)

    if countries is None:
        # default sample mapping (for safety). Replace countries_list.csv with a full list to generate all.
        countries = {
            'americas': ['United_States', 'Canada', 'Mexico'],
            'asia': ['China', 'Japan', 'India'],
            'europe': ['United_Kingdom', 'Germany', 'France'],
            'africa': ['South_Africa', 'Nigeria'],
            'oceania': ['Australia', 'New_Zealand']
        }
        print('No countries_list.csv found — using default sample list. Create countries_list.csv to generate custom/full lists.')

    created_files = make_output_files(entries, countries)
    print(f'Created {len(created_files)} files under {DEFAULT_OUTPUT_DIR}/')
