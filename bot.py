import pandas as pd
import yfinance as yf
import time
from datetime import datetime
import warnings
import requests

warnings.filterwarnings('ignore', category=FutureWarning)
warnings.filterwarnings('ignore', category=UserWarning)

# 🔐 તમારા સેવ કરેલા અસલી ટેલિગ્રામ સેટિંગ્સ
TELEGRAM_TOKEN = "7449557760:AAFrX6l3g0U0D3bXz-SDF83bXmP0l9Kls"
TELEGRAM_CHAT_ID = "1439908852"

# 💰 Virtual Account Setting
VIRTUAL_BALANCE = 10000.0
ACTIVE_POSITIONS = {}  

ASSETS_TO_TRADE = {
    'BTC-USD': 'Bitcoin',
    'ETH-USD': 'Ethereum',
    'SOL-USD': 'Solana',
    'EURUSD=X': 'EUR/USD',
    'GBPUSD=X': 'GBP/USD',
    'GC=F': 'Gold',
    'SI=F': 'Silver'
}

def send_telegram_message(message):
    """ તમારા મોબાઇલ પર ટેલિગ્રામ મેસેજ શૂટ કરશે """
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "Markdown"}
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f"❌ ટેલિગ્રામ મેસેજ મોકલવામાં ભૂલ થઈ: {e}")

def fetch_live_market_data(ticker):
    try:
        df = yf.download(tickers=ticker, period='5d', interval='15m', auto_adjust=True, progress=False)
        if df.empty or len(df) < 20: 
            return pd.DataFrame()
            
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0].lower() for col in df.columns]
        else:
            df.columns = [col.lower() for col in df.columns]
        return df
    except Exception:
        return pd.DataFrame()

