import os
from dotenv import load_dotenv
from openai import OpenAI
from main import get_signal_dict

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

def get_agent_analysis(token: str = "HYPE") -> dict:
    signal_data = get_signal_dict(token)
    if "error" in signal_data:
        return {"error": signal_data["error"]}
    
    prompt = f"""You are a crypto trading strategist. Based on the following signal data, provide a concise trading strategy (2-3 sentences).

Signal data:
- Asset: {signal_data['token']}
- Price: ${signal_data['price']:,.2f}
- Regime: {signal_data['regime']} (confidence: {signal_data['regime_confidence']}%)
- Sentiment: {signal_data['sentiment']} (score: {signal_data['sentiment_score']:+d})
- Decision: {signal_data['decision']}
- Action: {signal_data['action']}
- Confidence: {signal_data['confidence']}%
- Total Score: {signal_data['total_score']:.1f}

Guidelines:
- If decision is HOLD: suggest waiting for clearer signals
- If decision is SHORT: suggest short position with the suggested levels
- If decision is LONG: suggest long position with the suggested levels
- Be specific and actionable
- Keep it short (max 3 sentences)

Output only the strategy text, no explanations."""
    
    if not DEEPSEEK_API_KEY:
        agent_output = "⚠️ DeepSeek API key not set. Strategy cannot be generated."
    else:
        try:
            client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=200
            )
            agent_output = response.choices[0].message.content.strip()
        except Exception as e:
            agent_output = f"⚠️ Agent error: {e}"
    
    return {
        "signal": signal_data,
        "agent_strategy": agent_output
    }

if __name__ == "__main__":
    print("=" * 65)
    print("🤖 QUANTUM BRO + DeepSeek Agent")
    print("=" * 65)
    
    result = get_agent_analysis("HYPE")
    
    if "error" in result:
        print(f"\n❌ {result['error']}")
    else:
        s = result['signal']
        
        print("\n📡 RAW SIGNAL DATA (from CMC)")
        print("-" * 40)
        print(f"   Token: {s['token']}")
        print(f"   Price: ${s['price']:,.2f}")
        print(f"   Regime: {s['regime']} ({s['regime_confidence']}% confidence)")
        print(f"   Sentiment: {s['sentiment']} (Score: {s['sentiment_score']:+d})")
        print(f"   Decision: {s['decision']} | Confidence: {s['confidence']}% | Score: {s['total_score']:.1f}")
        
        if s.get('levels'):
            levels = s['levels']
            print(f"\n   Entry: ${levels.get('entry', 0):,.2f}")
            print(f"   Stop Loss: ${levels.get('stop_loss', 0):,.2f}")
            print(f"   Take Profit: ${levels.get('take_profit_1', 0):,.2f}")
        
        print("\n" + "-" * 40)
        print("🧠 AGENT STRATEGY (DeepSeek)")
        print("-" * 40)
        print(f"   {result['agent_strategy']}")
    
    print("=" * 65)
    input("\nPress Enter to exit...")   # <-- AGGIUNTA