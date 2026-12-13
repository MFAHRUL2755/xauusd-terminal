import os
import requests
import yfinance as yf
import pandas as pd

BOT_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"})

def analyze_xauusd():
    # Ambil data XAU/USD (GC=F / XAUUSD=X) timeframe 15 menit
    df = yf.download("GC=F", period="5d", interval="15m", progress=False)
    if df.empty or len(df) < 50:
        return

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    close = df["Close"]
    high = df["High"]
    low = df["Low"]

    # Indikator Pro: EMA 20, EMA 50, RSI 14, dan ATR 14
    df["EMA20"] = close.ewm(span=20, adjust=False).mean()
    df["EMA50"] = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()
    rs = gain / loss
    df["RSI"] = 100 - (100 / (1 + rs))

    tr = pd.concat([high - low, (high - close.shift()).abs(), (low - close.shift()).abs()], axis=1).max(axis=1)
    df["ATR"] = tr.rolling(14).mean()

    curr = df.iloc[-2]  # Candle yang baru saja tutup (anti false signal)
    prev = df.iloc[-3]

    price = float(curr["Close"])
    ema20 = float(curr["EMA20"])
    ema50 = float(curr["EMA50"])
    rsi = float(curr["RSI"])
    atr = float(curr["ATR"])

    # Logika Sinyal Crossover + Filter RSI
    signal = None
    if prev["EMA20"] <= prev["EMA50"] and ema20 > ema50 and 45 <= rsi <= 68:
        signal = "BUY"
        sl = price - (atr * 1.5)
        tp = price + (atr * 3.0)
    elif prev["EMA20"] >= prev["EMA50"] and ema20 < ema50 and 32 <= rsi <= 55:
        signal = "SELL"
        sl = price + (atr * 1.5)
        tp = price - (atr * 3.0)

    if signal:
        sl_pips = abs(price - sl) * 10
        msg = (
            f"🚨 *SINYAL XAU/USD ({signal}) - M15*\n\n"
            f"📍 *Harga Entry:* `{price:.2f}`\n"
            f"🛑 *Stop Loss:* `{sl:.2f}` ({sl_pips:.1f} Pips)\n"
            f"🎯 *Take Profit:* `{tp:.2f}` (RR 1:2)\n\n"
            f"📊 *Konfirmasi:* EMA20/50 Cross | RSI: {rsi:.1f}\n"
            f"⚠️ _Cek berita USD & hitung lot di Terminal V2 sebelum entry!_"
        )
        send_telegram(msg)

if __name__ == "__main__":
    analyze_xauusd()
