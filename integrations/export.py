import datetime as dt
import json
import os
from pathlib import Path

import requests
from sqlalchemy import func, select

from integrations import tsdb
from integrations.tsdb import WeatherHourly

DAYS = 7


def main():
    with tsdb.engine().connect() as connection:
        last = connection.scalar(select(func.max(WeatherHourly.date_key)).where(WeatherHourly.trips.is_not(None)))
        end = dt.datetime.strptime(str(last), "%Y%m%d").date()
        start = end - dt.timedelta(days=DAYS - 1)
        rows = connection.execute(
            select(
                func.to_char(func.timezone("America/New_York", WeatherHourly.time), "YYYY-MM-DD HH24:MI").label("local_time"),
                WeatherHourly.borough,
                WeatherHourly.weather_condition,
                WeatherHourly.temperature_c,
                WeatherHourly.precipitation_mm,
                WeatherHourly.trips,
            )
            .where(WeatherHourly.date_key.between(int(f"{start:%Y%m%d}"), last))
            .order_by(WeatherHourly.time, WeatherHourly.borough)
        ).mappings()
        document = {"period_start": start.isoformat(), "period_end": end.isoformat(), "rows": [dict(row) for row in rows]}
    path = Path("build/exports") / f"nyc_weather_{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%M%SZ}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")
    response = requests.post(
        "https://content.dropboxapi.com/2/files/upload",
        headers={
            "Authorization": f"Bearer {os.environ['DROPBOX_TOKEN']}",
            "Dropbox-API-Arg": json.dumps({"path": f"/{path.name}"}),
            "Content-Type": "application/octet-stream",
        },
        data=path.read_bytes(),
        timeout=60,
    )
    response.raise_for_status()
    print(response.json()["path_display"])


if __name__ == "__main__":
    main()
