import yfinance as yf
import pandas as pd
from Quant_script.quant_validator import QuantValidator

def validate_real_nse_stock(ticker_symbol: str):
    """
    Downloads 18 months of real daily data from NSE and validates 
    the trend and dynamic volatility bracket boundaries.
    """
    print("=" * 80)
    print(f"REAL-DATA VALIDATION RUN: {ticker_symbol}")
    print("=" * 80)
    
    # 1. Download real NSE data from Yahoo Finance
    # Note: NSE tickers on Yahoo Finance end with '.NS'
    yf_ticker = f"{ticker_symbol}.NS"
    print(f"Downloading historical data for {yf_ticker}...")
    
    # We download 500 days of data to easily cover the 252-day NATR lookback window
    df = yf.download(yf_ticker, period="2y", interval="1d")
    
    if df.empty or len(df) < 300:
        print(f"❌ Error: Could not retrieve enough data for {ticker_symbol}.")
        return

    # yfinance returns multi-index columns sometimes; we flatten them for security
    df.columns = [col[0].lower() if isinstance(col, tuple) else col.lower() for col in df.columns]
    
    # 2. Initialize our Validator and calculate real mathematical indicators
    validator = QuantValidator()
    calculated_df = validator.calculate_indicators(df)
    
    # 3. Pass the real-market DataFrame to our Bouncer
    passed, execution_params = validator.validate_execution_gate(calculated_df)
    
    if passed:
        print(f"🟢 TRADE AUTHORIZED FOR {ticker_symbol}")
        print(f"  - Volatility Regime: {execution_params['regime']}")
        print(f"  - Volatility Percentile: {execution_params['natr_percentile'] * 100:.2f}%")
        print(f"  - Current Stock Price: INR {execution_params['current_price']:.2f}")
        print(f"  - 20-Day EMA Trend Line: INR {execution_params['ema_20']:.2f}")
        print(f"  - 14-Day True Daily Range (ATR): INR {execution_params['atr']:.2f}")
        print(f"  - Calculated LIMIT BUY Entry: INR {execution_params['entry']:.2f}")
        print(f"  - Dynamic STOP-LOSS (SL): INR {execution_params['stop_loss']:.2f}")
        print(f"  - Dynamic TAKE-PROFIT (TP): INR {execution_params['take_profit']:.2f}")
        print(f"  - Statistical Risk/Reward: {execution_params['risk_reward_ratio']}:1")
    else:
        print(f"🔴 TRADE BLOCKED FOR {ticker_symbol}")
        print(f"  - Reason: {execution_params.get('reason', 'Unknown structural rejection.')}")
        
    print("=" * 80)

if __name__ == "__main__":
    # Install yfinance first: pip install yfinance
    # Let's test two different real-world market states:
    
    # 1. Mazagon Dock Shipbuilders (MAZDOCK) - Typically high volatility
    validate_real_nse_stock("MAZDOCK")
    
    # 2. A stock that might be in a downtrend (to test the trend bouncer rejection)
    validate_real_nse_stock("BANDHANBNK")