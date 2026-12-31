import os
import asyncio
import time
from datetime import datetime, timezone, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
import requests
import pandas as pd
import ta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import websockets
from pocketoptionapi_async import AsyncPocketOptionClient

# إصلاح توافق مكتبة websockets مع بايثون الحديث
_orig_connect = websockets.connect
def _patched_connect(*args, **kwargs):
    if 'extra_headers' in kwargs:
        kwargs['additional_headers'] = kwargs.pop('extra_headers')
    return _orig_connect(*args, **kwargs)
websockets.connect = _patched_connect

# ================= 1. إعدادات الإيميل =================
SENDER_EMAIL = "aa0032bdula@gmail.com"
SENDER_PASSWORD = "Gtkp xwbk ptsy rwqg"
RECEIVER_EMAIL = "aa0032bdula@gmail.com"

# ================= 2. إعدادات تيليجرام =================
TELEGRAM_TOKEN = "9260031526:AAEVuG8cM595Xcm56-nRP_5oi9ahddpMVts"
TELEGRAM_CHAT_ID = "620712460"

# ================= 3. إعدادات Pocket Option =================
SESSION_ID = "6688ca4b89efbaa8ea7ceaff184e742b"
UID = 147490366
IS_DEMO = True

SSID = f'42["auth",{{"session":"{SESSION_ID}","isDemo":{1 if IS_DEMO else 0},"uid":{UID},"platform":1}}]'

TG_BASE = "https://api.telegram" + ".org/bot" + TELEGRAM_TOKEN
SMTP_HOST = "smtp.gmail" + ".com"

ASSETS = [
    "EURUSD_otc", "GBPUSD_otc", "USDJPY_otc", "USDCHF_otc", "AUDUSD_otc",
    "USDCAD_otc", "NZDUSD_otc", "EURGBP_otc", "EURJPY_otc", "GBPJPY_otc",
    "AUDJPY_otc", "CADJPY_otc", "CHFJPY_otc", "NZDJPY_otc", "EURAUD_otc",
    "EURCAD_otc", "EURCHF_otc", "EURNZD_otc", "GBPAUD_otc", "GBPCAD_otc",
    "GBPCHF_otc", "GBPNZD_otc", "AUDCAD_otc", "AUDCHF_otc", "AUDNZD_otc",
    "CADCHF_otc", "NZDCAD_otc", "NZDCHF_otc",
    "AEDCNY_otc", "USDVND_otc", "USDRUB_otc", "USDBRL_otc", "USDINR_otc",
    "USDIDR_otc", "USDMXN_otc", "USDPHP_otc", "USDPKR_otc", "USDSGD_otc",
    "USDTHB_otc", "USDTRY_otc", "USDZAR_otc", "USDEGP_otc", "SARCNY_otc",
    "QARCNY_otc", "OMRCNY_otc", "JODCNY_otc", "BHDCNY_otc", "LBPUSD_otc",
    "APPLE_otc", "AMAZON_otc", "ALIBABA_otc", "AMD_otc", "AMERICAN_EXPRESS_otc",
    "BOEING_otc", "CISCO_otc", "CITIGROUP_otc", "FACEBOOK_otc", "META_otc",
    "GOOGLE_otc", "INTEL_otc", "JOHNSON_otc", "JPMORGAN_otc", "MCDONALDS_otc",
    "MICROSOFT_otc", "NETFLIX_otc", "NVIDIA_otc", "PFIZER_otc", "TESLA_otc",
    "TWITTER_otc", "VISA_otc", "WALMART_otc", "EXXON_otc", "FEDEX_otc"
]

TIMEFRAMES = {
    "M5 (5 دقائق)": 300,
    "M10 (10 دقائق)": 600
}

def generate_chart_image(df, asset, tf_name, signal):
    plot_df = df.tail(50).reset_index(drop=True)
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 8), sharex=True, gridspec_kw={'height_ratios': [2, 1, 1]})
    fig.patch.set_facecolor('#131722')

    ax1.set_facecolor('#131722')
    ax1.plot(plot_df.index, plot_df['close'], color='#2962FF', linewidth=1.5)
    ax1.set_title(f"{asset} | {tf_name} | {signal}", color='white', fontsize=12, fontweight='bold')
    ax1.tick_params(colors='white')
    ax1.grid(True, color='#2A2E39', linestyle='--', linewidth=0.5)

    ax2.set_facecolor('#131722')
    ax2.plot(plot_df.index, plot_df['ADX'], color='white', linewidth=1.5, label='ADX (7)')
    ax2.axhline(40, color='#FF5252', linestyle='--', linewidth=1, label='Level 40')
    ax2.set_ylabel('ADX 7', color='white')
    ax2.tick_params(colors='white')
    ax2.legend(loc='upper left', facecolor='#1E222D', labelcolor='white', fontsize=8)
    ax2.grid(True, color='#2A2E39', linestyle='--', linewidth=0.5)

    ax3.set_facecolor('#131722')
    ax3.plot(plot_df.index, plot_df['CCI'], color='#00E676', linewidth=1.5, label='CCI (80)')
    ax3.axhline(100, color='#FFAB40', linestyle='--', linewidth=1)
    ax3.axhline(-100, color='#FFAB40', linestyle='--', linewidth=1)
    ax3.set_ylabel('CCI 80', color='white')
    ax3.tick_params(colors='white')
    ax3.legend(loc='upper left', facecolor='#1E222D', labelcolor='white', fontsize=8)
    ax3.grid(True, color='#2A2E39', linestyle='--', linewidth=0.5)

    plt.tight_layout()
    image_path = f"chart_{asset}_{int(time.time())}.png"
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
        else:
            print(f"❌ فشل تيليجرام: {res.text}")
    except Exception as e:
        print(f"❌ خطأ اتصال تيليجرام: {e}")