def mega_liquidity_bot():
    global VIRTUAL_BALANCE, ACTIVE_POSITIONS
    
    current_time_str = datetime.now().strftime('%H:%M:%S')
    dashboard_updates = []

    for ticker, asset_name in ASSETS_TO_TRADE.items():
        try:
            df = fetch_live_market_data(ticker)
            
            if df.empty:
                dashboard_updates.append(f"{asset_name}: OFFLINE")
                continue
            
            # SMC & Liquidity Range
            df['recent_high'] = df['high'].rolling(window=10).max()
            df['recent_low'] = df['low'].rolling(window=10).min()
            df['major_support'] = df['low'].rolling(window=96).min()
            df['major_resistance'] = df['high'].rolling(window=96).max()
            
            i = -1
            o1, c1, h1, l1 = df['open'].iloc[i-1], df['close'].iloc[i-1], df['high'].iloc[i-1], df['low'].iloc[i-1]
            o2, c2, h2, l2 = df['open'].iloc[i-2], df['close'].iloc[i-2], df['high'].iloc[i-2], df['low'].iloc[i-2]
            
            liq_low = df['recent_low'].iloc[i-2]
            liq_high = df['recent_high'].iloc[i-2]
            maj_sup = df['major_support'].iloc[i-1]
            maj_res = df['major_resistance'].iloc[i-1]
            
            live_price = df['close'].iloc[i]
            tr1 = (h1 - l1 if (h1 - l1) > 0 else 0.0001)
            
            # લિક્વિડિટી ફિલ્ટર્સ (પાકી ગયેલી કેન્ડલ પર)
            is_bullish_sweep = (l1 < liq_low) and (c1 > liq_low)
            is_bearish_sweep = (h1 > liq_high) and (c1 < liq_high)
            
            is_hammer = ((min(o1, c1) - l1) / tr1 > 0.6) and (c1 > o1)
            is_shooting_star = ((h1 - max(o1, c1)) / tr1 > 0.6) and (c1 < o1)
            is_bullish_engulfing = (c2 < o2) and (c1 > o1) and (c1 >= o2)
            is_bearish_engulfing = (c2 > o2) and (c1 < o1) and (c1 <= o2)
            
            c_name = "None"
            if is_bullish_engulfing or is_hammer: c_name = "Bullish Setup"
            elif is_bearish_engulfing or is_shooting_star: c_name = "Bearish Setup"

            # 🛑 1. P&L Management (Trade Close)
            if ticker in ACTIVE_POSITIONS:
                pos = ACTIVE_POSITIONS[ticker]
                entry = pos['entry']
                pnl_pct = ((live_price - entry) / entry) * 100 if pos['type'] == "BUY" else ((entry - live_price) / entry) * 100
                
                if pnl_pct >= 1.5 or pnl_pct <= -0.75:
                    trade_pnl_usd = 2000 * (pnl_pct / 100)
                    VIRTUAL_BALANCE += trade_pnl_usd
                    
                    # 📱 ટેલિગ્રામ પર પ્રોફિટ/લોસ એલર્ટ
                    status_emoji = "🟢 PROFIT" if trade_pnl_usd > 0 else "🔴 LOSS"
                    msg = (
                        f"🔔 *[TRADE CLOSED - {status_emoji}]*\n"
                        f"📦 Asset: {asset_name}\n"
                        f"📊 P&L: {pnl_pct:.2f}% (${trade_pnl_usd:.2f})\n"
                        f"💰 Total Balance: ${VIRTUAL_BALANCE:.2f}\n"
                        f"⏰ Time: {current_time_str}"
                    )
                    send_telegram_message(msg)
                    
                    del ACTIVE_POSITIONS[ticker]
                else:
                    dashboard_updates.append(f"{asset_name}: {live_price:.2f} ({pnl_pct:.2f}%)")
            
            # 🎯 2. New Order Decision Making
            else:
                # BUY: લિક્વિડિટી સ્વીપ
                if (l1 <= maj_sup * 1.001 or is_bullish_sweep) and c_name == "Bullish Setup":
                    ACTIVE_POSITIONS[ticker] = {"type": "BUY", "entry": live_price}
                    
                    # 📱 ટેલિગ્રામ BUY એલર્ટ
                    msg = (
                        f"🚀 *[AI ORDER - BUY]* \n"
                        f"📦 Asset: {asset_name}\n"
                        f"📍 Price: {live_price:.4f}\n"
                        f"⚡ Reason: Liquidity Sweep + Bullish Candle\n"
                        f"⏰ Time: {current_time_str}"
                    )
                    send_telegram_message(msg)
                        
                # SELL: રેઝિસ્ટન્સ સ્વીપ
                elif (h1 >= maj_res * 0.999 or is_bearish_sweep) and c_name == "Bearish Setup":
                    ACTIVE_POSITIONS[ticker] = {"type": "SELL", "entry": live_price}
                    
                    # 📱 ટેલિગ્રામ SELL એલર્ટ
                    msg = (
                        f"💥 *[AI ORDER - SELL]* \n"
                        f"📦 Asset: {asset_name}\n"
                        f"📍 Price: {live_price:.4f}\n"
                        f"⚡ Reason: Liquidity Sweep + Bearish Candle\n"
                        f"⏰ Time: {current_time_str}"
                    )
                    send_telegram_message(msg)
                else:
                    if ticker in ['GC=F', 'SI=F', 'EURUSD=X', 'GBPUSD=X']:
                        dashboard_updates.append(f"{asset_name}: {live_price:.4f}")
                    else:
                        dashboard_updates.append(f"{asset_name}: {live_price:.2f}")
                    
        except Exception as e:
            continue

    if len(dashboard_updates) > 0:
        all_status = " | ".join(dashboard_updates[:3])
        print(f"⏳ [{current_time_str}] {all_status}", end="\r")

if __name__ == "__main__":
    print("🛰️ AI MEGA LIQUIDITY BOT WITH TELEGRAM LIVE...")
    
    # બોટ ચાલુ થતાં જ ટેલિગ્રામ પર વેલકમ મેસેજ જશે
    send_telegram_message("🤖 *AI Mega Liquidity Bot* સફળતાપૂર્વક ક્લાઉડ પર લાઈવ થઈ ગયો છે! વૉચિંગ ચાલુ છે... 🔎")
    
    while True:
        try:
            mega_liquidity_bot()
            time.sleep(60)
        except KeyboardInterrupt:
            print("\n🛑 બોટ બંધ કરવામાં આવ્યો છે.")
            break
        except Exception as e:
            time.sleep(10)
            continue
