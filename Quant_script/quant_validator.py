"""
Module: quant_validator.py
Role: Quant Executioner & Validator (Component 2)
Target Universe: Nifty Midcap 150
Function: Pure mathematical validation of structural trend, volatility regime,
          and dynamic risk placement for catalyst-driven orders.
"""

from typing import Dict, Tuple, Union
import numpy as np
import pandas as pd


class QuantValidator:
    def __init__(
        self,
        ema_span: int = 20,
        atr_period: int = 14,
        percentile_lookback: int = 252,
    ):
        """
        Initializes the validation engine with deterministic lookback parameters.
        """
        self.ema_span = ema_span
        self.atr_period = atr_period
        self.percentile_lookback = percentile_lookback

    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Natively calculates EMA, Wilder's ATR, NATR, and its 252-day rolling percentile.
        Expects a DataFrame with low-case columns: ['open', 'high', 'low', 'close', 'volume'].
        """
        # Ensure work is done on a copy to avoid SettingWithCopyWarnings
        df = df.copy()
        
        # 1. 20-day Exponential Moving Average
        df['ema_20'] = df['close'].ewm(span=self.ema_span, adjust=False).mean()

        # 2. 14-day Average True Range (ATR) using Wilder's Smoothing Technique
        # True Range: max(H-L, |H-Cp|, |L-Cp|)
        prev_close = df['close'].shift(1)
        tr1 = df['high'] - df['low']
        tr2 = (df['high'] - prev_close).abs()
        tr3 = (df['low'] - prev_close).abs()
        
        df['tr'] = np.maximum(tr1, np.maximum(tr2, tr3))

        # Wilder's Smoothing: First ATR is simple SMA, subsequent are:
        # ATR_t = ((ATR_{t-1} * (N - 1)) + TR_t) / N
        # This is mathematically equivalent to an EMA with alpha = 1 / N
        df['atr'] = df['tr'].ewm(alpha=1.0 / self.atr_period, adjust=False).mean()

        # 3. Normalized ATR (NATR) as a percentage of the closing price
        df['natr'] = (df['atr'] / df['close']) * 100.0

        # 4. Rolling 252-day Percentile Rank of NATR
        # Min_periods ensures we don't calculate on garbage data early on
        df['natr_percentile'] = (
            df['natr']
            .rolling(window=self.percentile_lookback, min_periods=self.percentile_lookback)
            .apply(lambda x: (x[-1] >= x).sum() / len(x) if len(x) > 0 else np.nan, raw=True)
        )

        return df

    def validate_execution_gate(
        self, df: pd.DataFrame
    ) -> Tuple[bool, Dict[str, Union[str, float]]]:
        """
        Acts as the Cynical Bouncer. Validates trend conditions, classifies the 
        volatility regime, and outputs exact dynamic bracket orders.
        """
        if len(df) < self.percentile_lookback:
            raise ValueError(
                f"Dataframe size ({len(df)}) must be >= lookback window ({self.percentile_lookback})"
            )

        # Extract the latest fully-formed bar (T-1 or T-0 depending on execution loop)
        latest_row = df.iloc[-1]
        
        current_price = float(latest_row['close'])
        ema_val = float(latest_row['ema_20'])
        atr_val = float(latest_row['atr'])
        pct_val = float(latest_row['natr_percentile'])

        # Check for NaN in calculated fields
        if np.isnan(pct_val) or np.isnan(atr_val) or np.isnan(ema_val):
            return False, {"error": "Insufficient historical data for complete metrics."}

        # Gate 1: Trend Filter (Never catch a falling knife)
        is_above_trend = current_price > ema_val
        if not is_above_trend:
            return False, {
                "reason": f"Trend check failed: Close ({current_price:.2f}) is below EMA_20 ({ema_val:.2f})"
            }

        # Gate 2: Categorize Volatility Regime & Determine Risk Spans
        # Compressed: < 0.30 | Normal: 0.30 - 0.70 | Hyper-Volatile: > 0.70
        if pct_val < 0.30:
            regime = "Compressed"
            sl_multiplier = 1.5
            tp_multiplier = 3.5
        elif pct_val <= 0.70:
            regime = "Normal"
            sl_multiplier = 2.0
            tp_multiplier = 3.0
        else:
            regime = "Hyper-Volatile"
            sl_multiplier = 2.5
            tp_multiplier = 2.0  # Conservative target to escape sudden reversals

        # Calculate exact price levels
        stop_loss = current_price - (sl_multiplier * atr_val)
        take_profit = current_price + (tp_multiplier * atr_val)
        rr_ratio = (take_profit - current_price) / (current_price - stop_loss)

        trade_specs = {
            "regime": regime,
            "natr_percentile": round(pct_val, 4),
            "current_price": round(current_price, 2),
            "ema_20": round(ema_val, 2),
            "atr": round(atr_val, 2),
            "entry": round(current_price, 2),
            "stop_loss": round(stop_loss, 2),
            "take_profit": round(take_profit, 2),
            "risk_reward_ratio": round(rr_ratio, 2),
        }

        return True, trade_specs