# 🚀 RACHI ALGO BOT - Advanced Option Trading System

## ✨ सभी Features (All Features)

### 1. **Individual Leg Stoploss & Target**
- हर leg के लिए अलग SL और Target
- Default: 2 points SL, 4 points Target

### 2. **Individual Leg Trailing Stoploss**
- Profit बढ़ने पर SL automatically update होता है
- Trailing SL points configurable

### 3. **Square Off Options**
- Individual leg square off
- All legs एक साथ square off

### 4. **MTM Stoploss & Target (Combined)**
- Combined premium का SL और Target
- MTM Trailing Stoploss

### 5. **Lock Profit & Trail Profit**
- Lock profit at specific level
- Trail profit after locking

### 6. **Entry by Premium**
- Premium देखकर entry ले सकते हैं

### 7. **Move Stoploss to Cost**
- Profit होने पर SL को cost पे move करें

### 8. **Wait & Trade**
- Specific time तक wait करके trade करें

### 9. **Re-Entry Logic** ⭐
- SL hit होने बाद buying price पर re-entry
- जब price neeche se upar jaye (PRICE_CROSS_ABOVE)
- Maximum 3 re-entries per trade (configurable)

### 10. **Positional Trades**
- Intraday aur Positional dono support

### 11. **Underlying Based Entries & Exits**
- Underlying price ke basis pe entry/exit

### 12. **Range Breakout**
- Range breakout strategy

### 13. **Journey Tracking**
- Pure trade ka journey track karein

### 14. **Specific Strike Entry** ⭐ NEW
- Exact strike select karein (e.g., 23500)
- ATM, OTM 1/2/3, ITM 1/2/3 options
- PE/CE toggle button
- Weekly, Next Weekly, Monthly expiry

### 15. **Multi-Target (T1, T2, T3)** ⭐ NEW
- 3 targets set kar sakte hain
- Partial exit at each target
- T1: 33%, T2: 33%, T3: 34% quantity

### 16. **Order Slicing** ⭐ NEW
- Equal lots mein order divide karein
- Single lot bhi buy kar sakte hain
- Example: 5 lots ko 5 equal slices mein

### 17. **WebSocket Real-time Monitoring** ⭐ NEW
- Live price updates
- Fast execution

### 18. **Telegram Alerts** ⭐ NEW
- Entry alerts
- Exit alerts
- SL hit alerts
- Target hit alerts
- Re-entry alerts

### 19. **Auto Scrip Master** ⭐ NEW
- All underlyings automatic load
- NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY
- SENSEX, NATURALGAS, NATURALGASMINI

### 20. **Desktop UI** ⭐ NEW
- One-click trading
- Easy configuration
- Error-free execution

---

## 📋 Supported Underlyings

| Underlying | Strike Interval | Exchange |
|------------|----------------|----------|
| NIFTY | 50 | NSE |
| BANKNIFTY | 100 | NSE |
| FINNIFTY | 50 | NSE |
| MIDCPNIFTY | 25 | NSE |
| SENSEX | 100 | BSE |
| NATURALGAS | 1 | MCX |
| NATURALGASMINI | 1 | MCX |

---

## 🛠️ Installation

### Step 1: Install Python Dependencies
```bash
pip install dhanhq websockets requests
```

### Step 2: Configure API Credentials
- Get Client ID and Access Token from Dhan
- Create Telegram Bot for alerts (optional)

### Step 3: Run the Bot

#### CLI Mode:
```bash
python rachi_algo_bot.py
```

#### Desktop UI Mode:
```bash
python rachi_algo_bot.py --ui
```

---

## 🎯 Configuration Example

