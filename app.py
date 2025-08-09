
import streamlit as st
import openai
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="CapIntel AI", layout="centered")
st.title("🤖 CapIntel AI — ИИ-аналитик по рынку")

ticker = st.text_input("Введите тикер (например, QQQ, AMD, NVDA):")
horizon = st.selectbox("Выберите временной горизонт:", ["Трейд (1-5 дней)", "Среднесрок (1-4 недели)", "Долгосрок (1-6 месяцев)"])
run_analysis = st.button("Проанализировать")

def get_fib_pivots(high, low, close):
    p = (high + low + close) / 3
    r1 = p + 0.382 * (high - low)
    r2 = p + 0.618 * (high - low)
    r3 = p + 1.000 * (high - low)
    s1 = p - 0.382 * (high - low)
    s2 = p - 0.618 * (high - low)
    s3 = p - 1.000 * (high - low)
    return p, r1, r2, r3, s1, s2, s3

def get_heikin_ashi(df):
    ha_df = pd.DataFrame(index=df.index)
    ha_df["Close"] = (df["Open"] + df["High"] + df["Low"] + df["Close"]) / 4
    ha_df["Open"] = (df["Open"].shift(1) + df["Close"].shift(1)) / 2
    ha_df["Open"].iloc[0] = (df["Open"].iloc[0] + df["Close"].iloc[0]) / 2
    return ha_df

def get_macd(df):
    exp1 = df["Close"].ewm(span=12, adjust=False).mean()
    exp2 = df["Close"].ewm(span=26, adjust=False).mean()
    macd_line = exp1 - exp2
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    histogram = macd_line - signal_line
    return histogram

def get_rsi(df, period=14):
    delta = df["Close"].diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

if run_analysis and ticker:
    with st.spinner("Загружаем данные и анализируем..."):

        try:
            data = yf.Ticker(ticker)

            if horizon == "Трейд (1-5 дней)":
                hist = data.history(period="7d", interval="1h")
            elif horizon == "Среднесрок (1-4 недели)":
                hist = data.history(period="1mo")
            else:
                hist = data.history(period="3mo")

            high = hist["High"].max()
            low = hist["Low"].min()
            close = hist["Close"][-1]
            current_price = round(data.history(period="1d")["Close"].iloc[-1], 2)

            pivot, r1, r2, r3, s1, s2, s3 = get_fib_pivots(high, low, close)
            ha_data = get_heikin_ashi(hist)
            macd_hist = get_macd(hist)
            rsi_series = get_rsi(hist)
        except:
            st.error("Не удалось получить данные по тикеру. Попробуйте другой.")
            st.stop()

        client = openai.OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

        prompt = f'''
Ты — профессиональный рыночный аналитик с многолетним опытом. Проанализируй тикер {ticker} на основе текущей цены {current_price} USD с горизонтом "{horizon}".

Внутренние уровни (не показывай клиенту):
- Pivot: {round(pivot, 2)}
- R1: {round(r1, 2)}, R2: {round(r2, 2)}, R3: {round(r3, 2)}
- S1: {round(s1, 2)}, S2: {round(s2, 2)}, S3: {round(s3, 2)}

Свечи Heikin Ashi: анализ последней свечи и последовательности (внутренне)
MACD-гистограмма: текущая фаза {round(macd_hist.iloc[-1], 2)}
RSI: текущее значение {round(rsi_series.iloc[-1], 2)}

Не упоминай расчёты, индикаторы, RSI, MACD, pivot. Говори как опытный трейдер:
- Что делать сейчас: BUY, SHORT, WAIT, CLOSE
- Уровень входа
- Цели (тейки) 1–2 шт
- Стоп-лосс
- Альтернативный агрессивный сценарий, если уместно

Пиши как человек с интуицией и опытом.
'''

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "Ты — CapIntel AI, инвестиционный советник, мыслящий как человек, но с рыночной интуицией."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1000
        )

        result = response.choices[0].message.content.strip()
        st.markdown(f"### 📉 {ticker.upper()} — текущая цена: **${current_price}**")
        st.markdown("### 🧠 Результат:")
        st.write(result)
