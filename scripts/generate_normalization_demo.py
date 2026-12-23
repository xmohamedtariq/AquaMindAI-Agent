"""Reproducible synthetic cases; NOT real plant telemetry or validation."""
import csv
from datetime import datetime, timedelta, timezone
from math import exp, log
from pathlib import Path


def main(root: Path = Path(__file__).resolve().parents[1] / 'data'):
    root.mkdir(parents=True, exist_ok=True)
    for name, degradation in [('normalization_cooling_only_synthetic.csv', False),
                              ('normalization_true_decline_synthetic.csv', True)]:
        rows = []
        for i in range(12):
            t = 25 if i < 3 else 20
            loss = 0.15 if degradation and i >= 6 else 0
            # Constant recovery and effective driving pressure, changing water
            # permeability with temperature; reduce permeability independently
            # in the fault scenario. No labels are fed to diagnostic rules.
            cfc = 35000 * log(1 / (1 - .45)) / .45
            pi = (0.0117 * cfc - 34) / 14.23 * (t + 320) / 345
            factor = exp((2640 if t >= 25 else 3020) * (1/298 - 1/(273+t)))
            q = 45 * factor * (1-loss)
            feed = q/.45
            pf = 20 + 1 + 1 + pi
            rows.append(dict(timestamp=(datetime(2026,12,1,tzinfo=timezone.utc)+timedelta(minutes=5*i)).isoformat(),
                             normalization_units='bar;m3/h;mg/L;C', normalization_reference=int(i<3),
                             temperature=t, feed_pressure=round(pf,8), concentrate_pressure=round(pf-2,8),
                             permeate_pressure=1, feed_flow=round(feed,8), permeate_flow=round(q,8),
                             concentrate_flow=round(feed-q,8), feed_tds=35000, permeate_tds=350,
                             specific_energy_consumption=3.2))
        with (root/name).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)


if __name__ == '__main__':
    main()
