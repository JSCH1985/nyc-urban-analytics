import great_expectations as gx
import great_expectations.expectations as gxe
import pandas as pd

from integrations import tsdb

BOROUGHS = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
CONDITIONS = ["Clear", "Cloudy", "Fog", "Drizzle", "Rain", "Snow", "Thunderstorm"]
REQUIRED = ["time", "borough", "weather_condition", "temperature_c", "precipitation_mm"]


def report():
    frame = pd.read_sql_table("weather_hourly", tsdb.engine(), columns=[*REQUIRED, "trips"])
    context = gx.get_context(mode="ephemeral")
    batch = (
        context.data_sources.add_pandas(name="tsdb")
        .add_dataframe_asset(name="weather_hourly")
        .add_batch_definition_whole_dataframe(name="all")
        .get_batch(batch_parameters={"dataframe": frame})
    )
    suite = context.suites.add(
        gx.ExpectationSuite(
            name="weather_hourly",
            expectations=[
                *(gxe.ExpectColumnValuesToNotBeNull(column=column) for column in REQUIRED),
                gxe.ExpectCompoundColumnsToBeUnique(column_list=["time", "borough"]),
                gxe.ExpectColumnValuesToBeInSet(column="borough", value_set=BOROUGHS),
                gxe.ExpectColumnValuesToBeInSet(column="weather_condition", value_set=CONDITIONS),
                gxe.ExpectColumnValuesToBeBetween(column="temperature_c", min_value=-30, max_value=45),
                gxe.ExpectColumnValuesToBeBetween(column="precipitation_mm", min_value=0),
                gxe.ExpectColumnValuesToBeBetween(column="trips", min_value=0),
                gxe.ExpectColumnMeanToBeBetween(column="temperature_c", min_value=5, max_value=20),
                gxe.ExpectColumnQuantileValuesToBeBetween(
                    column="precipitation_mm",
                    quantile_ranges={"quantiles": [0.5, 0.95], "value_ranges": [[0, 0], [0, 5]]},
                ),
            ],
        )
    )
    result = batch.validate(suite)
    lines = [f"weather_hourly: {len(frame):,} rows, {result.statistics['successful_expectations']} of {result.statistics['evaluated_expectations']} checks passed"]
    for check in result.results:
        kwargs = check.expectation_config.kwargs
        mark = "\u2705" if check.success else "\u274c"
        detail = check.result.get("observed_value", f"{check.result.get('unexpected_count')} unexpected")
        lines.append(f"{mark} {check.expectation_config.type} {kwargs.get('column') or ', '.join(kwargs['column_list'])}: {detail}")
    return "\n".join(lines)