def send_telegram_photo(image_path, caption):
    try:
        with open(image_path, 'rb') as photo:
            payload = {"chat_id": TELEGRAM_CHAT_ID, "caption": caption, "parse_mode": "HTML"}
            files = {"photo": photo}
            res = requests.post(f"{TG_BASE}/sendPhoto", data=payload, files=files, timeout=15)
            if res.status_code == 200:
                print("✅ تم إرسال الصورة والتنبيه إلى تيليجرام")
            else:
                print(f"❌ فشل إرسال الصورة: {res.text}")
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

    df.columns = [c.lower() for c in df.columns]
    if 'max' in df.columns:
        df.rename(columns={'max': 'high', 'min': 'low'}, inplace=True)

    adx_ind = ta.trend.ADXIndicator(high=df['high'], low=df['low'], close=df['close'], window=7)
    df['ADX'] = adx_ind.adx()

    cci_ind = ta.trend.CCIIndicator(high=df['high'], low=df['low'], close=df['close'], window=80)
    df['CCI'] = cci_ind.cci()

    curr_adx = df['ADX'].iloc[-1]
    prev_adx = df['ADX'].iloc[-2]
    curr_cci = df['CCI'].iloc[-1]
    prev_cci = df['CCI'].iloc[-2]

    if curr_adx > 40:
        if curr_cci > 100 and (prev_cci <= 100 or prev_adx <= 40):
            return f"CALL (شراء) 🟢 | ADX: {curr_adx:.1f} | CCI: {curr_cci:.1f}", df

        if curr_cci < -100 and (prev_cci >= -100 or prev_adx <= 40):
            return f"PUT (بيع) 🔴 | ADX: {curr_adx:.1f} | CCI: {curr_cci:.1f}", df

    return None, df

async def main():
    print("⏳ جاري الاتصال بمنصة Pocket Option...")
    client = AsyncPocketOptionClient(ssid=SSID, is_demo=IS_DEMO, enable_logging=True)
    try:
        await client.connect()
        await asyncio.sleep(7)
    except Exception as e:
        print(f"⚠️ تفاصيل خطأ الاتصال: {e}")

    if not client.is_connected:
        err_msg = "❌ فشل الاتصال بمنصة Pocket Option! تأكد من تحديث SESSION_ID."
        print(err_msg)
        send_telegram_text(err_msg)
        return

    ksa_tz = timezone(timedelta(hours=3))
    start_time = datetime.now(ksa_tz).strftime("%I:%M:%S %p")

    start_msg = (
        f"🚀 <b>بدأت مراقبة السوق الآن - Pocket Option</b>\n\n"
        f"📊 <b>عدد الأصول:</b> {len(ASSETS)} زوج وشركة OTC\n"
        f"⏱ <b>الفريمات:</b> M5 (5 دقائق) و M10 (10 دقائق)\n"
        f"📈 <b>الاستراتيجية:</b> ADX(7) > 40 + CCI(80) ±100\n"
        f"🕒 <b>وقت البدء (السعودية):</b> {start_time}"
    )
    print("🚀 تم الاتصال بنجاح وبدأت المراقبة!")
    send_telegram_text(start_msg)
    send_email_alert("🚀 بدأت مراقبة Pocket Option الآن", start_msg.replace("<b>", "").replace("</b>", ""))

    sent_alerts = set()

    while True:
        for asset in ASSETS:
            for tf_name, tf_seconds in TIMEFRAMES.items():
                try:
                    df = await client.get_candles_dataframe(asset=asset, timeframe=tf_seconds, count=120)
                    if df is None or len(df) < 85:
                        continue

                    signal, df = check_strategy(df)
                    candle_time = str(df.index[-1]) if 'time' not in df.columns else str(df['time'].iloc[-1])
                    alert_id = f"{asset}_{tf_seconds}_{candle_time}"

                    if signal and alert_id not in sent_alerts:
                        img_path = generate_chart_image(df, asset, tf_name, signal)
                        now_ksa = datetime.now(ksa_tz).strftime("%I:%M:%S %p")
                        entry_price = df['close'].iloc[-1]

                        caption = (
                            f"🚨 <b>إشارة Pocket Option جديدة</b>\n\n"
                            f"📊 <b>الأصل:</b> {asset}\n"
                            f"⏱ <b>الفريم:</b> {tf_name}\n"
                            f"🎯 <b>الإشارة:</b> {signal}\n"
                            f"💰 <b>سعر الدخول:</b> {entry_price}\n"
                            f"🕒 <b>الوقت (السعودية):</b> {now_ksa}"
                        )
                        send_telegram_photo(img_path, caption)
                        send_email_alert(
                            f"إشارة: {asset} ({tf_name})",
                            caption.replace("<b>", "").replace("</b>", ""),
                            img_path
                        )

                        if os.path.exists(img_path):
                            os.remove(img_path)

                        sent_alerts.add(alert_id)

                    await asyncio.sleep(0.3)

                except Exception:
                    continue

        await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())
