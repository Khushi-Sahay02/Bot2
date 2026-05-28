"""
main_pipeline.py

Master Orchestrator connecting:
  - AI_scout/AI_scout.py (Component 1)
  - Quant_script/execution_gate.py (Component 2)

Resolves cross-directory paths dynamically and maps execution variables to the exact
ExecutionGate.evaluate_execution_safety instance signature.
"""

import os
import sys
import json
import traceback
from pathlib import Path
from typing import List, Dict, Any

# =====================================================================
# 1. Dynamic Path Resolution & Peer Imports
# =====================================================================
current_script_path = Path(__file__).resolve()
project_root = current_script_path.parent

ai_scout_dir = str(project_root / "AI_scout")
quant_script_dir = str(project_root / "Quant_script")

if ai_scout_dir not in sys.path:
    sys.path.insert(0, ai_scout_dir)
if quant_script_dir not in sys.path:
    sys.path.insert(0, quant_script_dir)

try:
    from AI_scout import AIScoutPipeline, load_api_key
    from Quant_script import ExecutionGate
except ImportError as e:
    print(f"[-] Import Resolution Error: {e}")
    print("[*] Please ensure your folder structure matches exactly:")
    print("    > AI_scout/AI_scout.py")
    print("    > Quant_script/execution_gate.py")
    sys.exit(1)

import pandas as pd
import yfinance as yf


# =====================================================================
# 2. Main Orchestration Pipeline
# =====================================================================

def run_catalyst_pipeline(
    raw_announcement_text: str,
    intended_qty: int,
    upper_circuit: float,
    level_5_asks: List[Dict[str, Any]],
    current_market_price: float
) -> Dict[str, Any]:
    """
    Executes the end-to-end Nifty Midcap 150 Ingestion to Execution flow.
    """
    master_ticket = {
        "status": "ABORTED",
        "stage": "INITIALIZATION",
        "ticker": None,
        "catalyst_data": {},
        "market_data": {},
        "execution_decision": {},
        "error": None
    }

    try:
        # -------------------------------------------------------------
        # Step A: AI Scan & Extraction
        # -------------------------------------------------------------
        print("\n=== STEP A: AI Scout Extraction ===")
        api_key = load_api_key()
        scout = AIScoutPipeline(gemini_api_key=api_key)
        
        raw_json_output = scout.extract_catalyst_json(raw_announcement_text)
        if not raw_json_output:
            raise ValueError("AI Scout failed to return a response from Gemini.")
            
        catalyst_parsed = json.loads(raw_json_output)
        ticker = catalyst_parsed.get("ticker", "").strip()
        master_ticket["ticker"] = ticker
        master_ticket["catalyst_data"] = catalyst_parsed
        
        print(f"[+] Extraction complete. Found ticker: {ticker}")
        print(f"[+] Extracted Catalyst JSON:\n{json.dumps(catalyst_parsed, indent=4)}")

        # -------------------------------------------------------------
        # Step B: Catalyst Gate
        # -------------------------------------------------------------
        print("\n=== STEP B: Catalyst Gate Evaluation ===")
        if not catalyst_parsed.get("catalyst_detected", False):
            print("[-] No actionable catalyst detected by AI Scout. Aborting pipeline immediately.")
            master_ticket["status"] = "REJECTED"
            master_ticket["stage"] = "CATALYST_GATE"
            master_ticket["execution_decision"] = {"reason": "No catalyst detected in announcement text."}
            return master_ticket

        print(f"[+] Catalyst Accepted! Category: {catalyst_parsed.get('catalyst_type')}")

        # -------------------------------------------------------------
        # Step C: Market Data Fetch & Format Normalization
        # -------------------------------------------------------------
        print("\n=== STEP C: Fetching Real-Market Historical Data ===")
        yf_ticker = f"{ticker}.NS" if not ticker.endswith(".NS") else ticker
        print(f"[*] Querying Yahoo Finance for: {yf_ticker}")
        
        df_candles = yf.download(yf_ticker, period="2y", interval="1d", progress=False)
        
        if df_candles.empty or len(df_candles) < 20:
            raise ValueError(f"Insufficient or empty market historical candles returned for {yf_ticker}.")
            
        # 1. Clear modern yfinance multi-index headers
        if isinstance(df_candles.columns, pd.MultiIndex):
            df_candles.columns = df_candles.columns.get_level_values(0)
            
        df_candles = df_candles.dropna(subset=['Close'])
        latest_close = float(df_candles['Close'].iloc[-1])
        
        # 2. Normalize columns: Duplicate capitalized columns to lowercase 
        #    to support systems expecting 'close' instead of 'Close'.
        for col in list(df_candles.columns):
            df_candles[col.lower()] = df_candles[col]

        print(f"[+] Downloaded {len(df_candles)} days of historical daily candle data.")
        master_ticket["market_data"] = {
            "source": "yfinance",
            "ticker_queried": yf_ticker,
            "data_points": len(df_candles),
            "latest_close": latest_close
        }

        # -------------------------------------------------------------
        # Step D: Execution Gate Evaluation
        # -------------------------------------------------------------
        print("\n=== STEP D: Evaluation by Execution Gate ===")
        
        # 1. Instantiate ExecutionGate because it is a standard instance class (requires 'self')
        gate_instance = ExecutionGate()
        
        # 2. Call safety evaluation matching your exact method signature
        gate_outcome = gate_instance.evaluate_execution_safety(
            ticker=ticker,
            current_price=current_market_price,
            upper_circuit=upper_circuit,
            intended_qty=intended_qty,
            level_5_asks=level_5_asks,
            historical_df=df_candles
        )
        
        # -------------------------------------------------------------
        # Step E: Decision Emission
        # -------------------------------------------------------------
        print("\n=== STEP E: Decision Emission ===")
        decision = gate_outcome.get("decision", "REJECT")
        
        master_ticket["stage"] = "COMPLETE"
        if decision == "PROCEED_TO_DASHBOARD":
            master_ticket["status"] = "PROCEED_TO_DASHBOARD"
            print("[🚀] PIPELINE PASS: Order validated successfully. Emitting PROCEED ticket.")
        else:
            master_ticket["status"] = "REJECTED"
            print("[⚠️] PIPELINE FAIL: Safety/risk limits breached. Emitting REJECTED ticket.")
            
        master_ticket["execution_decision"] = gate_outcome
        return master_ticket

    except Exception as e:
        print(f"[-] Pipeline Error Interrupted execution: {e}")
        traceback.print_exc()
        master_ticket["status"] = "SYSTEM_FAILURE"
        master_ticket["error"] = str(e)
        return master_ticket


