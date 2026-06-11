#!/usr/bin/env python3
import calendar
import json
import os
import argparse
import yaml

from datetime import date, timedelta
from urllib.parse import urlencode
from urllib.request import urlopen


def get_historic_weather_min_max(
    weather_api_key: str | None = None,
    location: str = "Mansfield, United Kingdom",
    start_date: str | date | None = None,
    end_date: str | date | None = None,
    temperature_unit: str = "C",
) -> list[dict]:
    """
    Get historic daily min/max temperatures from World Weather Online.

    By default this fetches yesterday's min/max temperatures for
    Mansfield, United Kingdom.

    Args:
        weather_api_key: World Weather Online API key. If omitted, the function reads
            WORLDWEATHERONLINE_API_KEY from the environment.
        location: Location query, e.g. "Mansfield, United Kingdom".
        start_date: Start date as YYYY-MM-DD or datetime.date.
            Defaults to yesterday.
        end_date: End date as YYYY-MM-DD or datetime.date.
            Defaults to start_date.
        temperature_unit: "C" for Celsius or "F" for Fahrenheit.

    Returns:
        A list of dictionaries containing date, min_temp, max_temp, unit,
        and location.

    Raises:
        ValueError: If required arguments are invalid or the API returns an error.
    """
    weather_api_key = weather_api_key or os.getenv("WORLDWEATHERONLINE_API_KEY")
    if not weather_api_key:
        raise ValueError(
            "Missing API key. Pass api_key or set WORLDWEATHERONLINE_API_KEY."
        )

    if start_date is None:
        start_date = date.today() - timedelta(days=1)

    if end_date is None:
        end_date = start_date

    if isinstance(start_date, date):
        start_date = start_date.isoformat()

    if isinstance(end_date, date):
        end_date = end_date.isoformat()

    temperature_unit = temperature_unit.upper()
    if temperature_unit not in {"C", "F"}:
        raise ValueError('temperature_unit must be "C" or "F".')

    params = {
        "key": weather_api_key,
        "q": location,
        "format": "json",
        "date": start_date,
        "enddate": end_date,
    }

    url = "https://api.worldweatheronline.com/premium/v1/past-weather.ashx"
    request_url = f"{url}?{urlencode(params)}"

    with urlopen(request_url, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))

    data = payload.get("data", {})

    if "error" in data:
        message = data["error"][0].get("msg", "Unknown World Weather Online error")
        raise ValueError(message)

    weather_days = data.get("weather", [])
    if not weather_days:
        raise ValueError("No historic weather data returned.")

    min_key = f"mintemp{temperature_unit}"
    max_key = f"maxtemp{temperature_unit}"

    return [
        {
            "date": weather_day["date"],
            "location": location,
            "min_temp": int(weather_day[min_key]),
            "max_temp": int(weather_day[max_key]),
            "unit": temperature_unit,
        }
        for weather_day in weather_days
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", "--previous-month", action="store_true", help="Return Temps for previous month")
    args = parser.parse_args()

    cfg = yaml.load(open("getweather.yaml", "r"), Loader=yaml.FullLoader)
    api_key = cfg["APIKey"]

    yesterday = date.today() - timedelta(days=1)

    if args.previous_month:
        start = (yesterday - timedelta(yesterday.day)).replace(day=1)
        start_of_month = start.isoformat()
        last_day_number = calendar.monthrange(start.year, start.month)[1]
        end_of_month = start.replace(day=last_day_number).isoformat()
    else:
        start_of_month = yesterday.replace(day=1).isoformat()
        end_of_month = yesterday.isoformat()

    weather = get_historic_weather_min_max(weather_api_key=api_key, start_date=start_of_month, end_date=end_of_month)

    for day in weather:
        print(f"{day['date']},{day['max_temp']},{day['min_temp']}")
