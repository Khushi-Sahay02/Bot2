"""
Module: execution_gate.py
Role: Risk Bouncer & Order Execution Validator (Component 2 - Week 2)
Target Universe: Nifty Midcap 150 (e.g., BANDHANBNK)
Function: Implements strict structural defensive shields (Dynamic R:R, 
          Circuit-Breaker Limits, and Level-5 Ask Depth Slippage Check).
"""

from typing import Any, Dict, List, Tuple
import pandas as pd
import numpy as np
from quant_validator import QuantValidator


class ExecutionGate:
    def __init__(self, min_rr_ratio: float = 1.2, circuit_buffer_pct: float = 0.03, max_depth_pct: float = 0.05):
        """
        Initializes defensive shields with strict risk parameters.
        
        Args:
            min_rr_ratio: Minimum acceptable reward-to-risk ratio (default: 1.2).
            circuit_buffer_pct: Distance buffer from Upper Circuit (default: 3% or 0.03).
            max_depth_pct: Max allowable order size as % of Level-5 ask depth (default: 5% or 0.05).
        """
        self.min_rr_ratio = min_rr_ratio
        self.circuit_buffer_pct = circuit_buffer_pct
        self.max_depth_pct = max_depth_pct
        self.validator = QuantValidator()

    def check_rr_ratio(self, trade_specs: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Shield 1: Volatility-Trap Shield.
        Blocks trades where the dynamic stop-loss adjustments drop R:R below our mathematical edge.
        """
        rr = trade_specs.get("risk_reward_ratio", 0.0)
        if rr < self.min_rr_ratio:
            return False, f"Risk-to-Reward ratio ({rr:.2f}) is below minimum limit ({self.min_rr_ratio:.2f})."
        return True, "Passed Risk-to-Reward validation."

    def check_upper_circuit(self, current_price: float, upper_circuit: float) -> Tuple[bool, str]:
        """
        Shield 2: Upper Circuit-Breaker Check (The Freeze Shield).
        Prevents buying into locked books or high-probability reversal limits.
        """
        limit_threshold = upper_circuit * (1.0 - self.circuit_buffer_pct)
        if current_price >= limit_threshold:
            return False, (
                f"Price (INR {current_price:.2f}) is within {self.circuit_buffer_pct*100:.1f}% "
                f"of the Upper Circuit (INR {upper_circuit:.2f}). Threshold is INR {limit_threshold:.2f}."
            )
        return True, "Passed Upper Circuit-Breaker validation."

    def check_liquidity_depth(self, order_qty: int, asks: List[Dict[str, Any]]) -> Tuple[bool, str]:
        """
        Shield 3: Level-5 Slippage Check (The Liquidity Shield).
        Asserts that our order quantity will not exhaust market depth and trigger execution slippage.
        """
        if not asks:
            return False, "Order book Ask data is completely empty."

        total_ask_volume = sum(level.get("quantity", 0) for level in asks)
        max_safe_qty = total_ask_volume * self.max_depth_pct

        if order_qty > max_safe_qty:
            return False, (
                f"Order size ({order_qty} shares) exceeds the safe liquidity limit of {self.max_depth_pct*100:.1f}% "
                f"of Level-5 ask depth ({total_ask_volume} shares). Max safe size is {int(max_safe_qty)} shares."
            )
        return True, f"Passed Liquidity check (Order is {order_qty / total_ask_volume * 100:.2f}% of depth)."

    def evaluate_execution_safety(
        self,
        ticker: str,
        current_price: float,
        upper_circuit: float,
        intended_qty: int,
        level_5_asks: List[Dict[str, Any]],
        historical_df: pd.DataFrame,
    ) -> Dict[str, Any]:
        """
        Master Gatekeeper: Sequentially screens technical, risk, circuit, and liquidity parameters.
        Returns a clean JSON-ready dictionary report.
        """
        passed_checks = []
        failed_checks = []
        decision = "REJECTED"
        final_specs = {}

        try:
            # Step 1: Base Technical & Volatility Regime validation
            calculated_df = self.validator.calculate_indicators(historical_df)
            trend_passed, base_specs = self.validator.validate_execution_gate(calculated_df)

            if not trend_passed:
                failed_checks.append(f"Trend/Structural Filter: {base_specs.get('reason', 'Failed technical filter')}")
            else:
                passed_checks.append("Trend Filter: Current Close is above 20-EMA.")
                
                # Step 2: Risk-Reward Expectancy Filter
                rr_passed, rr_reason = self.check_rr_ratio(base_specs)
                if not rr_passed:
                    failed_checks.append(f"R:R Gate: {rr_reason}")
                else:
                    passed_checks.append("R:R Gate: Passed minimal trade expectancy profile.")
                    final_specs = base_specs  # Store validated specs

            # Step 3: Circuit Breaker Verification
            circuit_passed, circuit_reason = self.check_upper_circuit(current_price, upper_circuit)
            if not circuit_passed:
                failed_checks.append(f"Freeze Shield: {circuit_reason}")
            else:
                passed_checks.append("Freeze Shield: Clean distance from Upper Circuit.")

            # Step 4: Level-5 Depth/Slippage Verification
            liquidity_passed, liquidity_reason = self.check_liquidity_depth(intended_qty, level_5_asks)
            if not liquidity_passed:
                failed_checks.append(f"Liquidity Shield: {liquidity_reason}")
            else:
                passed_checks.append("Liquidity Shield: Sufficient order book depth.")

            # Final Verdict
            if not failed_checks:
                decision = "PROCEED_TO_DASHBOARD"

        except Exception as e:
            decision = "REJECTED"
            failed_checks.append(f"System Error in Execution Gate: {str(e)}")

        return {
            "ticker": ticker,
            "decision": decision,
            "passed_checks": passed_checks,
            "failed_checks": failed_checks,
            "trade_specifications": final_specs if decision == "PROCEED_TO_DASHBOARD" else {},
        }


# =====================================================================
# Verification Block (Replicating Real-Market Failures & Trap Cases)
# =====================================================================
if __name__ == "__main__":
    import json
    
    print("=" * 80)
    print("EXECUTION GATEKEEPER & RISK BOUNCER - TEST SUITE")
    print("=" * 80)

    # Initialize components
    gatekeeper = ExecutionGate()

    # Generate 300 days of mock baseline data
    # (Starting price = INR 200, representing general Midcap range)
    np.random.seed(101)
    n_days = 300
    dates = pd.date_range(start="2025-01-01", periods=n_days, freq="D")
    base_price = 200.0
    price_path = base_price * np.exp(np.cumsum(np.random.normal(0.0002, 0.015, n_days)))
    
    df_base = pd.DataFrame({
        "open": price_path * 0.99,
        "high": price_path * 1.02,
        "low": price_path * 0.98,
        "close": price_path,
        "volume": np.random.randint(100000, 500000, n_days)
    }, index=dates)

    # --- SETUP 1: Healthy Liquid Trade Case ---
    print("\n[TEST CASE 1]: Healthy Liquid Trade (Control Setup)")
    # We want a liquid order book where 500 shares is safe
    healthy_asks = [
        {"price": 206.10, "quantity": 3000},
        {"price": 206.15, "quantity": 4000},
        {"price": 206.20, "quantity": 5000},
        {"price": 206.25, "quantity": 3500},
        {"price": 206.30, "quantity": 4500},
    ] # Total top-5 quantity = 20,000 shares. 5% = 1,000 shares max limit. Intended: 500.
    
    result_healthy = gatekeeper.evaluate_execution_safety(
        ticker="MIDCAP_STK1",
        current_price=206.00,
        upper_circuit=226.60, # Far away
        intended_qty=500,
        level_5_asks=healthy_asks,
        historical_df=df_base
    )
    print(json.dumps(result_healthy, indent=2))

    # --- SETUP 2: Bandhan Bank Hyper-Volatile R:R Trap ---
    print("\n" + "-" * 80)
    print("[TEST CASE 2]: yfinance Trap - BANDHANBNK Volatility Regime Trap (R:R < 1.2)")
    
    # We manipulate the historical data to generate a massive spike in NATR,
    # pushing the percentile rank to 79.76% (Hyper-volatile regime)
    df_bandhan = df_base.copy()
    
    # Exaggerate high/low spreads in the trailing 15 days to inflate the ATR
    for i in range(-15, 0):
        row_idx = df_bandhan.index[i]
        df_bandhan.loc[row_idx, 'high'] = df_bandhan.loc[row_idx, 'close'] * 1.15
        df_bandhan.loc[row_idx, 'low'] = df_bandhan.loc[row_idx, 'close'] * 0.85

    # Run the evaluate loop. Hyper-volatile triggers SL = 2.5 * ATR, TP = 2.0 * ATR (R:R = 0.80)
    result_bandhan = gatekeeper.evaluate_execution_safety(
        ticker="BANDHANBNK",
        current_price=float(df_bandhan['close'].iloc[-1]),
        upper_circuit=float(df_bandhan['close'].iloc[-1]) * 1.15,
        intended_qty=100, # Small safe quantity
        level_5_asks=healthy_asks, # Highly liquid asks
        historical_df=df_bandhan
    )
    print(json.dumps(result_bandhan, indent=2))

    # --- SETUP 3: Slippage / Thin Liquidity Failure ---
    print("\n" + "-" * 80)
    print("[TEST CASE 3]: Slippage Shield - Thin Order Book Liquidity Rejection")
    
    # Thin Order Book: Total ask volume is only 400 shares.
    # Max safe volume (5%) is 20 shares. We intend to buy 150 shares.
    thin_asks = [
        {"price": 206.10, "quantity": 50},
        {"price": 206.15, "quantity": 70},
        {"price": 206.20, "quantity": 100},
        {"price": 206.25, "quantity": 80},
        {"price": 206.30, "quantity": 100},
    ] # Total = 400 shares
    
    result_thin_book = gatekeeper.evaluate_execution_safety(
        ticker="LIQUIDITY_TRAP",
        current_price=206.00,
        upper_circuit=226.60,
        intended_qty=150, # Exceeds 5% of 400 (which is 20)
        level_5_asks=thin_asks,
        historical_df=df_base
    )
    print(json.dumps(result_thin_book, indent=2))

    # --- SETUP 4: Upper Circuit Lock Trap ---
    print("\n" + "-" * 80)
    print("[TEST CASE 4]: Freeze Shield - Near Upper Circuit Rejection")
    
    # Upper circuit is 208.00. Current price is 206.00 (within 0.97% of circuit).
    # Buying here means we might get locked out or face severe illiquidity.
    result_circuit_trap = gatekeeper.evaluate_execution_safety(
        ticker="CIRCUIT_LOCKED",
        current_price=206.00,
        upper_circuit=208.00, # 206.00 is ~99% of 208.00 (Threshold is 201.76)
        intended_qty=50,
        level_5_asks=healthy_asks,
        historical_df=df_base
    )
    print(json.dumps(result_circuit_trap, indent=2))
    print("=" * 80)

