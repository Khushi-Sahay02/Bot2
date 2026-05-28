"""
live_scanner.py

Master Orchestrator script for the Nifty Universe trading robot architecture.
Monitors the production corporate announcement telemetry pipeline, checks time thresholds,
and triggers downstream quantitative validation matrices in real-time.
"""

import os
import sys
import json
import time
import logging
import traceback
import hashlib
import io
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import List, Set, Dict, Any, Optional

# Institutional-grade Logging Configuration Setup
PROJECT_ROOT = Path(__file__).resolve().parent
LOG_DIR = PROJECT_ROOT / "logs"

# Ensure the logs directory exists without throwing errors
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Generate an isolated, timestamped filename for this specific execution session
# Format: live_scanner_YYYYMMDD_HHMMSS.log (e.g., live_scanner_20260516_190522.log)
session_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
log_filename = LOG_DIR / f"live_scanner_{session_timestamp}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] (%(filename)s:%(lineno)d) - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(log_filename, encoding="utf-8")
    ]
)
logger = logging.getLogger("LiveScanner.Master")
logger.info(f"[+] Initialized isolated session logging destination: {log_filename}")



# =====================================================================
# 1. System Path Resolution Injection Headers
# =====================================================================
PROJECT_ROOT = Path(__file__).resolve().parent
AI_SCOUT_DIR = PROJECT_ROOT / "AI_scout"
QUANT_SCRIPT_DIR = PROJECT_ROOT / "Quant_script"

# Link systemic cross-directory runtime execution paths securely
for path in [AI_SCOUT_DIR, QUANT_SCRIPT_DIR, PROJECT_ROOT]:
    if str(path) not in sys.path:
        sys.path.append(str(path))

try:
    # Component cross-package integration hooks
    from AI_scout.ai_scout import AIScoutPipeline, load_api_key
    from AI_scout.main_pipeline import run_catalyst_pipeline
except ImportError as e:
    logger.critical(f"System architecture cross-module linking failure: {e}")
    sys.exit(1)

# Import our customized, clean utility modules
from utils.network_session import StealthNSESession
from utils.cache_manager import IngestionCacheManager
from utils.universe_manager import NiftyUniverseManager

import pdfplumber


# =====================================================================
# 2. Master Automation Infrastructure Loop
# =====================================================================

