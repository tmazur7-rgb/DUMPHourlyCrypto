import os
import time
import requests
import pandas as pd

# === НАСТРОЙКИ ИЗ ПЕРЕМЕННЫХ ОКРУЖЕНИЯ ===
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
CMC_API_KEY = os.environ.get("CMC_API_KEY")


def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown",
    }
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f"Ошибка Telegram: {e}")


def fetch_cmc_data():
    url = "https://pro-api.coinmarketcap.com/v1/cryptocurrency/listings/latest"
    headers = {"Accepts": "application/json", "X-CMC_PRO_API_KEY": CMC_API_KEY}
    # Берем ТОП-500, как вы и хотели изначально
    params = {"start": "1", "limit": "500", "convert": "USD"}
    try:
        res = requests.get(url, headers=headers, params=params, timeout=15)
        if res.status_code == 200:
            data = res.json()["data"]
            return pd.DataFrame(
                [
                    {
                        "rank": c["cmc_rank"],
                        "name": c["name"],
                        "symbol": c["symbol"],
                        "price": c["quote"]["USD"]["price"],
                        "change": c["quote"]["USD"]["percent_change_1h"],
                    }
                    for c in data
                ]
            )
        else:
            print(f"Ошибка CMC API. Статус: {res.status_code}")
            return pd.DataFrame()
    except Exception as e:
        print(f"Ошибка при запросе к CMC: {e}")
        return pd.DataFrame()


def run_unified_monitor():
    print("Фоновый воркер успешно запущен...")
    while True:
        current_time = time.strftime("%H:%M:%S")
        print(f"[{current_time}] Сбор данных из CoinMarketCap...")

        combined_df = fetch_cmc_data()

        if not combined_df.empty:
            # Фильтр падения от 5% до 30% за 1 час
            dropped = combined_df[
                (combined_df["change"] <= -5.0) & (combined_df["change"] >= -30.0)
            ].sort_values(by="change")

            if not dropped.empty:
                print(f"[{current_time}] Найдено монет: {len(dropped)}")

                msg = "📉 *Отчет по падениям (1ч, 5-30%):*\n\n"
                # Чтобы не спамить длинным текстом в ТГ, берем топ-15 самых упавших
                for _, row in dropped.head(15).iterrows():
                    msg += f"#{row['rank']} *{row['name']}* ({row['symbol']}) | *{row['change']:.2f}%* | ${row['price']:.4f}\n"

                send_telegram_message(msg)
            else:
                print(f"[{current_time}] Резких падений не обнаружено.")

        # Ожидание 15 минут (900 секунд)
        time.sleep(900)


if __name__ == "__main__":
    try:
        run_unified_monitor()
    except KeyboardInterrupt:
        print("Мониторинг остановлен.")
