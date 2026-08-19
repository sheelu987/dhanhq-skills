# EK ALGO BOT - Complete Feature Documentation

## 🎯 COMPLETE FEATURES LIST (Hindi + English)

### 1. **Individual Leg Stoploss & Target** ✅
- Har individual leg ke liye alag SL aur Target
- Default: 2 points SL, 2 points Target
- Configuration: `sl_points`, `target_points`

### 2. **Individual Leg Trailing Stoploss** ✅
- Profit hone par SL automatically upar move karta hai
- Configuration: `enable_trailing_sl`, `trailing_activation_points`, `trailing_step_points`

### 3. **Square Off Individual Leg & All Legs** ✅
- `square_off_leg()` - Single leg close karein
- `square_off_all_legs()` - Saari legs close karein
- Partial square off bhi supported (multi-target ke liye)

### 4. **MTM Stoploss & Target (Combined Premium)** ✅
- Combined premium pe SL aur Target
- Configuration: `enable_mtm_sl`, `mtm_sl_percentage`, `enable_mtm_target`, `mtm_target_percentage`

### 5. **MTM Trailing Stoploss** ✅
- Combined profit pe trailing SL
- Configuration: `mtm_trailing_enable`, `mtm_trailing_step`

### 6. **Lock Profit, Trail Profit & Lock + Trail** ✅
- `lock_profit()` function se profit lock karein
- `enable_lock_profit`, `lock_profit_percentage`
- `enable_trail_profit`, `lock_and_trail`

### 7. **Entry by Premium** ✅
- Jab premium specific level pe pahunche tab entry
- Configuration: `entry_mode = "PREMIUM_BASED"`, `premium_buy_price`

### 8. **Move Stoploss to Cost** ✅
- Jab profit ho jaye to SL cost pe move kar dein
- Configuration: `move_sl_to_cost`, `cost_move_trigger_points`

### 9. **Wait & Trade** ✅
- Specific time pe hi trade karein
- Configuration: `entry_time_start`, `entry_time_end`

### 10. **Re-Entry** ✅ ***(SPECIAL FEATURE)***
- **SL hit ke baad buying price pe re-entry jab price neeche se upar jaye**
- Configuration: 
  - `enable_reentry = True`
  - `reentry_on_sl_hit = True`
  - `reentry_condition = "PRICE_CROSS_ABOVE"`
  - `max_reentries = 3`
- Logic: SL hit → Position close → Wait for price to cross above SL hit price → Fresh entry at current market price → New SL/Target

### 11. **Positional Trades** ✅
- Carry forward positions overnight
- Configuration: `is_positional`, `positional_product = "MARGIN"` or "CNC"

### 12. **Underlying Based Entries & Exits** ✅
- Underlying index movement pe entry/exit
- Configuration: `entry_mode = "UNDERLYING_BASED"`, `underlying_sl_points`, `underlying_target_points`

### 13. **Range Breakout** ✅
- Range breakout strategy
- Configuration: `entry_mode = "RANGE_BREAKOUT"`, `range_lookback_minutes`, `breakout_multiplier`

### 14. **Journey Tracking** ✅
- Har trade ka complete journey log
- Entry, Exit, SL Hit, Target Hit, Partial Booking sab record hota hai

---

## 🆕 NEW FEATURES ADDED

### 15. **Specific Strike Entry** ✅ ***(NEW)***
- Exact strike select karein (e.g., NIFTY 23500 CE)
- Text box mein sirf strike value daalein (23500)
- PE/CE toggle button se leg type select karein
- Underlying aur Expiry select karein (Weekly, Monthly)
- Configuration:
  ```python
  specific_strike_enabled = True
  specific_strike_value = 23500  # Only numeric value
  leg_type = "CE"  # or "PE"
  expiry_type = "WEEKLY"  # WEEKLY, MONTHLY, NEXT_WEEKLY
  ```
- **Note:** Strike values must be exact intervals:
  - NIFTY/FINNIFTY: 50 intervals (23500, 23550, 23600)
  - BANKNIFTY/SENSEX/BANKEX: 100 intervals
  - MIDCPNIFTY: 25 intervals

### 16. **Multi-Target (T1, T2, T3) with Partial Exit** ✅ ***(NEW)***
- 3 alag-alag targets set karein
- Har target pe partial quantity book karein
- Configuration:
  ```python
  multi_target_enabled = True
  target_1_points = 5.0   # First target in points
  target_2_points = 10.0  # Second target in points
  target_3_points = 20.0  # Third target in points
  
  t1_qty_percent = 33.0  # 33% qty book at T1
  t2_qty_percent = 33.0  # 33% qty book at T2
  t3_qty_percent = 34.0  # 34% qty book at T3
  
  close_all_on_t1 = False  # Close all on T1?
  close_all_on_t2 = False  # Close all on T2?
  close_all_on_t3 = True   # Close all on T3?
  ```

### 17. **Order Slicing (Equal Lots)** ✅ ***(NEW)***
- Bade orders ko chhote slices mein divide karein
- Example: 5 lots trade karna hai to 5 separate orders of 1 lot each
- Configuration:
  ```python
  order_slice_enabled = True
  total_lots_to_trade = 5    # Total 5 lots
  lots_per_order = 1         # 1 lot per order
  slice_delay_seconds = 2    # 2 seconds delay between orders
  ```
- **Can also buy single lot:** Set `total_lots_to_trade = 1`

---

## 📋 COMPLETE CONFIGURATION EXAMPLE

