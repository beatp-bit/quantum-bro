import argparse
import time
import sys
import requests
from dotenv import load_dotenv
import os
from openai import OpenAI
from data.cmc_fetcher import get_token_info, get_global_metrics
from signals.sentiment import analyze_sentiment
from signals.regime import detect_regime
from signals.rsi_multiframe import get_rsi_values
from strategy.core import combine_signals

load_dotenv()

# ========== CONFIGURAZIONE ==========
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

TOKENS = ["BTC", "ETH", "BNB", "SOL", "HYPE"]
INTERVAL_MINUTES = 60
INTERVAL_SECONDS = INTERVAL_MINUTES * 60

print(f"\n🔧 QUANTUM BRO starting...")
print(f"   Tokens: {', '.join(TOKENS)}")
print(f"   Interval: {INTERVAL_MINUTES} minutes\n")

# ========== TELEGRAM ==========
def send_telegram(message):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"}, timeout=10)
    except Exception as e:
        print(f"[Telegram] Error: {e}")

# ========== DEEPSEEK ==========
def get_deepseek_strategy(signal_data):
    if not DEEPSEEK_API_KEY:
        return None
    try:
        client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")
        prompt = f"""You are a crypto strategist. Based on the data below, give 2 sentences of actionable advice.

Token: {signal_data['token']}
Price: ${signal_data['price']:.2f}
Regime: {signal_data['regime']}
Sentiment: {signal_data['sentiment']} (Score: {signal_data['sentiment_score']:+d})
Signal: {signal_data['decision']}
Score: {signal_data['total_score']:.1f}/100

Output only the advice, no explanations."""
        
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=150
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"[DeepSeek] Error: {e}")
        return None

# ========== ANALISI ==========
def analyze_and_send(token):
    print(f"[{time.strftime('%H:%M:%S')}] Analyzing {token}...")
    
    token_data = get_token_info(token)
    if not token_data or token_data.get('price', 0) == 0:
        print(f"❌ Failed to fetch data for {token}")
        return False
    
    global_data = get_global_metrics()
    current_price = token_data.get('price', 0)
    sentiment = analyze_sentiment(token_data, global_data)
    rsi_data = get_rsi_values(token)
    regime = detect_regime(token_data, sentiment['score'], 0)
    
    decision = combine_signals(
        token_symbol=token,
        regime=regime,
        sentiment=sentiment,
        liquidation_signal={"signal": "NEUTRAL", "strength": 0, "score": 0},
        rsi_signal=rsi_data['signal'],
        price_data=token_data
    )
    
    signal_data = {
        "token": token,
        "price": current_price,
        "regime": regime['regime'],
        "sentiment": sentiment['label'],
        "sentiment_score": sentiment['score'],
        "decision": decision['signal'],
        "total_score": decision['total_score']
    }
    
    deepseek_strategy = get_deepseek_strategy(signal_data)
    
    # Telegram message
    signal_emoji = "⚪"
    if "SHORT" in decision['signal']:
        signal_emoji = "🔴"
    elif "LONG" in decision['signal']:
        signal_emoji = "🟢"
    
    msg = f"🤖 <b>QuantumBro AI Strategy Agent</b> | ${token}\n"
    msg += f"⏱ Update\n"
    msg += f"📊 Signal: {signal_emoji} {decision['signal']}\n\n"
    msg += f"⚙️ METRICS\n"
    msg += f"Score: {decision['total_score']:+.1f}/100\n"
    msg += f"Price: ${current_price:.2f}\n"
    msg += f"Regime: {regime['regime']} ({regime['confidence']}%)\n"
    msg += f"Sentiment: {sentiment['label']} ({sentiment['score']:+d})\n"
    msg += f"RSI: {rsi_data['rsi_daily']:.1f}"
    
    if deepseek_strategy:
        msg += f"\n\n🧠 <b>AI STRATEGY</b>\n{deepseek_strategy}"
    
    send_telegram(msg)
    print(f"✅ {token} done at {time.strftime('%H:%M:%S')}")
    return True

# ========== MAIN LOOP ==========
def main():
    print("🟢 QUANTUM BRO started.\n")
    send_telegram(f"🟢 QUANTUM BRO is now online. Monitoring {', '.join(TOKENS)} every {INTERVAL_MINUTES} minutes.")
    
    idx = 0
    while True:
        try:
            token = TOKENS[idx % len(TOKENS)]
            print(f"\n--- Cycle {idx // len(TOKENS) + 1}, Token {idx % len(TOKENS) + 1}/{len(TOKENS)}: {token} ---")
            
            analyze_and_send(token)
            
            idx += 1
            
            # Attendi esattamente INTERVAL_SECONDS prima del prossimo token
            print(f"⏳ Waiting {INTERVAL_MINUTES} minutes...")
            time.sleep(INTERVAL_SECONDS)
            
        except KeyboardInterrupt:
            print("\n🛑 Bot stopped.")
            sys.exit(0)
        except Exception as e:
            print(f"❌ Error: {e}")
            time.sleep(60)

if __name__ == "__main__":
    main()