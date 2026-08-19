# EK ALGO BOT - Complete Option Trading Algorithm

## Overview

EK ALGO BOT ek complete option trading algorithm hai jo DhanHQ broker ke through automatically trade karta hai. Isme saare advanced features hain jo professional traders ko chahiye.

## Features (सभी विशेषताएं)

### 1. **Individual Leg Stoploss & Target** ✅
- Har leg ke liye alag SL aur Target set kar sakte hain
- Fixed points (e.g., 2 points) ya percentage based
- Automatic calculation entry price se

### 2. **Individual Leg Trailing Stoploss** ✅
- Profit hone par SL automatically upar move hota hai
- Customizable trailing activation aur step size
- Maximum profit lock karne mein madad karta hai

### 3. **Square Off Individual Leg & All Legs** ✅
- Single leg ko individually square off kar sakte hain
- Pure position ko ek saath square off kar sakte hain
- Emergency exit ke liye useful

### 4. **MTM Stoploss & Target (Combined Premium)** ✅
- Pure position ka combined premium pe SL aur Target
- MTM (Mark to Market) percentage based
- Multi-leg strategies ke liye perfect

### 5. **MTM Trailing Stoploss** ✅
- Combined premium pe trailing SL
- Highest MTM se percentage calculate hota hai
- Profit protect karne ke liye

### 6. **Lock Profit, Trail Profit & Lock + Trail** ✅
- Partial profit book kar sakte hain
- Remaining position ko trail kar sakte hain
- Best of both worlds

### 7. **Entry by Premium** ✅
- Jab option premium specific level pe aaye tab entry
- Example: NIFTY CE jab 50 Rs. pe aaye tab buy
- Price-based entry trigger

### 8. **Move Stoploss to Cost** ✅
- Jab profit specific level pe ho, SL ko cost pe move kar do
- Risk-free trade ban jata hai
- Configurable trigger points

### 9. **Wait & Trade** ✅
- Specific time window mein hi trade karega
- Example: 9:20 AM se 3:00 PM tak
- Market hours control

### 10. **Re-Entry** ✅ **(Special Feature)**
- **SL hit ke baad buying price pe re-entry**
- **Jab price neeche se upar jaye tab automatic re-entry**
- Maximum 3 re-entries per trade (configurable)
- Do conditions:
  - Price cross above SL hit price
  - Time delay after SL hit

### 11. **Positional Trades** ✅
- Intraday ya positional dono support
- MARGIN ya CNC product type
- Carry forward positions

### 12. **Underlying Based Entries & Exits** ✅
- Nifty/BankNifty movement pe entry/exit
- Underlying points based triggers
- Index movement track karta hai

### 13. **Range Breakout** ✅
- configurable time period ka range calculate karta hai
- Breakout detection (bullish/bearish)
- Automatic entry on breakout

### 14. **Journey Tracking** ✅
- Har trade ka complete journey log
- Entry, SL hit, Target hit, Re-entry sab record hota hai
- JSON format mein save

## Installation

```bash
# Install dependencies
pip install dhanhq pandas

# Setup credentials
export DHAN_CLIENT_ID="your_client_id"
export DHAN_ACCESS_TOKEN="your_access_token"
```

## Configuration

```python
from ek_algo_bot import TradeConfig, EKAlgoBot

config = TradeConfig(
    # Basic Settings
    symbol="NIFTY",  # NIFTY, BANKNIFTY, FINNIFTY
    entry_mode="UNDERLYING_BASED",  # Entry strategy
    
    # Stoploss & Target (2 points each as requested)
    sl_points=2.0,
    target_points=2.0,
    
    # Trailing SL
    enable_trailing_sl=True,
    trailing_activation_points=1.0,
    trailing_step_points=0.5,
    
    # MTM Settings
    enable_mtm_sl=True,
    mtm_sl_percentage=10.0,
    enable_mtm_target=True,
    mtm_target_percentage=20.0,
    
    # Re-Entry (SL hit ke baad buying price pe)
    enable_reentry=True,
    reentry_on_sl_hit=True,
    reentry_condition="PRICE_CROSS_ABOVE",  # Jab price neeche se upar jaye
    max_reentries=3,
    
    # Wait & Trade
    entry_time_start="09:20",
    entry_time_end="15:00",
    
    # Risk Management
    max_positions=2,
    max_daily_loss=5000.0,
    
    # Move SL to Cost
    move_sl_to_cost=True,
    cost_move_trigger_points=1.0,
)

bot = EKAlgoBot(config)
bot.run()
```

## Entry Modes

### 1. UNDERLYING_BASED
```python
config.entry_mode = "UNDERLYING_BASED"
config.underlying_target_points = 50  # Nifty 50 points move pe entry
```

### 2. PREMIUM_BASED
```python
config.entry_mode = "PREMIUM_BASED"
config.premium_buy_price = 50.0  # Jab premium 50 Rs. ho tab entry
```

