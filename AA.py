import os
import time
from datetime import datetime, timezone, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
import requests
import yfinance as yf
import pandas as pd
import ta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# ================= 1. إعدادات الإيميل =================
SENDER_EMAIL = "aa0032bdula@gmail.com"
SENDER_PASSWORD = "Gtkp xwbk ptsy rwqg"
RECEIVER_EMAIL = "aa0032bdula@gmail.com"

# ================= 2. إعدادات تيليجرام =================
TELEGRAM_TOKEN = "9260031526:AAEVuG8cM595Xcm56-nRP_5oi9ahddpMVts"
TELEGRAM_CHAT_ID = "620712460"

TG_BASE = "https://api.telegram" + ".org/bot" + TELEGRAM_TOKEN
SMTP_HOST = "smtp.gmail" + ".com"

# ================= 3. قائمة الأصول (فوركس، شركات أمريكية، ذهب، نفط، كريبتو) =================
ASSETS = {
    # أزواج الفوركس الرئيسية والثانوية
    "EURUSD=X": "EUR/USD", "GBPUSD=X": "GBP/USD", "USDJPY=X": "USD/JPY",
    "USDCHF=X": "USD/CHF", "AUDUSD=X": "AUD/USD", "USDCAD=X": "USD/CAD",
    "NZDUSD=X": "NZD/USD", "EURGBP=X": "EUR/GBP", "EURJPY=X": "EUR/JPY",
    "GBPJPY=X": "GBP/JPY", "AUDJPY=X": "AUD/JPY", "CADJPY=X": "CAD/JPY",
    "CHFJPY=X": "CHF/JPY", "EURAUD=X": "EUR/AUD", "EURCAD=X": "EUR/CAD",
    "GBPAUD=X": "GBP/AUD", "GBPCAD=X": "GBP/CAD", "AUDCAD=X": "AUD/CAD",
    # الشركات والأسهم العالمية
    "AAPL": "Apple", "MSFT": "Microsoft", "GOOGL": "Google", "AMZN": "Amazon",
    "TSLA": "Tesla", "META": "Meta (Facebook)", "NVDA": "Nvidia", "NFLX": "Netflix",
    "AMD": "AMD", "INTC": "Intel", "CSCO": "Cisco", "MCD": "McDonald's",
    "BA": "Boeing", "JPM": "JPMorgan", "V": "Visa", "WMT": "Walmart",
    # المعادن والعملات الرقمية (تعمل في عطلة نهاية الأسبوع أيضاً)
    "GC=F": "Gold (الذهب)", "CL=F": "Crude Oil (النفط)",
    "BTC-USD": "Bitcoin", "ETH-USD": "Ethereum"
}

# الفريمات المدعومة (5 دقائق و 15 دقيقة)
TIMEFRAMES = {
    "M5 (5 دقائق)": "5m",
    "M15 (15 دقيقة)": "15m"
}

# ================= دالة رسم صورة الشارت والمؤشرات =================
def generate_chart_image(df, display_name, tf_name, signal):
    plot_df = df.tail(50).reset_index(drop=True)
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 8), sharex=True, gridspec_kw={'height_ratios': [2, 1, 1]})
    fig.patch.set_facecolor('#131722')

    # 1. السعر
    ax1.set_facecolor('#131722')
    ax1.plot(plot_df.index, plot_df['Close'], color='#2962FF', linewidth=1.5)
    ax1.set_title(f"{display_name} | {tf_name} | {signal}", color='white', fontsize=12, fontweight='bold')
    ax1.tick_params(colors='white')
    ax1.grid(True, color='#2A2E39', linestyle='--', linewidth=0.5)

    # 2. ADX 7
    ax2.set_facecolor('#131722')
    ax2.plot(plot_df.index, plot_df['ADX'], color='white', linewidth=1.5, label='ADX (7)')
    ax2.axhline(40, color='#FF5252', linestyle='--', linewidth=1, label='Level 40')
    ax2.set_ylabel('ADX 7', color='white')
    ax2.tick_params(colors='white')
    ax2.legend(loc='upper left', facecolor='#1E222D', labelcolor='white', fontsize=8)
    ax2.grid(True, color='#2A2E39', linestyle='--', linewidth=0.5)

    # 3. CCI 80
    ax3.set_facecolor('#131722')
    ax3.plot(plot_df.index, plot_df['CCI'], color='#00E676', linewidth=1.5, label='CCI (80)')
    ax3.axhline(100, color='#FFAB40', linestyle='--', linewidth=1)
    ax3.axhline(-100, color='#FFAB40', linestyle='--', linewidth=1)
    ax3.set_ylabel('CCI 80', color='white')
    ax3.tick_params(colors='white')
    ax3.legend(loc='upper left', facecolor='#1E222D', labelcolor='white', fontsize=8)
    ax3.grid(True, color='#2A2E39', linestyle='--', linewidth=0.5)

    plt.tight_layout()
    safe_name = display_name.replace("/", "_").replace(" ", "_")
    image_path = f"chart_{safe_name}_{int(time.time())}.png"
    plt.savefig(image_path, dpi=120, facecolor=fig.get_facecolor())
    plt.close(fig)
    return image_path
def send_telegram_text(text):
    try:
        res = requests.post(
            f"{TG_BASE}/sendMessage",
            data={"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"},
            timeout=10
        )
        if res.status_code == 200:
            print("✅ تم إرسال رسالة تيليجرام")
    except Exception as e:
        print(f"❌ خطأ تيليجرام: {e}")

