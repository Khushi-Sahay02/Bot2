import os
import re
import tempfile
import json
from pathlib import Path
from typing import List, Optional, Literal
import requests
import pdfplumber
from pydantic import BaseModel, Field

# Import the modern Google GenAI SDK
from google import genai
from google.genai import types

# =====================================================================
# Helper to Load Key from local text file
# =====================================================================
def load_api_key() -> Optional[str]:
    """
    Attempts to read the Gemini API key from the relative file path:
    ../geminikey.txt (relative to this script's folder).
    Falls back to the GEMINI_API_KEY environment variable if the file is missing.
    """
    # __file__ is /AI_scout/ai_scout.py -> .parent is /AI_scout -> .parent.parent is root
    script_dir = Path(__file__).resolve().parent
    key_file_path = script_dir.parent / "geminikey.txt"

    if key_file_path.exists():
        try:
            with open(key_file_path, "r", encoding="utf-8") as f:
                key = f.read().strip()
                if key:
                    print(f"[+] Loaded Gemini API key from {key_file_path.name}")
                    return key
        except Exception as e:
            print(f"[-] Error reading {key_file_path}: {e}")
            
    # Fallback to env
    env_key = os.environ.get("GEMINI_API_KEY")
    if env_key:
        print("[+] Loaded Gemini API key from environment variable.")
        return env_key
        
    return None


# =====================================================================
# 1. Pydantic Schema for Structured LLM Output
# =====================================================================
class CatalystAnalysis(BaseModel):
    ticker: str = Field(
        description="The stock ticker or trading symbol corresponding to the company."
    )
    catalyst_detected: bool = Field(
        description="True if a market-moving catalyst is detected, otherwise False."
    )
    catalyst_type: Literal["Order Win", "Earnings Beat", "FDA Approval", "Product Launch", "M&A", "None"] = Field(
        description="The categorical classification of the detected catalyst."
    )
    summary: str = Field(
        description="A concise, maximum 2-sentence logical explanation summarizing the operational and strategic details of the announcement."
    )
    monetary_value_cr: Optional[float] = Field(
        default=None,
        description="The estimated monetary or contract value specifically mentioned in Crore INR. Must be null if no clear monetary figure is stated."
    )
    catalyst_confidence: float = Field(
        description="A confidence score ranging from 0.00 to 1.00 indicating the business strength or certainty of the announcement."
    )


