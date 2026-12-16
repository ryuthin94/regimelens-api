from functools import lru_cache
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf

app = FastAPI(title="RegimeLens yfinance API")

# อนุญาตให้หน้าเว็บจาก GitHub Pages เรียกใช้งานข้ามโดเมน (CORS) ได้
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@lru_cache(maxsize=256)
def fetch_annual_returns(symbol: str):
    t = yf.Ticker(symbol)
    # ดึงราคาปิดปรับฐาน (รวมปันผลและแตกพาร์) ตั้งแต่ปลายปี 2007 ถึงต้นปี 2025
    hist = t.history(start="2007-12-01", end="2025-01-05", auto_adjust=True)
    if hist.empty:
        return None

    # คำนวณผลตอบแทนรายปี (Calendar-Year Returns)
    yearly = hist["Close"].resample("YE").last().pct_change().dropna() * 100
    returns_by_year = {
        int(dt.year): round(float(val), 2)
        for dt, val in yearly.items()
        if 2008 <= dt.year <= 2024
    }

    info = {}
    try:
        info = t.info or {}
    except Exception:
        info = {}

    qtype = "ETF" if str(info.get("quoteType", "")).upper() == "ETF" else "Stock"
    return {
        "ticker": symbol,
        "name": info.get("shortName") or info.get("longName") or symbol,
        "type": qtype,
        "sector": info.get("sector") or info.get("category") or "US Market (yfinance)",
        "returnsByYear": returns_by_year,
    }


@app.get("/api/returns/{ticker}")
def get_returns(ticker: str):
    sym = ticker.strip().upper()
    data = fetch_annual_returns(sym)
    if not data or not data["returnsByYear"]:
        raise HTTPException(status_code=404, detail=f"ไม่พบข้อมูลของ {sym} ในตลาดสหรัฐฯ")
    return data
