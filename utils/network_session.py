"""
utils/network_session.py

Manages stateful, high-fidelity browser session emulation utilizing curl_cffi.
Gracefully bypasses Akamai TLS fingerprinting (JA3) and automatically synchronizes
exchange session parameters.
"""

import time
import logging
from typing import Optional
from curl_cffi import requests as curl_requests

logger = logging.getLogger("LiveScanner.Network")

class StealthNSESession:
    """
    Implements an obfuscated connection bridge to the National Stock Exchange of India (NSE).
    Uses browser impersonation profiles to prevent signature blocks.
    """
    NSE_HOME_URL = "https://www.nseindia.com/"
    
    def __init__(self):
        self.session: Optional[curl_requests.Session] = None
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9,hi;q=0.8",
            "Referer": "https://www.nseindia.com/companies-listing/corporate-filings-announcements",
            "Connection": "keep-alive"
        }
        self.warmup_session()

    def warmup_session(self) -> None:
        """
        Executes a multi-stage warming routine to establish identity and capture 
        mandatory anti-bot tokens (_abck, ak_bmsc, bm_sz) directly from the lander.
        """
        if self.session:
            logger.info("Deconstructing active transport channel layers...")
            try:
                self.session.close()
            except Exception:
                pass

        logger.info("Initializing high-fidelity 'chrome120' TLS/JA3 stealth session profile...")
        self.session = curl_requests.Session(impersonate="chrome120")
        self.session.headers.update(self.headers)
        
        logger.info("Synchronizing network parameters with NSE entry gateway...")
        try:
            response = self.session.get(self.NSE_HOME_URL, timeout=15)
            if response.status_code == 200:
                cookies_captured = list(self.session.cookies.keys())
                logger.info(f"[+] Security tokens synchronized successfully: {cookies_captured}")
                logger.info("Enforcing strategic cooldown buffer (2.0s) for user pacing emulation...")
                time.sleep(2.0)
            else:
                logger.warning(f"[-] Handshake anomaly. Gateway returned HTTP status code: {response.status_code}")
        except Exception as e:
            logger.error(f"[-] Hard structural connection fault during handshake initialization: {e}")

    def safe_get(self, url: str, timeout: int = 25) -> Optional[curl_requests.Response]:
        """
        Executes a resilient, error-wrapped HTTP GET call through the stealth channel.
        Returns the raw Response object if successful, or None if choked by a timeout or WAF drop.
        """
        if not self.session:
            self.warmup_session()
            
        try:
            response = self.session.get(url, timeout=timeout)
            if response.status_code in [401, 403]:
                logger.warning(f"[!] Access Denied (HTTP {response.status_code}). Firewall threshold triggered.")
            return response
        except (curl_requests.Errors.RequestsError, Exception) as e:
            logger.error(f"[-] Connection failed when querying target data endpoint: {url} | Error: {e}")
            return None