### 3. RANGE_BREAKOUT
```python
config.entry_mode = "RANGE_BREAKOUT"
config.range_lookback_minutes = 15  # 15 minute ka range
config.breakout_multiplier = 1.0
```

## Re-Entry Logic Detail

Jab Stoploss hit hota hai:

1. **SL Hit** → Leg close hoti hai at SL price
2. **Wait** → Bot wait karta hai
3. **Condition Check**:
   - `PRICE_CROSS_ABOVE`: Jab current price > SL hit price
   - `TIME_DELAY`: Configured seconds baad
4. **Re-Entry**: Same strike pe fresh entry at current market price
5. **New SL/Target**: Fresh calculations new entry price se
6. **Max Re-entries**: Configurable limit (default 3)

Example Flow:
```
Entry: 100 Rs.
SL: 98 Rs. (2 points)
Target: 102 Rs. (2 points)

→ Price girta hai 98 Rs. pe → SL HIT
→ Leg close at 98 Rs.

→ Price wapas upar jata hai 98.50 Rs. pe
→ Re-entry condition met (price > 98)
→ Fresh entry at 98.50 Rs.
→ New SL: 96.50 Rs., New Target: 100.50 Rs.
```

## Risk Management

```python
config.max_daily_loss = 5000.0  # 5000 Rs. daily loss limit
config.max_daily_trades = 10     # Max 10 trades per day
config.pause_after_loss = 1000.0 # 1000 Rs. loss ke baad 1 hour pause
config.max_positions = 2         # Max 2 concurrent positions
```

## Output & Logging

### Real-time Status
```
Status: PnL: ₹150.50 | Trades: 3 | Active: 1 | Underlying: 22450.75
```

### Trade Journal (JSON)
```json
{
  "date": "2025-01-15T10:30:00",
  "daily_pnl": 150.50,
  "daily_trades": 3,
  "closed_trades": [...],
  "active_positions": [...]
}
```

### Journey Log
Har position ka complete journey:
- LEG_ADDED
- SL_HIT / TARGET_HIT
- RE_ENTRY
- MTM_SIGNAL
- PROFIT_LOCKED

## Running the Bot

```bash
# Run with default config
python skills/dhanhq/examples/ek_algo_bot.py

# Or programmatically
python -c "from ek_algo_bot import main; main()"
```

## Important Notes

### DhanHQ Requirements:
1. **Static IP Whitelisting** - Order placement ke liye zaroori
2. **Data Plan** - Live market data ke liye active hona chahiye
3. **F&O Segment** - NSE_FNO segment enabled hona chahiye

### Safety Features:
- ✅ Confirmation before live orders
- ✅ Margin check before every order
- ✅ Lot size validation
- ✅ Daily loss limits
- ✅ Maximum positions limit
- ✅ Trading hours enforcement

### Supported Symbols:
- NIFTY (IDX_I, security_id: 13)
- BANKNIFTY (IDX_I, security_id: 25)
- FINNIFTY (IDX_I, security_id: 27)
- MIDCPNIFTY (IDX_I, security_id: 442)
- SENSEX (IDX_I, security_id: 51)

## Example Trade Flow

```
09:20 AM - Market opens, bot waits
09:25 AM - Nifty at 22400, underlying moves 50 points up
09:25 AM - Signal: BUY_CE
09:25 AM - Buy 22400 CE @ 100 Rs.
09:25 AM - SL: 98 Rs., Target: 102 Rs.

09:30 AM - Price: 99 Rs. (no action)
09:35 AM - Price: 97 Rs. → SL HIT!
09:35 AM - Square off at 97 Rs. (-3 Rs. loss)
09:35 AM - Waiting for re-entry...

09:40 AM - Price: 97.50 Rs. (crossed above 97)
09:40 AM - RE-ENTRY triggered!
09:40 AM - Buy 22400 CE @ 97.50 Rs.
09:40 AM - New SL: 95.50 Rs., New Target: 99.50 Rs.

10:00 AM - Price: 99.50 Rs. → TARGET HIT!
10:00 AM - Square off at 99.50 Rs. (+2 Rs. profit)
10:00 AM - Trade closed
```

## Customization

Aap easily customize kar sakte hain:

```python
# Aggressive trading
config.sl_points = 1.0
config.target_points = 3.0
config.enable_trailing_sl = True
config.max_reentries = 5

# Conservative trading
config.sl_points = 3.0
config.target_points = 3.0
config.mtm_sl_percentage = 15.0
config.max_positions = 1

# Scalping
config.sl_points = 0.5
config.target_points = 1.0
config.trailing_step_points = 0.25
config.enable_reentry = True
```

## Support & Documentation

- DhanHQ API Docs: https://dhanhq.co/docs/v2/
- GitHub: https://github.com/dhan-oss/DhanHQ-py
- PyPI: https://pypi.org/project/dhanhq/

---

**Disclaimer**: Trading involves risk. Use proper risk management. Test thoroughly in paper trading before live deployment.