```python
from rachi_algo_bot import *

# Create Leg Configuration
leg1 = LegConfig(
    leg_id="LEG1",
    entry_type=EntryType.ATM,          # ATM, OTM 1, OTM 2, etc.
    leg_type=LegType.CE,               # CE or PE
    underlying=Underlying.NIFTY,       # NIFTY, BANKNIFTY, etc.
    expiry_type=ExpiryType.WEEKLY,     # Weekly, Monthly
    lots=1,                            # Number of lots
    sl_points=2.0,                     # 2 points SL
    target_points=4.0,                 # 4 points Target
    
    # Trailing SL
    trailing_sl_enabled=True,
    trailing_sl_points=1.0,
    
    # Multi-Target
    multi_target_enabled=True,
    target_1=5.0,                      # T1: 5 points
    target_2=10.0,                     # T2: 10 points
    target_3=20.0,                     # T3: 20 points
    exit_qty_t1=33,                    # 33% at T1
    exit_qty_t2=33,                    # 33% at T2
    exit_qty_t3=34,                    # 34% at T3
    
    # Order Slicing
    order_slice_enabled=False,
    slice_count=1,                     # Can be 1 for single lot
    
    # Re-Entry
    reentry_enabled=True,
    reentry_condition=ReEntryCondition.PRICE_CROSS_ABOVE,
    max_reentries=3
)

# Specific Strike Example
leg2 = LegConfig(
    leg_id="LEG2",
    entry_type=EntryType.SPECIFIC_STRIKE,
    specific_strike=23500,             # Exact strike
    leg_type=LegType.PE,
    underlying=Underlying.BANKNIFTY,
    expiry_type=ExpiryType.WEEKLY,
    lots=1,
    sl_points=2.0,
    target_points=4.0
)

# Create Trade Configuration
config = TradeConfig(
    algo_name="RACHI_ALGO_PRO",
    legs=[leg1, leg2],
    
    # MTM Settings
    mtm_sl_enabled=True,
    mtm_sl_points=500.0,
    mtm_target_enabled=True,
    mtm_target_points=1000.0,
    
    # Move SL to Cost
    move_sl_to_cost_enabled=True,
    move_sl_at_profit=3.0,
    
    # Positional or Intraday
    is_positional=False
)
```

---

## 📱 Telegram Alert Setup

### Step 1: Create Telegram Bot
1. Open Telegram and search for @BotFather
2. Send `/newbot` command
3. Follow instructions to get Bot Token

### Step 2: Get Chat ID
1. Search for @userinfobot in Telegram
2. Start the bot and it will show your Chat ID

### Step 3: Configure in Code
```python
TELEGRAM_TOKEN = "YOUR_BOT_TOKEN"
TELEGRAM_CHAT_ID = "YOUR_CHAT_ID"

bot = RachiAlgoBot(
    client_id="YOUR_CLIENT_ID",
    access_token="YOUR_ACCESS_TOKEN",
    telegram_token=TELEGRAM_TOKEN,
    telegram_chat_id=TELEGRAM_CHAT_ID
)
```

---

## 🖥️ Desktop UI Features

### Main Screen Elements:
1. **API Credentials Section**
   - Client ID
   - Access Token
   - Telegram Token (optional)
   - Chat ID (optional)

2. **Trading Configuration**
   - Underlying selector (NIFTY, BANKNIFTY, etc.)
   - Expiry type (Weekly, Next Weekly, Monthly)
   - Leg Type (CE/PE toggle)
   - Entry Type (ATM, OTM 1-3, ITM 1-3, Specific Strike)
   - Specific Strike input box

3. **Order Settings**
   - Lots (1-100)
   - SL Points (0.5-50)
   - Target Points (1-100)
   - Multi-Target (T1, T2, T3)

4. **Action Buttons**
   - 🟢 START TRADING
   - 🔴 SQUARE OFF ALL
   - ⚫ EXIT

---

## 🔄 Re-Entry Logic Detail

### How it Works:
1. **SL Hit** → Position closes, P&L booked
2. **Wait** → Monitor price movement
3. **Condition Check** → Price crosses above SL hit price
4. **Re-Entry** → Fresh entry at current market price
5. **New SL/Target** → Calculated from new entry price
6. **Repeat** → Up to max_reentries times