# =====================================================================
# 3. Production Verification Run
# =====================================================================

if __name__ == "__main__":
    print("=================================================================")
    print("     NIFTY MIDCAP 150 BOT - SYSTEM INTEGRATION RUN (WEEK 3)      ")
    print("=================================================================")

    # High-impact mock press release text
    cochin_shipyard_pr = """
    COCHIN SHIPYARD LIMITED
    Kochi, Kerala - 682015

    PRESS RELEASE
    May 12, 2026

    Sub: Award of major defense construction contract worth Rs. 2,000 Crores.

    Cochin Shipyard Limited (CSL) has officially signed a formal contract with the 
    Ministry of Defence, Government of India, for the design and construction of six (06) 
    Next-Generation Corvettes (NGC) for the Indian Navy.

    The total contract value is estimated to be approximately Rs. 2,000 Crore (INR 20,000,000,000).
    The production phase will begin soon, securing a robust revenue pipeline.
    """

    # Trade Execution Settings
    target_qty = 500
    circuit_limit = 3500.0
    execution_market_price = 2050.0

    # Level-5 Order Book Depth (Simulated market structure)
    order_book_asks = [
        {"price": 2050.5, "quantity": 3000},
        {"price": 2051.0, "quantity": 4000},
        {"price": 2052.0, "quantity": 5000},
        {"price": 2053.5, "quantity": 3500},
        {"price": 2055.0, "quantity": 4500},
    ]

    print("\nExecuting integrated Pipeline run for COCHINSHIP...")
    
    execution_ticket = run_catalyst_pipeline(
        raw_announcement_text=cochin_shipyard_pr,
        intended_qty=target_qty,
        upper_circuit=circuit_limit,
        level_5_asks=order_book_asks,
        current_market_price=execution_market_price
    )

    print("\n=================================================================")
    print("                    MASTER EXECUTION TICKET                      ")
    print("=================================================================")
    print(json.dumps(execution_ticket, indent=4))
    print("=================================================================")