class LiveScannerAutomator:
    """
    Main execution loop. Orchestrates network requests, enforces age thresholds,
    parses document layouts in-memory, and issues execution tickets.
    """
    TARGET_API = "https://www.nseindia.com/api/corporate-announcements?index=equities"
    SIGNAL_LOG_PATH = PROJECT_ROOT / "live_signals.log"

    def __init__(self, interval_seconds: int = 300):
        self.interval = interval_seconds
        
        # Component package layer binding
        self.network = StealthNSESession()
        self.cache = IngestionCacheManager()
        
        # 1. Mount dynamic index tracker parameters via dependency injection
        self.universe_provider = NiftyUniverseManager(self.network)
        self.universe_tickers = self.universe_provider.fetch_live_universe()
        
        # Verify and bind credentials relative to workspace root directory maps
        api_key = load_api_key()
        if not api_key:
            logger.warning("[⚠️] API authentication credentials missing from workspace layers!")
            
        self.scout_util = AIScoutPipeline(gemini_api_key=api_key)

    def generate_announcement_signature(self, item: Dict[str, Any]) -> str:
        """
        Creates an immutable, permanent MD5 cryptographic signature based on raw broadcast text fields.
        Prevents seed randomization mismatch bugs across machine hot reboots.
        """
        symbol = item.get("symbol", "").strip()
        desc = item.get("desc", "").strip()
        dt = item.get("dt", "").strip()
        
        raw_signature_payload = f"{symbol}||{dt}||{desc}"
        return hashlib.md5(raw_signature_payload.encode('utf-8')).hexdigest()

    def log_validated_signal(self, ticket: Dict[str, Any]) -> None:
        """
        Appends valid, tradable orders to the active execution queue log.
        """
        try:
            with open(self.SIGNAL_LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(ticket) + "\n")
            logger.info(f"[🚀 PROCEED EMITTED] Master execution ticket logged to {self.SIGNAL_LOG_PATH.name}")
        except Exception as e:
            logger.critical(f"FATAL STORAGE ERROR: Unable to commit active validation signal to persistent storage: {e}")

    def extract_text_from_memory(self, pdf_bytes: bytes) -> Optional[str]:
        """
        Parses raw text layers cleanly inside RAM boundaries without disk IO file-locking bottlenecks.
        Returns None if layout extraction results are unselectable (Image Scan).
        """
        try:
            full_text = []
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        full_text.append(page_text)
            
            combined = "\n--- PAGE BREAK ---\n".join(full_text).strip()
            return combined if combined else None
        except Exception as e:
            logger.error(f"[-] Layout extraction error inside pdfplumber pipeline container: {e}")
            return None

    def execute_handoff_sequence(self, ticker: str, attachment_url: str) -> None:
        """
        Handles in-memory binary asset gathering via the existing authenticated session.
        Applies image check blocks and triggers the main trade evaluation modules.
        """
        if not attachment_url:
            logger.warning(f"[-] Value missing from key 'attchmntFile' for {ticker}. Aborting handoff.")
            return

        logger.info(f"[*] Accessing remote document stream cleanly: {attachment_url}")
        
        # Fetch data bytes safely leveraging internal cookie matrices
        response = self.network.safe_get(attachment_url)
        if response is None or response.status_code != 200:
            logger.error(f"[-] Stream request rejected by remote host point. HTTP Code: {response.status_code if response else 'Timeout'}")
            return

        # Parse document boundaries entirely inside RAM architecture frames
        extracted_text = self.extract_text_from_memory(response.content)
        
        # Flat Image / Newspaper Publication Guardrail Verification Check
        if not extracted_text:
            logger.warning(f"[⚠️] Document text layer is unselectable (Likely an image scan). Skipping {ticker} safely.")
            return

        logger.info(f"[+] Extracted {len(extracted_text)} selectable document characters via memory stream vectors.")

        # Real-Market Context Mock Vectors passed to Quant Execution Gates
        simulated_order_book_asks = [
            {"price": 2050.5, "qty": 5000, "quantity": 5000, "Qty": 5000, "Quantity": 5000},
            {"price": 2051.0, "qty": 4000, "quantity": 4000, "Qty": 4000, "Quantity": 4000}
        ]
        simulated_upper_circuit = 3500.0
        simulated_current_price = 2050.0
        intended_qty = 50 

        logger.info(f"[*] Forwarding raw asset string to core quantitative validation loop structures...")
        ticket = run_catalyst_pipeline(
            raw_announcement_text=extracted_text,
            intended_qty=intended_qty,
            upper_circuit=simulated_upper_circuit,
            level_5_asks=simulated_order_book_asks,
            current_market_price=simulated_current_price
        )

        if ticket.get("status") == "PROCEED_TO_DASHBOARD":
            logger.info(f"[🔥] SIGNAL VERIFICATION METRICS CLEARED. Order book parameters aligned.")
            self.log_validated_signal(ticket)
        else:
            logger.info(f"[-] Execution rejection returned by engine risk layer: {ticket.get('status')}")

    def start_polling_engine(self) -> None:
        """
        Launches the persistent listening automation thread.
        Applies timezone-safe freshness guardrails and lightning-fast pre-filters.
        """
        logger.info(f"[+] Initializing system monitoring loops. Speed pacing interval: {self.interval}s.")

        while True:
            logger.info("[*] Surveying exchange announcement data tables...")
            response = self.network.safe_get(self.TARGET_API)

            # Fault Tolerance Self-Healing Session Recovery Handler
            if response is None or response.status_code in [401, 403, 429, 502, 503, 504]:
                cooldown_period = 60
                logger.warning(f"[-] Connection degraded or tracking block deployed (HTTP {response.status_code if response else 'Timeout'}). Re-warming identity in {cooldown_period}s...")
                time.sleep(cooldown_period)
                self.network.warmup_session()
                continue

            try:
                announcements = response.json()
                if not isinstance(announcements, list):
                    logger.error("Anomalous payload schema wrapper tracked at network edge. Deflecting execution cycle.")
                    time.sleep(self.interval)
                    continue

                for item in announcements:
                    # Lightning-Fast In-Memory Pre-Filtering
                    ticker = item.get("symbol", "").strip().upper()
                    if ticker not in self.universe_tickers:
                        continue  # Drop out-of-universe disclosures immediately before evaluating hashes or tokens

                    # Generate signature fingerprint for unique in-universe signals
                    sig = self.generate_announcement_signature(item)
                    
                    if self.cache.is_new(sig):
                        # =====================================================================
                        # Timezone-Safe Freshness Guardrail (Anti-Backlog Filter)
                        # =====================================================================
                        sort_date_str = item.get("sort_date", "").strip()
                        is_stale = False
                        
                        if sort_date_str:
                            try:
                                # Parse standard filing transmission clock string
                                announcement_time = datetime.strptime(sort_date_str, "%Y-%m-%d %H:%M:%S")
                                
                                # Enforce localized Indian Standard Time (IST / UTC+5:30) calculations
                                current_ist_time = datetime.now(timezone.utc).astimezone(
                                    timezone(timedelta(hours=5, minutes=30))
                                ).replace(tzinfo=None)
                                
                                age_seconds = (current_ist_time - announcement_time).total_seconds()
                                
                                # Hard anti-backlog limit set at 30 minutes (1800 seconds)
                                if age_seconds > 1800:
                                    is_stale = True
                                    logger.info(f"[⏱️ BACKLOG SKIPPED] Muting historical entry for {ticker} (Age: {int(age_seconds)}s). Fast-forwarding state.")
                            except Exception as dt_err:
                                logger.error(f"[-] Timestamp string extraction translation structural anomaly for {ticker}: {dt_err}")

                        if is_stale:
                            # Quietly commit the fingerprint token to prevent log reprocessing loops
                            self.cache.mark_as_processed(sig)
                            continue

                        # -------------------------------------------------------------
                        # Real-Time Event Lane Processing (Fresh Signals Only)
                        # -------------------------------------------------------------
                        logger.info(f"[📢 LIVE TARGET EVENT] Ticker: {ticker} | Desc: {item.get('desc', '')[:65]}...")
                        
                        # Real-world discovered schema key mapping 
                        attachment_url = item.get("attchmntFile", "").strip()
                        
                        try:
                            self.execute_handoff_sequence(ticker, attachment_url)
                        except Exception as sub_err:
                            logger.error(f"[-] Execution handoff sub-layer error processing event tracker: {sub_err}")
                            traceback.print_exc()
                        finally:
                            # Commit transaction checkpoint safely
                            self.cache.mark_as_processed(sig)
                    else:
                        pass # Token matched current memory cache records

            except Exception as loop_err:
                logger.error(f"[-] Unexpected architecture crash caught in master listener loop: {loop_err}")
                traceback.print_exc()

            logger.info(f"[*] Cycle sweep finalized. Core processes resting for {self.interval}s...")
            time.sleep(self.interval)


# =====================================================================
# 3. Production Entry Point
# =====================================================================

if __name__ == "__main__":
    # Initialize the automated system execution block.
    # Checks live parameters at default 5-minute sampling intervals.
    automator = LiveScannerAutomator(interval_seconds=300)
    
    try:
        automator.start_polling_engine()
    except KeyboardInterrupt:
        logger.info("[!] Operational interrupt signature detected. Shutting down system services cleanly.")
        sys.exit(0)

