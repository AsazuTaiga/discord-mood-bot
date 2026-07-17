#!/usr/bin/env python3
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mood_bot import generate_chart, parse_entry_date  # noqa: E402


def main() -> None:
    source = ROOT / 'examples' / 'sample_mood_log.json'
    output = ROOT / 'docs' / 'mood-chart-example.png'
    entries = json.loads(source.read_text(encoding='utf-8'))
    points = [
        (date.isoformat(), int(entry['mood_score']))
        for entry in entries
        if (date := parse_entry_date(entry)) is not None
    ]
    generate_chart(points, output)
    print(output)


if __name__ == '__main__':
    main()
