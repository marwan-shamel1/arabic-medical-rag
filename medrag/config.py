"""Single place that decides where data lives. Override with MEDRAG_DATA."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("MEDRAG_DATA", ROOT / "data"))
DATA.mkdir(parents=True, exist_ok=True)


def path(name: str) -> Path:
    """Resolve an artifact name inside the data directory."""
    return DATA / name


# Regulators we ingest. Every passage carries the source and its date.
SOURCES = {
    "fda": {
        "name": "US FDA drug labels",
        "api": "https://api.fda.gov/drug/label.json",
        "dailymed": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=",
    },
    "ema": {
        "name": "EMA centrally authorised medicines",
        "export": "https://www.ema.europa.eu/en/documents/report/medicines-output-medicines-report_en.xlsx",
    },
    "rxclass": {"name": "NLM RxClass", "api": "https://rxnav.nlm.nih.gov/REST/rxclass/class/byDrugName.json"},
}
