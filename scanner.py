import requests
import time
import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
CHAT_ID = os.getenv("CHAT_ID", "")
BYBIT_BASE = "https://api.bybit.com"

prev_iv = None
price_history = []

def send_tg(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})

def get_btc_price():
    r = requests.get(f"{BYBIT_BASE}/v5/market/tickers", params={"category": "linear", "symbol": "BTCUSDT"}, timeout=10)
    return float(r.json()["result"]["list"][0]["lastPrice"])

def get_btc_iv():
    r = requests.get(f"{BYBIT_BASE}/v5/market/tickers", params={"category": "option", "symbol": "BTC"}, timeout=10)
    tickers = r.json()["result"]["list"]
    price = get_btc_price()
    ivs = []
    for t in tickers:
        try:
            strike = float(t["symbol"].split("-")[2])
        except:
            continue
        if abs(strike - price) / price < 0.05 and t.get("markIv"):
            ivs.append(float(t["markIv"]) * 100)
    return sum(ivs) / len(ivs) if ivs else None

def main():
    global prev_iv
    send_tg("✅ Сканер волатильности BTC запущен. Слежу за IV и движением на 2%.")
    while True:
        try:
            price = get_btc_price()
            iv = get_btc_iv()
            now = time.time()
            price_history.append((now, price))
            price_history[:] = [(t, p) for t, p in price_history if now - t < 3600]
            if len(price_history) > 1:
                old_price = price_history[0][1]
                change = (price - old_price) / old_price * 100
                if abs(change) >= 2:
                    direction = "🚀 ВЫРОС" if change > 0 else "📉 УПАЛ"
                    send_tg(f"⚠️ <b>BTC дернулся на {change:.2f}% за час!</b>\n{direction} с {old_price:.0f}$ до {price:.0f}$\nПроверь связку фьючерс + пут 48.000!")
                    price_history.clear()
            if iv is not None and prev_iv is not None:
                iv_change = iv - prev_iv
                if iv_change >= 5:
                    send_tg(f"🔴 <b>IV резко ВЫРОСЛА!</b>\nБыло {prev_iv:.1f}% -> Стало {iv:.1f}% (+{iv_change:.1f})\n<b>Вывод:</b> Опционы ДОРОГИЕ. Выгодно ПРОДАВАТЬ опционы, а ПОКУПАТЬ - невыгодно.")
                elif iv_change <= -5:
                    send_tg(f"🟢 <b>IV резко УПАЛА!</b>\nБыло {prev_iv:.1f}% -> Стало {iv:.1f}% ({iv_change:.1f})\n<b>Вывод:</b> Опционы ДЕШЕВЫЕ. Выгодно ПОКУПАТЬ опционы (пут для защиты), а ПРОДАВАТЬ - невыгодно.")
            if iv is not None:
                prev_iv = iv
                print(f"BTC: {price:.0f}$ | IV: {iv:.1f}%")
        except Exception as e:
            print(f"Ошибка: {e}")
        time.sleep(60)

if __name__ == "__main__":
    main()