# =====================================================================
# 2. Main Ingestion & Extraction Engine
# =====================================================================
class AIScoutPipeline:
    NSE_HOME_URL = "https://www.nseindia.com/"
    NSE_API_URL = "https://www.nseindia.com/api/corporate-announcements?index=equities"
    
    def __init__(self, gemini_api_key: Optional[str] = None):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.nseindia.com/companies-listing/corporate-filings-announcements",
            "Connection": "keep-alive"
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        # Instantiate with manually provided key, or let the Client check default locations/env
        self.ai_client = genai.Client(api_key=gemini_api_key)

    def _establish_nse_session(self) -> bool:
        try:
            print("[*] Accessing NSE Home page to capture cookies...")
            response = self.session.get(self.NSE_HOME_URL, timeout=15)
            if response.status_code == 200:
                print("[+] Successfully initialized cookies.")
                return True
            print(f"[-] Failed to establish cookie session. Status Code: {response.status_code}")
            return False
        except Exception as e:
            print(f"[-] Exception during session initialization: {str(e)}")
            return False

    def fetch_latest_announcements(self, target_tickers: List[str]) -> List[dict]:
        if not self._establish_nse_session():
            return []
        try:
            print(f"[*] Hitting corporate announcements endpoint: {self.NSE_API_URL}")
            response = self.session.get(self.NSE_API_URL, timeout=15)
            if response.status_code != 200:
                return []
            
            data = response.json()
            filtered_announcements = []
            for item in data:
                ticker = item.get("symbol", "").strip()
                if ticker in target_tickers:
                    filtered_announcements.append({
                        "ticker": ticker,
                        "desc": item.get("desc", ""),
                        "attachement_link": item.get("attachment", ""),
                        "date": item.get("dt", ""),
                        "title": item.get("title", "")
                    })
            return filtered_announcements
        except Exception as e:
            print(f"[-] Exception: {str(e)}")
            return []

    def download_and_extract_pdf(self, attachment_suffix: str) -> Optional[str]:
        if not attachment_suffix:
            return None
        pdf_url = f"https://archives.nseindia.com/corporate/{attachment_suffix}"
        try:
            response = self.session.get(pdf_url, stream=True, timeout=20)
            if response.status_code != 200:
                return None

            with tempfile.TemporaryDirectory() as temp_dir:
                temp_pdf_path = os.path.join(temp_dir, "announcement.pdf")
                with open(temp_pdf_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

                full_text = []
                with pdfplumber.open(temp_pdf_path) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            full_text.append(page_text)
                
                return "\n--- PAGE BREAK ---\n".join(full_text).strip()
        except Exception as e:
            print(f"[-] Error: {str(e)}")
            return None

    def extract_catalyst_json(self, extracted_text: str, target_model: str = "gemini-2.5-flash") -> Optional[str]:
        system_instruction = (
            "You are an elite quantitative analyst extracting market-moving catalysts from corporate announcements. "
            "Examine the document context carefully. Your output must strictly match the expected JSON structure. "
            "CRITICAL: For the 'ticker' field, you must extract the OFFICIAL NSE (National Stock Exchange of India) "
            "trading symbol (e.g., 'COCHINSHIP' instead of 'CSL', or 'MAZDOCK' instead of 'MDL'). Do not use generic abbreviations."
        )

        prompt = f"""
        Analyze the following corporate announcement and extract key strategic drivers. 
        Identify if there is an active catalyst and determine its financial impact.
        
        Rules:
        - For 'monetary_value_cr', calculate or extract the value directly in Crore INR.
        - If no monetary value is defined, set it to null.
        - The summary should explain 'what', 'who', and 'the impact' in exactly 1 or 2 objective sentences.

        Document Text:
        ---
        {extracted_text}
        ---
        """
        try:
            response = self.ai_client.models.generate_content(
                model=target_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=CatalystAnalysis,
                    temperature=0.1,
                )
            )
            return response.text
        except Exception as e:
            print(f"[-] Error calling Gemini API: {str(e)}")
            return None


# =====================================================================
# 3. Local Verification Run
# =====================================================================
if __name__ == "__main__":
    print("===============================================================")
    print("      AI SCOUT (Component 1) - Local Simulation Verification    ")
    print("===============================================================")

    # 1. Dynamically read the API Key from directory tree
    api_key = load_api_key()

    # 2. Initialize our pipeline with the retrieved key
    pipeline = AIScoutPipeline(gemini_api_key=api_key)

    mock_pdf_announcement_text = """
    MAZAGON DOCK SHIPBUILDERS LIMITED
    Ref: MDL/SEC/SE/2026/08
    Date: May 10, 2026
    
    Sub: Press Release - Award of Major Shipbuilding Contract worth Rs. 1,200 Crores.
    
    We are pleased to inform that Mazagon Dock Shipbuilders Limited (MDL) has received an order 
    from the Ministry of Defence, Government of India, for the construction and supply of 
    three (03) advanced stealth frigates for the Indian Navy.
    Total Value: INR 12,000,000,000 (Indian Rupees One Thousand Two Hundred Crore only).
    """

    print("\n[*] Running Local Pipeline Verification with Mock PDF Text...")
    
    if api_key:
        print("[*] Gemini key acquired. Activating live AI extraction...")
        structured_json = pipeline.extract_catalyst_json(mock_pdf_announcement_text)
        if structured_json:
            print("\n[+] Success! Parsed Structured JSON from LLM:\n")
            parsed_dict = json.loads(structured_json)
            print(json.dumps(parsed_dict, indent=4))
        else:
            print("[-] Live extraction returned an empty result.")
    else:
        print("\n[!] No active API key found in geminikey.txt or Environment variables. Fallback verification mock:")
        mock_output = {
            "ticker": "MAZDOCK",
            "catalyst_detected": True,
            "catalyst_type": "Order Win",
            "summary": "Mazagon Dock wins a major defense contract worth Rs. 1,200 Crore from the Ministry of Defence to construct three advanced stealth frigates.",
            "monetary_value_cr": 1200.0,
            "catalyst_confidence": 0.98
        }
        print(json.dumps(mock_output, indent=4))

    print("\n===============================================================")
