import json
from pathlib import Path
from django.conf import settings


def get_data_file(filename):
    """Return the path to a JSON data file under Django's BASE_DIR."""
    return Path(settings.BASE_DIR) / filename


def load_records(filename):
    """Load a list of records from a JSON file, returning [] if missing or empty."""
    filepath = get_data_file(filename)
    if not filepath.exists():
        return []
    content = filepath.read_text(encoding='utf-8').strip()
    if not content:
        return []
    return json.loads(content)


def save_records(filename, records):
    """Write a list of records to a JSON file."""
    filepath = get_data_file(filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(records, f, indent=2)
