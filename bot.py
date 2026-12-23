import os, json, time, urllib.request, urllib.parse
from flask import Flask
import threading

TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

app = Flask(__name__)
@app.route('/')
def home():
    return "BOT IS RUNNING"

def api(method, data):
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/{method}"
        d = urllib.parse.urlencode(data).encode()
        return json.loads(urllib.request.urlopen(url, d, timeout=20).read())
    except Exception as e:
        print(e)
        return {}

def send_msg(text, buttons=None):
    data = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
    if buttons:
        data["reply_markup"] = json.dumps({"inline_keyboard": buttons})
    api("sendMessage", data)

def get_smart_signal():
    symbol = user_choice["market"]
    mname = user_choice["market_name"]
    tname = user_choice["time"]
    if tname in ["5s","15s","30s","1m","2m"]:
        interval = "1m"
    elif tname in ["5m","15m"]:
        interval = "5m"
    elif tname in ["30m"]:
        interval = "15m"
    else:
        interval = "1h"
    try:
        url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit=50"
        data = json.loads(urllib.request.urlopen(url, timeout=20).read())
        closes = [float(c[4]) for c in data]
        opens = [float(c[1]) for c in data]
        highs = [float(c[2]) for c in data]
        lows = [float(c[3]) for c in data]
        last = closes[-1]
        ema9 = sum(closes[-9:]) / 9
        ema21 = sum(closes[-21:]) / 21
        gains = losses = 0
        prices = closes[-15:]
        for i in range(1, 15):
            diff = prices[i] - prices[i-1]
            if diff >= 0: gains += diff
            else: losses -= diff
        rs = (gains/14) / (losses/14 + 0.00001)
        rsi = 100 - (100/(1+rs))
        is_green = closes[-1] > opens[-1]
        is_red = closes[-1] < opens[-1]
        res = max(highs[-50:]); sup = min(lows[-50:])
        up = down = 0; reason = []
        if ema9 > ema21: up+=1; reason.append("Trend UP")
        if ema9 < ema21: down+=1; reason.append("Trend DOWN")
        if rsi < 35: up+=1; reason.append(f"RSI {rsi:.1f} - UP chance")
        if rsi > 65: down+=1; reason.append(f"RSI {rsi:.1f} - DOWN chance")
        if is_green: up+=1; reason.append("Akhri Candle Green")
        if is_red: down+=1; reason.append("Akhri Candle Red")
        if last < sup + (sup*0.0005): up+=1; reason.append("Support se takraya")
        if last > res - (res*0.0005): down+=1; reason.append("Resistance se takraya")
        detail = "\n".join(reason)
        btn = [[{"text": "Dobara Signal Lo", "callback_data": "next"}], [{"text": "Market Badlo", "callback_data": "back_market"}]]
        if up >= 3 and up > down + 1:
            return f"UP - CALL\n\nMarket: {mname}\nTime: {tname}\nPrice: {last}\nRSI: {rsi:.1f}\n\nChart:\n{detail}", btn
        elif down >= 3 and down > up + 1:
            return f"DOWN - PUT\n\nMarket: {mname}\nTime: {tname}\nPrice: {last}\nRSI: {rsi:.1f}\n\nChart:\n{detail}", btn
        else:
            return f"WAIT - NO SIGNAL\n\nMarket: {mname}\nTime: {tname}\nPrice: {last}\nRSI: {rsi:.1f}\n\nChart:\n{detail}\n\nAbhi WAIT karo", btn
    except Exception as e:
        return f"Error: {e}", [[{"text": "Market Badlo", "callback_data": "back_market"}]]

user_choice = {"market": "EURUSDT", "market_name": "EUR/USD", "time": "1m"}

MARKETS = [
    [{"text": "EUR/USD", "callback_data": "m_EURUSDT|EUR/USD"}, {"text": "GBP/USD", "callback_data": "m_GBPUSDT|GBP/USD"}],
    [{"text": "AUD/USD", "callback_data": "m_AUDUSDT|AUD/USD"}],
    [{"text": "GOLD", "callback_data": "m_PAXGUSDT|GOLD"}],
    [{"text": "BTC/USDT", "callback_data": "m_BTCUSDT|BTC/USDT"}, {"text": "ETH/USDT", "callback_data": "m_ETHUSDT|ETH/USDT"}],
]

TIMES = [
    [{"text": "5s", "callback_data": "t_5s"}, {"text": "15s", "callback_data": "t_15s"}, {"text": "30s", "callback_data": "t_30s"}],
    [{"text": "1 Min", "callback_data": "t_1m"}, {"text": "2 Min", "callback_data": "t_2m"}, {"text": "5 Min", "callback_data": "t_5m"}],
    [{"text": "15 Min", "callback_data": "t_15m"}, {"text": "30 Min", "callback_data": "t_30m"}, {"text": "1 Hour", "callback_data": "t_1h"}],
    [{"text": "2 Hour", "callback_data": "t_2h"}],
    [{"text": "Back - Market Badlo", "callback_data": "back_market"}],
]

def show_market():
    send_msg("AHSAN PRO BOT\n\nPehle Market Select Karo:", MARKETS)

def show_time():
    send_msg(f"Market: {user_choice['market_name']}\n\nAb Time Select Karo:", TIMES)

def run_bot():
    show_market()
    offset = 0
    while True:
        try:
            url = f"https://api.telegram.org/bot{TOKEN}/getUpdates?offset={offset}&timeout=30"
            data = json.loads(urllib.request.urlopen(url, timeout=35).read())
            for upd in data.get("result", []):
                offset = upd["update_id"] + 1
                if "message" in upd:
                    if upd["message"].get("text", "") in ["/start","/signal"]:
                        show_market()
                if "callback_query" in upd:
                    cq = upd["callback_query"]
                    api("answerCallbackQuery", {"callback_query_id": cq["id"]})
                    d = cq["data"]
                    if d.startswith("m_"):
                        parts = d[2:].split("|")
                        user_choice["market"] = parts[0]
                        user_choice["market_name"] = parts[1]
                        show_time()
                    elif d.startswith("t_"):
                        user_choice["time"] = d[2:]
                        send_msg(f"{user_choice['market_name']} ka Chart dekh raha hon...")
                        time.sleep(2)
                        txt, btn = get_smart_signal()
                        send_msg(txt, btn)
                    elif d in ["next","back_market"]:
                        show_market()
            time.sleep(1)
        except Exception as e:
            print(e); time.sleep(5)

threading.Thread(target=run_bot, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