```python
config = TradeConfig(
    # Basic Settings
    symbol="NIFTY",
    
    # Specific Strike Configuration
    specific_strike_enabled=True,
    specific_strike_value=23500,  # Exact strike
    leg_type="CE",                 # CE or PE
    expiry_type="WEEKLY",          # WEEKLY, MONTHLY
    
    # Order Slicing
    order_slice_enabled=True,
    total_lots_to_trade=5,        # Total 5 lots
    lots_per_order=1,             # 1 lot per slice
    slice_delay_seconds=2,
    
    # Multi-Target (T1, T2, T3)
    multi_target_enabled=True,
    target_1_points=5.0,
    target_2_points=10.0,
    target_3_points=20.0,
    t1_qty_percent=33.0,
    t2_qty_percent=33.0,
    t3_qty_percent=34.0,
    close_all_on_t3=True,
    
    # Stoploss & Target (2 points as requested)
    sl_points=2.0,
    target_points=2.0,
    
    # Trailing SL
    enable_trailing_sl=True,
    trailing_activation_points=1.0,
    trailing_step_points=0.5,
    
    # Re-Entry (SL hit ke baad buying price pe)
    enable_reentry=True,
    reentry_on_sl_hit=True,
    reentry_condition="PRICE_CROSS_ABOVE",
    max_reentries=3,
    
    # Entry Mode
    entry_mode="SPECIFIC_STRIKE",  # or UNDERLYING_BASED, RANGE_BREAKOUT
    
    # MTM
    enable_mtm_sl=True,
    mtm_sl_percentage=10.0,
    enable_mtm_target=True,
    mtm_target_percentage=20.0,
    
    # Risk Management
    max_daily_loss=5000.0,
    max_daily_trades=10,
)
```

---

## 🔧 USAGE EXAMPLE

```python
from ek_algo_bot import EKAlgoBot, TradeConfig

# Configuration banayein
config = TradeConfig(
    specific_strike_enabled=True,
    specific_strike_value=23500,
    leg_type="CE",
    multi_target_enabled=True,
    order_slice_enabled=True,
    total_lots_to_trade=1,  # Can be 1 for single lot
    sl_points=2.0,
    enable_reentry=True,
)

# Bot initialize karein
bot = EKAlgoBot(config=config)

# Start monitoring
bot.start_monitoring()

# Run once (for testing)
bot.run_once()

# Status check
status = bot.get_status()
print(status)

# Stop bot
bot.stop()
```

---

## 🎯 RE-ENTRY LOGIC DETAIL

**Scenario:** SL hit hone ke baad fir se entry leni hai jab price wapas upar jaye

1. **SL Hit Hota Hai:**
   - Position square off ho jati hai
   - `last_sl_hit_price` store ho jata hai

2. **Price Monitor Karta Hai:**
   - Bot wait karta hai ki price kab SL hit price se upar jaye

3. **Price Crosses Above:**
   - Jab price `last_sl_hit_price` se upar jaye
   - Fresh entry milti hai at current market price
   - Nayi SL aur Target calculate hoti hai
   - Maximum 3 re-entries allowed (configurable)

4. **Configuration:**
   ```python
   enable_reentry = True
   reentry_on_sl_hit = True
   reentry_condition = "PRICE_CROSS_ABOVE"  # Neeche se upar jaane pe
   max_reentries = 3
   ```

---

## ⚠️ IMPORTANT NOTES

1. **Specific Strike Values:**
   - NIFTY/FINNIFTY: 50 ke intervals (23500, 23550, 23600)
   - BANKNIFTY: 100 ke intervals (45000, 45100, 45200)
   - MIDCPNIFTY: 25 ke intervals
   - Galat strike daalne pe setting save nahi hogi

2. **Algo Status:**
   - **Ready Status:** Strike price change kar sakte hain
   - **Trade Active Status:** Strike price change nahi kar sakte
   - Save button click karna na bhulein

3. **RE-EXECUTE Re-Entry:**
   - Same strike hamesha re-enter hoga
   - Strike price change nahi hoga

4. **Single Lot Trading:**
   - Set `total_lots_to_trade = 1` for single lot
   - Order slicing disable bhi kar sakte hain

---

## 📊 FEATURES SUMMARY TABLE

| Feature | Status | Configuration |
|---------|--------|---------------|
| Individual Leg SL/Target | ✅ | `sl_points`, `target_points` |
| Individual Leg Trailing SL | ✅ | `enable_trailing_sl` |
| Square Off Individual/All | ✅ | `square_off_leg()`, `square_off_all_legs()` |
| MTM SL/Target | ✅ | `enable_mtm_sl`, `mtm_sl_percentage` |
| MTM Trailing | ✅ | `mtm_trailing_enable` |
| Lock/Trail Profit | ✅ | `enable_lock_profit`, `lock_and_trail` |
| Entry by Premium | ✅ | `entry_mode="PREMIUM_BASED"` |
| Move SL to Cost | ✅ | `move_sl_to_cost` |
| Wait & Trade | ✅ | `entry_time_start`, `entry_time_end` |
| **Re-Entry (SL Hit → Buy Above)** | ✅ | `enable_reentry`, `PRICE_CROSS_ABOVE` |
| Positional Trades | ✅ | `is_positional` |
| Underlying Based Entry/Exit | ✅ | `entry_mode="UNDERLYING_BASED"` |
| Range Breakout | ✅ | `entry_mode="RANGE_BREAKOUT"` |
| Journey Tracking | ✅ | `journey_log` |
| **Specific Strike Entry** | ✅ | `specific_strike_enabled` |
| **Multi-Target (T1,T2,T3)** | ✅ | `multi_target_enabled` |
| **Order Slicing** | ✅ | `order_slice_enabled` |

---

**EK ALGO BOT - Complete Option Trading Solution for DhanHQ Broker** 🚀
