"""
utils/universe_manager.py

Handles automated, online indexing for index components. Programmatically scrapes,
cleans, and formats constituent parameters to maximize instrument universe coverage.
"""

import csv
import logging
from pathlib import Path
from typing import Set, Optional

logger = logging.getLogger("LiveScanner.Universe")

class NiftyUniverseManager:
    """
    Maintains liquid trading horizons. Directly queries NSE/NiftyIndices web storage 
    to extract real-time equity constituent maps.
    """
    LIVE_CSV_URL = "https://www.niftyindices.com/IndexConstituent/ind_niftymidcap150list.csv"
    BACKUP_FILE_NAME = "universe_backup.csv"
    
    def __init__(self, network_session_instance):
        """
        Requires a StealthNSESession injection parameter to query network boundaries cleanly.
        """
        self.network = network_session_instance
        self.project_root = Path(__file__).resolve().parent.parent

    def fetch_live_universe(self) -> Set[str]:
        """
        Pulls, parses, and converts the live Nifty Midcap 150 tracking index down to an optimized lookup Set.
        Provides zero-overhead downstream processing through immediate lookups.
        """
        logger.info("[*] Attempting online pull of latest Nifty Midcap 150 index matrix...")
        response = self.network.safe_get(self.LIVE_CSV_URL, timeout=20)
        
        if response and response.status_code == 200:
            try:
                csv_payload = response.text
                parsed_tickers = self._parse_csv_string(csv_payload)
                if parsed_tickers:
                    logger.info(f"[🚀 ONLINE UNIVERSE SYNC] Successfully loaded {len(parsed_tickers)} active tickers from live index array.")
                    self._save_backup_copy(csv_payload)
                    return parsed_tickers
            except Exception as parse_err:
                logger.error(f"[-] Core data processing block failure parsing downloaded CSV layout: {parse_err}")
        else:
            logger.warning(f"[-] Online index extraction route unserviceable. HTTP Code: {response.status_code if response else 'Timeout'}")

        # Trigger dynamic multi-stage safe fallback sequence
        return self._execute_fallback_sequence()

    def _parse_csv_string(self, csv_data: str) -> Set[str]:
        """
        Worker routing method that scans structural text data and processes token strings.
        """
        tickers = set()
        # Explode string into rows for standard csv stream consumption
        lines = csv_data.strip().splitlines()
        reader = csv.reader(lines)
        
        # Capture schema structure headers
        header = next(reader, None)
        if not header:
            return tickers
            
        # Target index detection logic matching string key patterns
        symbol_index = -1
        for idx, col_name in enumerate(header):
            if "symbol" in col_name.strip().lower():
                symbol_index = idx
                break
                
        # Default column mapping fallback if index is structured standardly
        if symbol_index == -1:
            symbol_index = 2 

        for row in reader:
            if row and len(row) > symbol_index:
                ticker_token = row[symbol_index].strip().upper()
                # Exclude header echoes or standard categorical descriptions
                if ticker_token and ticker_token != "SYMBOL":
                    tickers.add(ticker_token)
                    
        return tickers

    def _save_backup_copy(self, raw_text: str) -> None:
        """
        Saves a local backup on the drive for offline recovery.
        """
        try:
            backup_path = self.project_root / self.BACKUP_FILE_NAME
            with open(backup_path, "w", encoding="utf-8") as f:
                f.write(raw_text)
            logger.info(f"[+] Synced cold storage index backup record to '{self.BACKUP_FILE_NAME}'.")
        except Exception as e:
            logger.warning(f"[-] Local database serialization write block encountered: {e}")

    def _execute_fallback_sequence(self) -> Set[str]:
        """
        Executes safe recovery protocols to keep the scanner running during upstream network failures.
        """
        backup_path = self.project_root / self.BACKUP_FILE_NAME
        if backup_path.exists():
            logger.info(f"[*] Initiating phase 1 backup recovery path from local storage '{self.BACKUP_FILE_NAME}'...")
            try:
                with open(backup_path, "r", encoding="utf-8") as f:
                    cached_data = f.read()
                tickers = self._parse_csv_string(cached_data)
                if tickers:
                    logger.info(f"[+] Recovery successful. Extracted {len(tickers)} symbols from local storage database index.")
                    return tickers
            except Exception as e:
                logger.error(f"[-] Structural damage verified inside local file database descriptor layers: {e}")

        # Phase 2 Core Default Target Fallback Block
        hardcoded_safe_universe = {"COCHINSHIP", "MAZDOCK", "IRFC", "RVNL", "NHPC", "TATAELXSI"}
        logger.warning("[⚠️] Offline storage unserviceable. Activating hardcoded baseline tracker universe.")
        logger.info(f"[*] Operational core watchlist initialized: {hardcoded_safe_universe}")
        return hardcoded_safe_universe