def send_telegram_photo(image_path, caption):
    try:
        with open(image_path, 'rb') as photo:
            payload = {"chat_id": TELEGRAM_CHAT_ID, "caption": caption, "parse_mode": "HTML"}
            files = {"photo": photo}
            res = requests.post(f"{TG_BASE}/sendPhoto", data=payload, files=files, timeout=15)
            if res.status_code == 200:
                print("✅ تم إرسال الصورة والتنبيه إلى تيليجرام")
    except Exception as e:
        print(f"❌ خطأ في تيليجرام: {e}")

def send_email_alert(subject, body, image_path=None):
    msg = MIMEMultipart()
    msg['From'] = SENDER_EMAIL
    msg['To'] = RECEIVER_EMAIL
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain', 'utf-8'))

    try:
        if image_path and os.path.exists(image_path):
            with open(image_path, 'rb') as f:
                img_data = f.read()
            image = MIMEImage(img_data, name=os.path.basename(image_path))
            msg.attach(image)

        server = smtplib.SMTP(SMTP_HOST, 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()
        print("✅ تم إرسال الإيميل بنجاح")
    except Exception as e:
        print(f"❌ خطأ في الإيميل: {e}")

def check_strategy(df):
    if df is None or len(df) < 85:
        return None, df

    adx_ind = ta.trend.ADXIndicator(high=df['High'], low=df['Low'], close=df['Close'], window=7)
    df['ADX'] = adx_ind.adx()

    cci_ind = ta.trend.CCIIndicator(high=df['High'], low=df['Low'], close=df['Close'], window=80)
    df['CCI'] = cci_ind.cci()

    # فحص آخر شمعة مغلقة (-2) والتي قبلها (-3) لضمان دقة الإشارة وعدم إعادة الرسم
    curr_adx = df['ADX'].iloc[-2]
    prev_adx = df['ADX'].iloc[-3]
    curr_cci = df['CCI'].iloc[-2]
    prev_cci = df['CCI'].iloc[-3]

    if curr_adx > 40:
        if curr_cci > 100 and (prev_cci <= 100 or prev_adx <= 40):
            return f"CALL (شراء) 🟢 | ADX: {curr_adx:.1f} | CCI: {curr_cci:.1f}", df

        if curr_cci < -100 and (prev_cci >= -100 or prev_adx <= 40):
            return f"PUT (بيع) 🔴 | ADX: {curr_adx:.1f} | CCI: {curr_cci:.1f}", df

    return None, df

def scan_market():
    ksa_tz = timezone(timedelta(hours=3))
    now_ksa = datetime.now(ksa_tz).strftime("%I:%M:%S %p")
    print(f"🚀 بدء جولة مسح السوق عبر GitHub الساعة {now_ksa}...")

    # إشعار بدء المراقبة (يُرسل عند التشغيل اليدوي أو في بداية كل ساعة)
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch" or datetime.now(ksa_tz).minute < 5:
        start_msg = (
            f"🚀 <b>بدأت جولة مراقبة السوق الآن (GitHub Scanner)</b>\n\n"
            f"📊 <b>عدد الأصول:</b> {len(ASSETS)} (فوركس، شركات، ذهب، نفط، كريبتو)\n"
            f"⏱ <b>الفريمات:</b> M5 (5 دقائق) و M15 (15 دقيقة)\n"
            f"📈 <b>الاستراتيجية:</b> ADX(7) > 40 + CCI(80) ±100\n"
            f"🕒 <b>الوقت (السعودية):</b> {now_ksa}"
        )
        send_telegram_text(start_msg)
        send_email_alert("🚀 بدأت جولة مراقبة السوق", start_msg.replace("<b>", "").replace("</b>", ""))

    signals_found = 0

    for ticker, display_name in ASSETS.items():
        for tf_name, tf_code in TIMEFRAMES.items():
            try:
                df = yf.download(tickers=ticker, period="5d", interval=tf_code, progress=False)
                if df is None or df.empty:
                    continue

                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)

                if len(df) < 85:
                    continue

                signal, df = check_strategy(df)
                if signal:
                    signals_found += 1
                    img_path = generate_chart_image(df, display_name, tf_name, signal)
                    alert_time = datetime.now(ksa_tz).strftime("%I:%M:%S %p")
                    entry_price = round(float(df['Close'].iloc[-1]), 5)

                    caption = (
                        f"🚨 <b>إشارة تداول جديدة</b>\n\n"
                        f"📊 <b>الأصل:</b> {display_name}\n"
                        f"⏱ <b>الفريم:</b> {tf_name}\n"
                        f"🎯 <b>الإشارة:</b> {signal}\n"
                        f"💰 <b>السعر الحالي:</b> {entry_price}\n"
                        f"🕒 <b>الوقت (السعودية):</b> {alert_time}"
                    )
                    send_telegram_photo(img_path, caption)
                    send_email_alert(
                        f"إشارة: {display_name} ({tf_name})",
                        caption.replace("<b>", "").replace("</b>", ""),
                        img_path
                    )

                    if os.path.exists(img_path):
                        os.remove(img_path)

            except Exception:
                continue

    print(f"✅ اكتملت جولة المسح بنجاح! عدد الإشارات المكتشفة: {signals_found}")

if __name__ == "__main__":
    scan_market()
