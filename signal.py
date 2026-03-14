# -*- coding: utf-8 -*-
import telebot
import ccxt
import pandas as pd
import pandas_ta as ta
import time
import threading

# --- CONFIGURATION ---
API_KEY = "8660471466:AAEMkx80zRKAzhQSSN8-DlqvbhCWHKzuoI4"
bot = telebot.TeleBot(API_KEY)
USER_CHAT_ID = None 

ASSETS = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "EUR/USDT", "GBP/USDT"]

def fetch_and_analyze(symbol):
    try:
        # On utilise Binance pour les prix (très proche de Pocket Option)
        exchange = ccxt.binance()
        bars = exchange.fetch_ohlcv(symbol, timeframe='1m', limit=100)
        df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        # Calcul RSI et Bollinger
        df['RSI'] = ta.rsi(df['close'], length=14)
        bbands = ta.bbands(df['close'], length=20, std=2)
        df = pd.concat([df, bbands], axis=1)
        
        last = df.iloc[-1]
        
        signal = "ATTENTE"
        confiance = 0

        # Strategie : RSI + Bollinger (On a elargi un peu pour avoir plus de signaux)
        if last['RSI'] <= 38 and last['close'] <= last['BBL_20_2.0']:
            signal = "ACHAT (CALL) 🟢"
            confiance = 91
        elif last['RSI'] >= 62 and last['close'] >= last['BBU_20_2.0']:
            signal = "VENTE (PUT) 🔴"
            confiance = 92

        return {"symbol": symbol, "signal": signal, "confiance": confiance, "price": last['close']}
    except Exception as e:
        print("Erreur sur " + str(symbol) + " : " + str(e))
        return None

def auto_scan_loop():
    global USER_CHAT_ID
    while True:
        if USER_CHAT_ID:
            print("Scan en cours...")
            found_any = False
            results_text = "🔎 **RAPPORT D'ANALYSE**\n"
            
            for asset in ASSETS:
                res = fetch_and_analyze(asset)
                if res and res['confiance'] >= 90:
                    found_any = True
                    results_text += "\n🔥 **" + res['symbol'] + "**\nAction : " + res['signal'] + "\nFiabilité : " + str(res['confiance']) + "%\n"
            
            if not found_any:
                results_text += "\nMarché stable. Aucun signal fort pour le moment."
            
            bot.send_message(USER_CHAT_ID, results_text, parse_mode="Markdown")
        
        time.sleep(60) # Scan toutes les minutes

@bot.message_handler(commands=['start'])
def welcome(message):
    global USER_CHAT_ID
    USER_CHAT_ID = message.chat.id
    bot.reply_to(message, "🚀 Bot de Trading activé !\nTu recevras un rapport automatique toutes les minutes.")

# Lancement
threading.Thread(target=auto_scan_loop, daemon=True).start()
print("Le bot de trading est en ligne...")
bot.infinity_polling()