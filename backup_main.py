import argparse
import time
import sys
from data.cmc_fetcher import get_token_info, get_global_metrics
from signals.sentiment import analyze_sentiment
from signals.regime import detect_regime
from signals.rsi_multiframe import get_rsi_values
from strategy.core import combine_signals
from strategy.risk import calculate_atr, dynamic_stop_loss, position_sizing

def main():
    parser = argparse.ArgumentParser(description="QUANTUM BRO - CMC Trading Bot")
    parser.add_argument("--token", type=str, default="BTC", help="Token symbol (BTC, ETH, etc.)")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    args = parser.parse_args()
    
    print("\n🟢 QUANTUM BRO (CMC only) avviato.\n")
    
    while True:
        try:
            print(f"\n🔍 Analyzing {args.token.upper()} at {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            
            token_data = get_token_info(args.token)
            global_data = get_global_metrics()
            if not token_data:
                print("❌ Failed to fetch token data. Check CMC API key.")
                time.sleep(300)
                continue
            
            current_price = token_data.get('price', 0)
            
            sentiment = analyze_sentiment(token_data, global_data)
            rsi_data = get_rsi_values(args.token.upper())
            regime = detect_regime(token_data, sentiment['score'], 0)
            
            decision = combine_signals(
                token_symbol=args.token.upper(),
                regime=regime,
                sentiment=sentiment,
                liquidation_signal={"signal": "NEUTRAL", "strength": 0, "score": 0},
                rsi_signal=rsi_data['signal'],
                price_data=token_data
            )
            
            atr = calculate_atr(token_data)
            action = decision.get('action', 'HOLD')
            
            if action in ['SHORT', 'LONG']:
                dynamic_sl = dynamic_stop_loss(current_price, atr, action, 2.0)
            else:
                dynamic_sl = None
            
            suggested_capital = 100
            position_size = position_sizing(suggested_capital, decision['confidence'])
            
            # OUTPUT
            print(f"💰 Price: ${current_price:,.2f} | 24h: {token_data['percent_change_24h']:+.2f}% | 7d: {token_data['percent_change_7d']:+.2f}%")
            print(f"🌍 BTC Dominance: {global_data.get('btc_dominance', 0):.1f}% | Market Cap 24h: {global_data.get('market_cap_change_24h', 0):+.2f}%")
            
            print(f"\n📊 RSI (Daily): {rsi_data['rsi_daily']:.1f} ({rsi_data['zone_daily']})")
            print(f"\n🧠 SENTIMENT: {sentiment['label']} (Score: {sentiment['score']:+d}/100)")
            print(f"\n🌍 REGIME: {regime['regime_short']} (Confidence: {regime['confidence']}%)")
            print(f"   📋 Strategy: {regime['strategy']}")
            
            print("\n" + "=" * 65)
            print(f"🎯 FINAL DECISION: {decision['signal']} ({decision['intensity']})")
            print(f"   Confidence: {decision['confidence']}% | Total Score: {decision['total_score']:+.1f}/100")
            
            if decision['levels']:
                levels = decision['levels']
                print("\n   💰 SUGGESTED LEVELS:")
                print(f"      Entry: ${levels['entry']:,.2f}")
                print(f"      Stop Loss: ${levels['stop_loss']:,.2f}")
                print(f"      Take Profit 1: ${levels['take_profit_1']:,.2f}")
                print(f"      Take Profit 2: ${levels['take_profit_2']:,.2f}")
                print(f"      Take Profit 3: ${levels['take_profit_3']:,.2f}")
            
            if dynamic_sl:
                print(f"\n   📐 Dynamic Risk (ATR): Stop ${dynamic_sl:.2f} | Size ${position_size:.0f}")
            else:
                print(f"\n   📐 Dynamic Risk: No active position (signal: {action})")
            print("=" * 65)
            
            if args.verbose:
                print("\n📡 Detailed breakdown:")
                for sig in sentiment['signals']:
                    print(f"   {sig}")
                print(f"\n   📐 Regime reason: {regime['reason']}")
            
            print("\n⏳ Waiting 5 minutes...")
            time.sleep(300)
            
        except KeyboardInterrupt:
            print("\n🛑 Bot stopped.")
            sys.exit(0)
        except Exception as e:
            print(f"❌ Error: {e}")
            time.sleep(300)

if __name__ == "__main__":
    main()