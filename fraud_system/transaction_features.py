from dataclasses import dataclass

import numpy as np
import pandas as pd

from .data import AMOUNT, TIME


GROUPS = {
    "card": ("card1",),
    "address": ("addr1",),
    "card_address": ("card1", "addr1"),
}
DAY_FIELDS = ("D1", "D2", "D4", "D10", "D15")
MISSINGNESS_FIELDS = (*DAY_FIELDS, "V12", "V56", "V70", "V187", "id_02")


def numeric_input(frame, field):
    if field not in frame:
        return pd.Series(np.nan, index=frame.index, dtype="float32")
    return pd.to_numeric(frame[field], errors="coerce").replace([np.inf, -np.inf], np.nan)


@dataclass
class TransactionFeatures:
    references: dict

    @classmethod
    def fit(cls, frame):
        reference = pd.DataFrame({
            field: numeric_input(frame, field) for field in ("card1", "addr1", AMOUNT)
        })
        reference[AMOUNT] = np.log1p(reference[AMOUNT].clip(lower=0))
        groups = {}
        for name, keys in GROUPS.items():
            aggregate = reference.groupby(list(keys), sort=False)[AMOUNT].agg(["size", "mean"])
            groups[name] = aggregate[aggregate["size"] >= 5].astype("float32")
        return cls(groups)

    def transform(self, raw, frame):
        seconds = numeric_input(raw, TIME)
        days = seconds / 86400
        hour_angle = 2 * np.pi * (days % 1)
        week_angle = 2 * np.pi * ((days % 7) / 7)
        log_amount = frame["amount_log"]
        source = {field: numeric_input(raw, field) for field in ("card1", "addr1")}
        derived = {
            "payment_hour_sin": np.sin(hour_angle),
            "payment_hour_cos": np.cos(hour_angle),
            "payment_week_sin": np.sin(week_angle),
            "payment_week_cos": np.cos(week_angle),
            "amount_fraction": (frame[AMOUNT] % 1).round(3),
            **{field + "_relative_day": days - frame[field] for field in DAY_FIELDS},
            **{field + "_missing": frame[field].isna() for field in MISSINGNESS_FIELDS},
        }
        for name, keys in GROUPS.items():
            lookup = source[keys[0]] if len(keys) == 1 else pd.MultiIndex.from_arrays([source[key] for key in keys])
            stats = self.references[name].reindex(lookup)
            derived[name + "_frequency"] = np.log1p(stats["size"].fillna(0).to_numpy())
            derived[name + "_amount_difference"] = log_amount - stats["mean"].to_numpy()
        return pd.concat([frame, pd.DataFrame(derived, index=frame.index, dtype="float32")], axis=1)
