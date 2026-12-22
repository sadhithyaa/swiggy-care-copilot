"""Measure warm Part B inference and verify every output against its order ID."""
import json
import platform
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
import pandas as pd

from .data import PROCESSED, ROOT, read_orders
from .predict import predict_one, predict_batch


def benchmark() -> dict:
    """Single CPU process. Include CSV I/O in batch timing, exclude fixture setup."""
    orders = read_orders(PROCESSED / "orders_clean.csv").drop(columns="refund_requested")
    if len(orders) != 4000 or not orders.order_id.is_unique:
        raise ValueError("Unexpected cleaned order dataset")
    records = orders.to_dict("records")
    predict_one(records[0])
    with TemporaryDirectory(dir=ROOT) as tmp:
        folder = Path(tmp)
        source, dest = folder / "all.csv", folder / "predictions.csv"
        orders.to_csv(source, index=False)
        orders.head(20).to_csv(folder / "sample.csv", index=False)
        first = predict_batch(folder / "sample.csv", folder / "sample_output.csv")
        start = perf_counter()
        singles = [predict_one(row)["probability"] for row in records[:100]]
        elapsed = perf_counter() - start
        singles.extend(predict_one(row)["probability"] for row in records[100:])
        start = perf_counter()
        batch = predict_batch(source, dest)
        batch_time = perf_counter() - start
        disk = pd.read_csv(dest)
        for frame in (first, batch, disk):
            if not frame.order_id.equals(orders.order_id.iloc[:len(frame)]):
                raise AssertionError("Output order IDs do not match")
        if (len(first), len(batch), len(disk)) != (20, len(records), len(records)):
            raise AssertionError("Unexpected row count")
        sample_diff = float(np.max(np.abs(first.probability.to_numpy() - singles[:20])))
        csv_diff = float(np.max(np.abs(disk.probability.to_numpy() - singles)))
        if not (sample_diff <= 1e-9 and csv_diff <= 1e-6):
            raise AssertionError((sample_diff, csv_diff))
        return dict(python=platform.python_version(), orders=len(records), timed_calls=100,
                    single_total_ms=elapsed*1000, single_mean_ms=elapsed*10,
                    batch_ms=batch_time*1000, batch_mean_ms=batch_time*1000/len(records),
                    memory_max_error_20=sample_diff, csv_max_error_4000=csv_diff)


if __name__ == "__main__":
    result = json.dumps(benchmark(), indent=2)
    print(result)
    (ROOT / "docs/benchmark.json").write_text(result + "\n", encoding="utf-8", newline="\n")
