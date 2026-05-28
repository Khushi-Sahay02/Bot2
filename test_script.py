"""
test_full_pipeline.py
Diagnostic utility to simulate a live NSE API broadcast event, testing the end-to-end
idempotency, text extraction, and quantitative risk routing matrix.
"""
import json
import logging
from live_scanner import LiveScannerAutomator, IngestionCacheManager

# Setup clean terminal visibility
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] - %(message)s")
logger = logging.getLogger("PipelineTester")

def run_live_injection_test():
    print("=================================================================")
    print("        NIFTY MIDCAP 150 BOT - LIVE INJECTION TEST RUN          ")
    print("=================================================================")

    # 1. Initialize the live infrastructure automator with our targets
    targets = ["MAZDOCK", "COCHINSHIP", "TATAELXSI"]
    automator = LiveScannerAutomator(target_tickers=targets, interval_seconds=5)
    
    # 2. Simulate a live, unparsed payload string matching our target ticker
    mock_live_announcement_text = """
    MAZAGON DOCK SHIPBUILDERS LIMITED
    Dockyard Road, Mazagaon, Mumbai - 400010.
    
    Sub: Press Release - Strategic Order Win from Ministry of Defence worth Rs. 1,500 Crores.
    
    Dear Sir/Madam,
    In compliance with Regulation 30 of SEBI regulations, we are pleased to inform that 
    Mazagon Dock Shipbuilders Limited (MAZDOCK) has secured an official contract from the 
    Ministry of Defence, Government of India, for the design, construction, and delivery of 
    four (04) additional advanced multi-role patrol vessels for the Indian Coast Guard.
    
    The total firm value of the contract is INR 15,000,000,000 (Rupees One Thousand Five Hundred Crores only). 
    Execution timeline is fixed at 28 months.
    """

    # 3. Build a mock JSON item that mimics the exact format of the live NSE API feed array
    mock_api_feed_item = {
        "symbol": "MAZDOCK",
        "title": "Press Release - Award of Major Shipbuilding Contract",
        "desc": "Award of major contract worth Rs. 1,500 Crores for patrol vessels",
        "dt": "16-May-2026 11:30:00",
        "attachment": "mock_filing_attachment.pdf"
    }

    logger.info("[*] Generating unique signature hash for the simulated event...")
    sig = automator.generate_announcement_signature(mock_api_feed_item)
    
    # Reset tracking state for this specific test signature to ensure it fires cleanly
    cache = IngestionCacheManager()
    if sig in cache.processed_signatures:
        logger.info("[*] Clearing prior cache footprints to ensure pristine test execution...")
        cache.processed_signatures.remove(sig)
        with open(cache.filepath, "w") as f:
            json.dump(list(cache.processed_signatures), f)

    logger.info(f"[📢 MOCK API BROADCAST INJECTED] Ticker: {mock_api_feed_item['symbol']}")
    
    # 4. Directly execute the internal automation handoff loop bypassing the network download wait
    # We override the inner PDF download step dynamically for this diagnostic test
    logger.info("[*] Bypassing file archive download... Injecting raw text directly into Core Risk Engine.")
    
    # Simulating the exact internal execution logic block from your live scanner loop:
    if automator.cache.is_new(sig):
        logger.info(f"[+] Cache verification passed! Proceeding to execute quantitative evaluation rules...")
        
        # We manually call the pipeline runner with our pristine text block and structured book values
        from AI_scout.main_pipeline import run_catalyst_pipeline
        
        simulated_order_book_asks = [
            {"price": 2050.5, "quantity": 5000},
            {"price": 2051.0, "quantity": 4000},
            {"price": 2052.0, "quantity": 6000}
        ]
        
        ticket = run_catalyst_pipeline(
            raw_announcement_text=mock_live_announcement_text,
            intended_qty=100,  # Highly safe, clearing our 5% liquidity rule
            upper_circuit=3500.0,
            level_5_asks=simulated_order_book_asks,
            current_market_price=2050.0
        )
        
        # Commit signature to processed file index to guarantee idempotency layout
        automator.cache.mark_as_processed(sig)
        logger.info(f"[+] Unique event signature committed to processed_ids.json.")
        
        print("\n=================================================================")
        print("                 GENERATED PRODUCTION LOG ENTRIES               ")
        print("=================================================================")
        if ticket.get("execution_decision", {}).get("decision") == "PROCEED_TO_DASHBOARD":
            print(f"🟢 [LIVE SIGNAL EMITTED] Ticker: {ticket['ticker']} passed all parameters!")
            print(f"   -> Entry Target: INR {ticket['execution_decision']['trade_specifications']['entry']}")
            print(f"   -> Risk Stop Loss: INR {ticket['execution_decision']['trade_specifications']['stop_loss']}")
            print(f"   -> Target Take Profit: INR {ticket['execution_decision']['trade_specifications']['take_profit']}")
            print(f"   -> Risk/Reward Multiplier: {ticket['execution_decision']['trade_specifications']['risk_reward_ratio']}x")
        else:
            print(f"❌ [LIVE SIGNAL REJECTED] Reason: {ticket['execution_decision'].get('failed_checks')}")
        print("=================================================================\n")
        
    else:
        logger.warning("[-] Core loop failed: Signal dropped as duplicate by Cache Manager layer.")

if __name__ == "__main__":
    run_live_injection_test()

