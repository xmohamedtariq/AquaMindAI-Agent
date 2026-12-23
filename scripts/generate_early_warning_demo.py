"""Generate deterministic, synthetic single-train temporal screening examples."""
import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'data'
SCENARIOS = {
    'early_warning_gradual_synthetic.csv': [45]*5 + [44.7,44.4,44.1,43.8,43.5,43.2,42.75,42.3,41.85,41.4,40.95,40.5,40.05,39.6],
    'early_warning_recovered_synthetic.csv': [45]*5 + [39.6]*4 + [45]*6,
    'early_warning_transient_synthetic.csv': [45]*5 + [39.6] + [45]*8,
}


def generate(root=ROOT):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    start = datetime(2026, 12, 2, tzinfo=timezone.utc)
    for name, values in SCENARIOS.items():
        with (root/name).open('w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp','feed_flow','permeate_flow','concentrate_flow','feed_pressure','concentrate_pressure','feed_tds','permeate_tds','specific_energy_consumption'])
            for i,q in enumerate(values):
                writer.writerow([(start+timedelta(minutes=5*i)).isoformat(),100,q,round(100-q,4),60,58,35000,350,3.2])


if __name__ == '__main__':
    generate()
