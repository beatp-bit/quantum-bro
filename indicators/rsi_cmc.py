from typing import List, Dict

def calculate_rsi_from_changes(pct_changes: List[float], period: int = 14) -> float:
    """
    Calcola un RSI approssimato da una serie di cambi percentuali.
    pct_changes: lista di variazioni giornaliere percentuali (es. +2.5, -1.3)
    """
    if len(pct_changes) < period:
        return 50.0
    
    # Converti percentuali in variazioni assolute (scalate)
    deltas = [c / 100 for c in pct_changes[-period:]]
    gains = [d for d in deltas if d > 0]
    losses = [-d for d in deltas if d < 0]
    
    avg_gain = sum(gains) / period if gains else 0
    avg_loss = sum(losses) / period if losses else 0
    
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def get_rsi_for_timeframes(symbol: str, timeframes: List[str] = ['1d'], period: int = 14) -> Dict[str, float]:
    """
    Stima l'RSI usando i cambi percentuali disponibili da CMC.
    Per timeframe non daily restituisce 50 (neutro).
    """
    import os
    import requests
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("CMC_API_KEY")
    rsi_dict = {}
    
    for tf in timeframes:
        if tf in ['1d', 'daily']:
            try:
                # Usa l'endpoint quotes/latest per ottenere i change percentuali storici?
                # Purtroppo l'endpoint gratuito non dà storico. Usiamo un approccio semplificato:
                # RSI stimato dai change 24h e 7d
                url = "https://pro-api.coinmarketcap.com/v1/cryptocurrency/quotes/latest"
                headers = {"X-CMC_PRO_API_KEY": api_key, "Accept": "application/json"}
                params = {"symbol": symbol.upper(), "convert": "USD"}
                response = requests.get(url, headers=headers, params=params, timeout=10)
                response.raise_for_status()
                data = response.json()
                quote = data.get("data", {}).get(symbol.upper(), {}).get("quote", {}).get("USD", {})
                pct_24h = quote.get("percent_change_24h", 0)
                pct_7d = quote.get("percent_change_7d", 0)
                
                # Euristica: combina 24h e 7d in un punteggio RSI-like (0-100)
                # Se il prezzo sale molto, RSI > 70; se scende molto, RSI < 30
                # Media ponderata: 70% peso al 7d, 30% al 24h
                weighted_pct = (pct_7d * 0.7) + (pct_24h * 0.3)
                # Trasforma in RSI (0-100)
                # -20% diventa RSI 20, +20% diventa RSI 80
                rsi = 50 + weighted_pct * 1.5
                rsi = max(20, min(80, rsi))
                rsi_dict[tf] = round(rsi, 1)
            except Exception as e:
                print(f"[RSI CMC] Error: {e}")
                rsi_dict[tf] = 50.0
        else:
            rsi_dict[tf] = 50.0
    return rsi_dict