### Example:
```
Entry: 100
SL: 98 (2 points)
Target: 104 (4 points)

Scenario:
- Price hits 98 → SL triggered, position closed
- Wait for price to cross above 98
- Price moves: 98 → 99 → 100
- At 100 (crossed above 98) → Re-Entry #1
- New SL: 98, New Target: 104
```

---

## ⚠️ Important Notes

### Strike Validation:
- NIFTY/FINNIFTY: Must be multiple of 50 (e.g., 23500, 23550)
- BANKNIFTY/SENSEX: Must be multiple of 100 (e.g., 45000, 45100)
- MIDCPNIFTY: Must be multiple of 25 (e.g., 12500, 12525)
- NATURALGAS/NATURALGASMINI: Any integer value (interval of 1)

### Algo Status:
- **Ready**: Can change settings
- **Trade Active**: Cannot change strike price
- **Paused**: Temporarily stopped
- **Stopped**: All positions squared off

### Re-Execute Type:
- Same strike always re-enters
- Strike price does not change with underlying movement

---

## 📊 Sample Telegram Alerts

### Entry Alert:
```
🟢 ENTRY ALERT - NIFTY
━━━━━━━━━━━━━━━━━━━━
Leg: CE
Strike: ATM
Expiry: Weekly
Entry Price: ₹125.50
Quantity: 1 Lots
Time: 09:15:30
━━━━━━━━━━━━━━━━━━━━
```

### SL Hit Alert:
```
🔴 STOPLOSS HIT - NIFTY
━━━━━━━━━━━━━━━━━━━━
Leg: CE
Strike: ATM
SL Price: ₹123.50
P&L: ₹-200.00
Re-Entry: Waiting for price crossover...
Time: 09:45:22
━━━━━━━━━━━━━━━━━━━━
```

### Target Alert:
```
🎯 TARGET 1 HIT - NIFTY
━━━━━━━━━━━━━━━━━━━━
Leg: CE
Strike: ATM
Target Price: ₹130.50
Partial P&L: ₹165.00
Remaining Qty: To be exited at next target
Time: 10:15:45
━━━━━━━━━━━━━━━━━━━━
```

### Re-Entry Alert:
```
🔄 RE-ENTRY #1 - NIFTY
━━━━━━━━━━━━━━━━━━━━
Leg: CE
Strike: ATM
New Entry Price: ₹125.00
Condition: Price Crossed Above SL Hit Price
Time: 10:30:15
━━━━━━━━━━━━━━━━━━━━
```

---

## 🚀 Quick Start Guide

### For Beginners:
1. Install Python 3.8+
2. Run: `pip install dhanhq websockets requests`
3. Get Dhan API credentials
4. Edit `rachi_algo_bot.py` with your credentials
5. Run: `python rachi_algo_bot.py --ui`
6. Click "START TRADING"

### For Advanced Users:
1. Customize `LegConfig` for complex strategies
2. Enable multi-target and order slicing
3. Set up Telegram alerts
4. Configure re-entry logic
5. Run in CLI mode for automation

---

## 📞 Support

For issues and queries:
- Check logs in `rachi_algo.log`
- Review code comments
- Test in paper trading first

---

## ⚡ One-Click Desktop Execution

Create a shortcut file `RACHI_ALGO_BOT.bat` (Windows):
```batch
@echo off
python C:\path\to\rachi_algo_bot.py --ui
pause
```

Or `RACHI_ALGO_BOT.sh` (Linux/Mac):
```bash
#!/bin/bash
python3 /path/to/rachi_algo_bot.py --ui
```

Double-click to open the trading interface!

---

## 🎓 Learning Resources

1. **Option Basics**: Understand CE/PE, ATM/OTM/ITM
2. **Risk Management**: Always use SL
3. **Backtesting**: Test strategies before live trading
4. **Paper Trading**: Practice without real money

---

## 📝 Disclaimer

- Trading involves financial risk
- Past performance doesn't guarantee future results
- Use at your own risk
- Author not responsible for any losses

---

**Made with ❤️ for Indian Traders**
**RACHI ALGO BOT - Your Smart Trading Partner**
