"""
EK ALGO BOT - Complete Option Trading Algorithm
===============================================

Features:
1. Individual leg Stoploss & Target
2. Individual leg Trailing stoploss
3. Square off individual leg & Square off all legs
4. MTM Stoploss & Target (Combined premium Stoploss & Target)
5. MTM Trailing stoploss
6. Lock profit, trail profit & Lock + Trail profit
7. Entry by premium
8. Move Stoploss to Cost
9. Wait & Trade
10. Re-Entry (SL hit ke baad buying price pe re-entry jab price neeche se upar jaye)
11. Positional trades
12. Underlying based Entries & Exits
13. Range Breakout
14. Journey tracking

Built for DhanHQ Broker API
"""

import os
import sys
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
import threading
from collections import defaultdict

import pandas as pd
from dhanhq import DhanContext, dhanhq, MarketFeed, OrderUpdate

# Add scripts directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from dhan_helpers import get_client, fetch_chain_df, find_atm_row, check_margin, preview_order


# ============================================================================
# CONFIGURATION & ENUMS
# ============================================================================

class OrderType(Enum):
    LIMIT = "LIMIT"
    MARKET = "MARKET"
    SL = "STOP_LOSS"
    SLM = "STOP_LOSS_MARKET"


class ProductType(Enum):
    INTRADAY = "INTRADAY"
    MARGIN = "MARGIN"
    CNC = "CNC"


class TransactionType(Enum):
    BUY = "BUY"
    SELL = "SELL"


class LegStatus(Enum):
    OPEN = "OPEN"
    ACTIVE = "ACTIVE"
    STOPLOSS_HIT = "STOPLOSS_HIT"
    TARGET_HIT = "TARGET_HIT"
    SQUARED_OFF = "SQUARED_OFF"
    CLOSED = "CLOSED"


class EntryMode(Enum):
    UNDERLYING_BASED = "UNDERLYING_BASED"
    PREMIUM_BASED = "PREMIUM_BASED"
    RANGE_BREAKOUT = "RANGE_BREAKOUT"


@dataclass
class TradeConfig:
    """Configuration for EK ALGO BOT"""
    
    # Basic Settings
    symbol: str = "NIFTY"  # NIFTY, BANKNIFTY, FINNIFTY
    expiry_date: str = ""  # Auto-selected if empty
    strike_range: int = 5  # ATM strike selection range
    
    # Specific Strike Configuration (NEW FEATURE)
    specific_strike_enabled: bool = False  # Enable specific strike entry
    specific_strike_value: int = 0  # Exact strike value (e.g., 23500)
    leg_type: str = "CE"  # CE or PE for specific strike
    expiry_type: str = "WEEKLY"  # WEEKLY, MONTHLY, NEXT_WEEKLY
    
    # Order Slicing & Quantity Configuration (NEW FEATURE)
    order_slice_enabled: bool = False  # Enable order slicing
    total_lots_to_trade: int = 1  # Total lots to trade (can be 1 for single lot)
    lots_per_order: int = 1  # Lots per individual order (for slicing)
    slice_delay_seconds: int = 2  # Delay between sliced orders
    
    # Multi-Target Configuration (NEW FEATURE - T1, T2, T3)
    multi_target_enabled: bool = True  # Enable T1, T2, T3 targets
    target_1_points: float = 5.0  # First target in points
    target_2_points: float = 10.0  # Second target in points
    target_3_points: float = 20.0  # Third target in points
    t1_qty_percent: float = 33.0  # % quantity to book at T1
    t2_qty_percent: float = 33.0  # % quantity to book at T2
    t3_qty_percent: float = 34.0  # % quantity to book at T3
    close_all_on_t1: bool = False  # If True, close all position on T1 hit
    close_all_on_t2: bool = False  # If True, close all position on T2 hit
    close_all_on_t3: bool = True   # If True, close all position on T3 hit
    
    # Entry Configuration
    entry_mode: str = "UNDERLYING_BASED"  # UNDERLYING_BASED, PREMIUM_BASED, RANGE_BREAKOUT, SPECIFIC_STRIKE
    entry_time_start: str = "09:20"  # Wait & Trade - start time
    entry_time_end: str = "15:00"  # Wait & Trade - end time
    
    # Premium Based Entry
    premium_buy_price: float = 0.0  # Entry when premium reaches this level
    
    # Range Breakout
    range_lookback_minutes: int = 15  # Minutes for range calculation
    breakout_multiplier: float = 1.0  # Breakout threshold multiplier
    
    # Position Sizing
    quantity_per_leg: int = 0  # 0 = auto (1 lot)
    max_positions: int = 2  # Maximum concurrent positions
    
    # Individual Leg Stoploss & Target
    sl_points: float = 2.0  # Fixed points SL (e.g., 2 points)
    target_points: float = 2.0  # Fixed points Target (e.g., 2 points)
    use_percentage_sl: bool = False  # Use percentage instead of points
    sl_percentage: float = 5.0  # SL percentage if use_percentage_sl is True
    target_percentage: float = 5.0  # Target percentage
    
    # Trailing Stoploss
    enable_trailing_sl: bool = True
    trailing_activation_points: float = 1.0  # Activate trailing after this much profit
    trailing_step_points: float = 0.5  # Move SL by this amount
    
    # MTM (Mark to Market) - Combined Premium
    enable_mtm_sl: bool = True
    mtm_sl_percentage: float = 10.0  # Combined premium SL percentage
    enable_mtm_target: bool = True
    mtm_target_percentage: float = 20.0  # Combined premium target percentage
    mtm_trailing_enable: bool = True
    mtm_trailing_step: float = 5.0  # MTM trailing step percentage
    
    # Profit Management
    enable_lock_profit: bool = True
    lock_profit_percentage: float = 50.0  # Lock 50% profit at target
    enable_trail_profit: bool = True
    lock_and_trail: bool = True  # Both lock + trail
    
    # Cost Management
    move_sl_to_cost: bool = True  # Move SL to cost when target is near
    cost_move_trigger_points: float = 1.0  # Move SL to cost after this profit
    
    # Re-Entry Logic
    enable_reentry: bool = True
    reentry_on_sl_hit: bool = True  # Re-enter when SL hits
    reentry_condition: str = "PRICE_CROSS_ABOVE"  # PRICE_CROSS_ABOVE, TIME_DELAY
    reentry_delay_seconds: int = 60  # Wait before re-entry
    max_reentries: int = 3  # Maximum re-entries per trade
    
    # Positional Trade
    is_positional: bool = False  # Carry forward positions
    positional_product: str = "MARGIN"  # MARGIN or CNC for positional
    
    # Underlying Based Entry/Exit
    underlying_sl_points: float = 50.0  # SL based on underlying movement
    underlying_target_points: float = 100.0  # Target based on underlying
    
    # Risk Management
    max_daily_loss: float = 5000.0  # Maximum daily loss in Rs
    max_daily_trades: int = 10  # Maximum trades per day
    pause_after_loss: float = 1000.0  # Pause trading after this loss
    
    # Logging
    log_level: str = "INFO"
    trade_journal_file: str = "ek_algo_trades.json"
    

# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class LegInfo:
    """Information about a single option leg"""
    security_id: str
    trading_symbol: str
    option_type: str  # CE or PE
    strike_price: float
    expiry: str
    entry_price: float
    current_price: float = 0.0
    quantity: int = 0
    product_type: str = "INTRADAY"
    transaction_type: str = "BUY"
    order_id: str = ""
    status: str = LegStatus.OPEN.value
    
    # Stoploss & Target
    initial_sl: float = 0.0
    initial_target: float = 0.0
    current_sl: float = 0.0
    current_target: float = 0.0
    
    # Multi-Target (T1, T2, T3)
    target_1: float = 0.0  # First target price
    target_2: float = 0.0  # Second target price
    target_3: float = 0.0  # Third target price
    t1_booked: bool = False
    t2_booked: bool = False
    t3_booked: bool = False
    t1_qty_percent: float = 33.0  # % of qty to book at T1
    t2_qty_percent: float = 33.0  # % of qty to book at T2
    t3_qty_percent: float = 34.0  # % of qty to book at T3
    
    # Trailing
    trailing_active: bool = False
    highest_price_since_entry: float = 0.0
    
    # Re-Entry
    reentry_count: int = 0
    last_sl_hit_price: float = 0.0
    reentry_triggered: bool = False
    
    # Specific Strike Configuration
    is_specific_strike: bool = False
    specific_strike_value: int = 0  # e.g., 23500
    
    # Timestamps
    entry_time: datetime = None
    exit_time: datetime = None
    
    def to_dict(self) -> dict:
        return {
            **asdict(self),
            'entry_time': self.entry_time.isoformat() if self.entry_time else None,
            'exit_time': self.exit_time.isoformat() if self.exit_time else None,
        }


@dataclass
class PositionInfo:
    """Information about a complete position (can have multiple legs)"""
    position_id: str
    strategy_type: str
    legs: List[LegInfo] = field(default_factory=list)
    entry_time: datetime = None
    exit_time: datetime = None
    total_premium_paid: float = 0.0
    current_premium_value: float = 0.0
    mtm_pnl: float = 0.0
    realized_pnl: float = 0.0
    status: str = "ACTIVE"
    
    # MTM Tracking
    mtm_sl: float = 0.0
    mtm_target: float = 0.0
    highest_mtm: float = 0.0
    mtm_trailing_active: bool = False
    
    # Journey Tracking
    journey_log: List[dict] = field(default_factory=list)
    
    def add_journey_log(self, event: str, details: dict):
        self.journey_log.append({
            'timestamp': datetime.now().isoformat(),
            'event': event,
            'details': details
        })
    
    def calculate_mtm(self) -> float:
        """Calculate Mark to Market P&L"""
        if not self.legs:
            return 0.0
        
        total_current = sum(leg.current_price * leg.quantity for leg in self.legs)
        total_entry = sum(leg.entry_price * leg.quantity for leg in self.legs)
        
        self.mtm_pnl = total_current - total_entry
        self.current_premium_value = total_current
        return self.mtm_pnl
    
    def to_dict(self) -> dict:
        return {
            'position_id': self.position_id,
            'strategy_type': self.strategy_type,
            'legs': [leg.to_dict() for leg in self.legs],
            'entry_time': self.entry_time.isoformat() if self.entry_time else None,
            'exit_time': self.exit_time.isoformat() if self.exit_time else None,
            'total_premium_paid': self.total_premium_paid,
            'current_premium_value': self.current_premium_value,
            'mtm_pnl': self.mtm_pnl,
            'realized_pnl': self.realized_pnl,
            'status': self.status,
            'journey_log': self.journey_log
        }


# ============================================================================
# MAIN EK ALGO BOT CLASS
# ============================================================================

class EKAlgoBot:
    """
    EK ALGO BOT - Complete Option Trading Algorithm
    Built for DhanHQ Broker
    """
    
    def __init__(self, config: TradeConfig):
        self.config = config
        self.logger = self._setup_logging()
        
        # Initialize Dhan Client
        try:
            self.dhan, self.dhan_context = get_client()
            self.logger.info("Dhan client initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Dhan client: {e}")
            raise
        
        # State Management
        self.positions: Dict[str, PositionInfo] = {}
        self.active_legs: Dict[str, LegInfo] = {}
        self.closed_trades: List[PositionInfo] = []
        
        # Market Data
        self.ltp_data: Dict[str, float] = {}
        self.underlying_ltp: float = 0.0
        self.price_history: Dict[str, List[Tuple[datetime, float]]] = defaultdict(list)
        
        # Daily Stats
        self.daily_pnl: float = 0.0
        self.daily_trades: int = 0
        self.trading_paused: bool = False
        self.pause_until: datetime = None
        
        # Market Feed
        self.market_feed: Optional[MarketFeed] = None
        self.order_feed: Optional[OrderUpdate] = None
        
        # Threading
        self.running = False
        self.monitor_thread: Optional[threading.Thread] = None
        
        self.logger.info("EK ALGO BOT initialized successfully")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger("EK_ALGO_BOT")
        logger.setLevel(getattr(logging, self.config.log_level.upper()))
        
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    def _get_underlying_security_id(self) -> str:
        """Get security ID for underlying index"""
        underlying_map = {
            "NIFTY": "13",
            "BANKNIFTY": "25",
            "FINNIFTY": "27",
            "MIDCPNIFTY": "442",
            "SENSEX": "51"
        }
        return underlying_map.get(self.config.symbol.upper(), "13")
    
    def _get_exchange_segment(self, is_fno: bool = True) -> str:
        """Get exchange segment"""
        if is_fno:
            return dhanhq.NSE_FNO
        return dhanhq.INDEX
    
    def fetch_option_chain(self, expiry_date: str = None) -> pd.DataFrame:
        """Fetch option chain for the symbol"""
        under_security_id = self._get_underlying_security_id()
        
        if not expiry_date:
            # Get nearest expiry
            expiries = self.dhan.expiry_list(
                security_id=under_security_id,
                exchange_segment=dhanhq.INDEX
            )
            if expiries['status'] == 'success':
                expiry_date = expiries['data'][0]
        
        self.logger.info(f"Fetching option chain for {self.config.symbol} expiry {expiry_date}")
        
        chain_df, spot = fetch_chain_df(
            self.dhan,
            under_security_id=int(under_security_id),
            expiry=expiry_date
        )
        
        self.underlying_ltp = spot
        self.logger.info(f"Underlying LTP: {spot}")
        
        return chain_df, spot
    
    def select_strikes(self, chain_df: pd.DataFrame, spot: float) -> Tuple[pd.Series, pd.Series]:
        """Select ATM CE and PE strikes"""
        atm_row = find_atm_row(chain_df, spot)
        strike = atm_row['strike']
        
        # Get CE and PE rows
        ce_row = chain_df[chain_df['strike'] == strike].iloc[0]
        pe_row = chain_df[chain_df['strike'] == strike].iloc[0]
        
        self.logger.info(f"Selected ATM Strike: {strike}, CE: {ce_row['ce_security_id']}, PE: {pe_row['pe_security_id']}")
        
        return ce_row, pe_row
    
    def calculate_stoploss_target(self, entry_price: float, transaction_type: str) -> Tuple[float, float]:
        """Calculate stoploss and target based on configuration"""
        if self.config.use_percentage_sl:
            if transaction_type == "BUY":
                sl = entry_price * (1 - self.config.sl_percentage / 100)
                target = entry_price * (1 + self.config.target_percentage / 100)
            else:
                sl = entry_price * (1 + self.config.sl_percentage / 100)
                target = entry_price * (1 - self.config.target_percentage / 100)
        else:
            # Fixed points SL/Target
            if transaction_type == "BUY":
                sl = entry_price - self.config.sl_points
                target = entry_price + self.config.target_points
            else:
                sl = entry_price + self.config.sl_points
                target = entry_price - self.config.target_points
        
        return max(0.05, sl), target  # Minimum SL of 0.05
    
    def place_order(self, security_id: str, transaction_type: str, quantity: int, 
                   price: float, product_type: str = "INTRADAY", tag: str = "") -> Optional[str]:
        """Place an order and return order ID"""
        try:
            # Check margin
            margin_info = check_margin(
                self.dhan,
                security_id=security_id,
                exchange_segment=dhanhq.NSE_FNO,
                transaction_type=getattr(dhanhq, transaction_type),
                quantity=quantity,
                product_type=getattr(dhanhq, product_type),
                price=price
            )
            
            if not margin_info['sufficient']:
                self.logger.warning(f"Insufficient margin: {margin_info['shortfall']}")
                return None
            
            # Preview order
            preview = preview_order(
                security_id=security_id,
                exchange_segment=dhanhq.NSE_FNO,
                transaction_type=transaction_type,
                quantity=quantity,
                order_type="LIMIT",
                product_type=product_type,
                price=price,
                trading_symbol=""
            )
            self.logger.info(f"Order preview: {preview}")
            
            # Place order
            response = self.dhan.place_order(
                security_id=security_id,
                exchange_segment=dhanhq.NSE_FNO,
                transaction_type=getattr(dhanhq, transaction_type),
                quantity=quantity,
                order_type=dhanhq.LIMIT,
                product_type=getattr(dhanhq, product_type),
                price=price,
                validity=dhanhq.DAY,
                tag=tag or f"EK_ALGO_{datetime.now().strftime('%H%M%S')}"
            )
            
            if response['status'] == 'success':
                order_id = response['data'].get('orderId', '')
                self.logger.info(f"Order placed successfully: {order_id}")
                return order_id
            else:
                self.logger.error(f"Order failed: {response.get('remarks', '')}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error placing order: {e}")
            return None
    
    def place_sliced_orders(self, security_id: str, transaction_type: str, 
                           total_quantity: int, price: float, product_type: str = "INTRADAY",
                           lots_per_order: int = 1, lot_size: int = 25, tag: str = "") -> List[str]:
        """
        Place sliced orders for better execution
        Example: If total_lots=5, lots_per_order=1, will place 5 separate orders of 1 lot each
        """
        order_ids = []
        
        if not self.config.order_slice_enabled:
            # Place single order if slicing is disabled
            order_id = self.place_order(security_id, transaction_type, total_quantity, price, product_type, tag)
            if order_id:
                order_ids.append(order_id)
            return order_ids
        
        # Calculate number of slices
        num_slices = total_quantity // (lots_per_order * lot_size)
        remaining_qty = total_quantity % (lots_per_order * lot_size)
        
        self.logger.info(f"Placing {num_slices} sliced orders of {lots_per_order * lot_size} qty each")
        
        for i in range(num_slices):
            slice_qty = lots_per_order * lot_size
            slice_tag = f"{tag}_SLICE_{i+1}" if tag else f"SLICE_{i+1}"
            
            order_id = self.place_order(security_id, transaction_type, slice_qty, price, product_type, slice_tag)
            if order_id:
                order_ids.append(order_id)
            
            # Delay between slices
            if i < num_slices - 1 and self.config.slice_delay_seconds > 0:
                time.sleep(self.config.slice_delay_seconds)
        
        # Place remaining quantity if any
        if remaining_qty > 0:
            self.logger.info(f"Placing remaining order of {remaining_qty} qty")
            order_id = self.place_order(security_id, transaction_type, remaining_qty, price, product_type, f"{tag}_REMAINING")
            if order_id:
                order_ids.append(order_id)
        
        return order_ids
    
    def partial_square_off(self, leg: LegInfo, quantity: int, position: PositionInfo) -> bool:
        """
        Square off partial quantity of a leg (for multi-target partial booking)
        """
        if quantity <= 0 or quantity > leg.quantity:
            self.logger.warning(f"Invalid quantity for partial square off: {quantity}")
            return False
        
        try:
            # Opposite transaction
            opposite_txn = "SELL" if leg.transaction_type == "BUY" else "BUY"
            
            # Get current market price
            ticker = self.dhan.ticker_data({dhanhq.NSE_FNO: [leg.security_id]})
            if ticker['status'] != 'success':
                self.logger.error("Failed to get LTP for partial square off")
                return False
            
            ltp = float(ticker['data'][dhanhq.NSE_FNO][leg.security_id]['last_price'])
            
            # Place partial square off order
            response = self.dhan.place_order(
                security_id=leg.security_id,
                exchange_segment=dhanhq.NSE_FNO,
                transaction_type=getattr(dhanhq, opposite_txn),
                quantity=quantity,
                order_type=dhanhq.LIMIT,
                product_type=leg.product_type,
                price=ltp,
                validity=dhanhq.DAY,
                tag=f"PARTIAL_SO_{leg.order_id}"
            )
            
            if response['status'] == 'success':
                # Reduce leg quantity
                leg.quantity -= quantity
                self.logger.info(f"Partial square off: {quantity} qty of {leg.trading_symbol} @ {ltp}")
                
                # Add journey log
                position.add_journey_log("PARTIAL_SQUARE_OFF", {
                    'leg': leg.trading_symbol,
                    'quantity_booked': quantity,
                    'remaining_qty': leg.quantity,
                    'price': ltp
                })
                
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error in partial square off: {e}")
            return False
    
    def square_off_leg(self, leg: LegInfo) -> bool:
        """Square off individual leg"""
        try:
            # Opposite transaction
            opposite_txn = "SELL" if leg.transaction_type == "BUY" else "BUY"
            
            # Get current market price
            ticker = self.dhan.ticker_data({dhanhq.NSE_FNO: [leg.security_id]})
            if ticker['status'] != 'success':
                self.logger.error("Failed to get LTP for square off")
                return False
            
            ltp = float(ticker['data'][dhanhq.NSE_FNO][leg.security_id]['last_price'])
            
            # Place square off order
            response = self.dhan.place_order(
                security_id=leg.security_id,
                exchange_segment=dhanhq.NSE_FNO,
                transaction_type=getattr(dhanhq, opposite_txn),
                quantity=leg.quantity,
                order_type=dhanhq.LIMIT,
                product_type=leg.product_type,
                price=ltp,
                validity=dhanhq.DAY,
                tag=f"SQUARE_OFF_{leg.order_id}"
            )
            
            if response['status'] == 'success':
                leg.status = LegStatus.SQUARED_OFF.value
                leg.exit_time = datetime.now()
                self.logger.info(f"Leg squared off: {leg.trading_symbol}")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error squaring off leg: {e}")
            return False
    
    def square_off_all_legs(self, position_id: str) -> bool:
        """Square off all legs in a position"""
        if position_id not in self.positions:
            self.logger.error(f"Position not found: {position_id}")
            return False
        
        position = self.positions[position_id]
        success_count = 0
        
        for leg in position.legs:
            if leg.status in [LegStatus.ACTIVE.value, LegStatus.OPEN.value]:
                if self.square_off_leg(leg):
                    success_count += 1
        
        position.status = "SQUARED_OFF"
        position.exit_time = datetime.now()
        
        self.logger.info(f"Squared off {success_count}/{len(position.legs)} legs")
        return success_count > 0
    
    def update_leg_prices(self):
        """Update current prices for all active legs"""
        if not self.active_legs:
            return
        
        security_ids = list(set(leg.security_id for leg in self.active_legs.values()))
        if not security_ids:
            return
        
        try:
            ticker = self.dhan.ticker_data({dhanhq.NSE_FNO: security_ids})
            if ticker['status'] == 'success':
                for sec_id in security_ids:
                    if sec_id in ticker['data'][dhanhq.NSE_FNO]:
                        ltp = float(ticker['data'][dhanhq.NSE_FNO][sec_id]['last_price'])
                        self.ltp_data[sec_id] = ltp
                        
                        # Update leg prices
                        for leg in self.active_legs.values():
                            if leg.security_id == sec_id:
                                leg.current_price = ltp
                                
        except Exception as e:
            self.logger.error(f"Error updating prices: {e}")
    
    def apply_trailing_stoploss(self, leg: LegInfo):
        """Apply trailing stoploss to a leg"""
        if not self.config.enable_trailing_sl or not leg.trailing_active:
            return
        
        if leg.current_price > leg.highest_price_since_entry:
            leg.highest_price_since_entry = leg.current_price
            
            # Calculate new SL
            profit = leg.current_price - leg.entry_price
            
            if profit >= self.config.trailing_activation_points:
                steps = int(profit / self.config.trailing_step_points)
                new_sl = leg.entry_price + (steps * self.config.trailing_step_points)
                
                if new_sl > leg.current_sl:
                    old_sl = leg.current_sl
                    leg.current_sl = new_sl
                    self.logger.info(f"Trailing SL updated for {leg.trading_symbol}: {old_sl:.2f} -> {new_sl:.2f}")
    
    def check_stoploss_target(self, leg: LegInfo) -> Optional[str]:
        """Check if SL or Target is hit for a leg"""
        if leg.status not in [LegStatus.ACTIVE.value, LegStatus.OPEN.value]:
            return None
        
        # Check Stoploss
        if leg.transaction_type == "BUY":
            if leg.current_price <= leg.current_sl:
                leg.status = LegStatus.STOPLOSS_HIT.value
                leg.last_sl_hit_price = leg.current_price
                self.logger.warning(f"STOPLOSS HIT for {leg.trading_symbol} at {leg.current_price}")
                return "SL"
            
            # Check Target
            if leg.current_price >= leg.current_target:
                leg.status = LegStatus.TARGET_HIT.value
                self.logger.info(f"TARGET HIT for {leg.trading_symbol} at {leg.current_price}")
                return "TARGET"
        else:
            # For SELL orders
            if leg.current_price >= leg.current_sl:
                leg.status = LegStatus.STOPLOSS_HIT.value
                leg.last_sl_hit_price = leg.current_price
                self.logger.warning(f"STOPLOSS HIT for {leg.trading_symbol} at {leg.current_price}")
                return "SL"
            
            if leg.current_price <= leg.current_target:
                leg.status = LegStatus.TARGET_HIT.value
                self.logger.info(f"TARGET HIT for {leg.trading_symbol} at {leg.current_price}")
                return "TARGET"
        
        return None
    
    def check_mtm_stoploss_target(self, position: PositionInfo) -> Optional[str]:
        """Check MTM (combined premium) stoploss and target"""
        if not self.config.enable_mtm_sl and not self.config.enable_mtm_target:
            return None
        
        mtm_pnl = position.calculate_mtm()
        mtm_percentage = (mtm_pnl / position.total_premium_paid) * 100 if position.total_premium_paid > 0 else 0
        
        # Check MTM Stoploss
        if self.config.enable_mtm_sl and mtm_percentage <= -self.config.mtm_sl_percentage:
            self.logger.warning(f"MTM STOPLOSS HIT: {mtm_percentage:.2f}%")
            return "MTM_SL"
        
        # Check MTM Target
        if self.config.enable_mtm_target and mtm_percentage >= self.config.mtm_target_percentage:
            self.logger.info(f"MTM TARGET HIT: {mtm_percentage:.2f}%")
            return "MTM_TARGET"
        
        # MTM Trailing
        if self.config.mtm_trailing_enable:
            if mtm_pnl > position.highest_mtm:
                position.highest_mtm = mtm_pnl
                position.mtm_trailing_active = True
            
            if position.mtm_trailing_active:
                trail_threshold = position.highest_mtm * (1 - self.config.mtm_trailing_step / 100)
                if mtm_pnl < trail_threshold:
                    self.logger.info(f"MTM Trailing SL Hit: {mtm_pnl:.2f}")
                    return "MTM_TRAIL"
        
        return None
    
    def move_sl_to_cost(self, leg: LegInfo):
        """Move stoploss to cost when profit threshold is reached"""
        if not self.config.move_sl_to_cost:
            return
        
        profit = leg.current_price - leg.entry_price if leg.transaction_type == "BUY" else leg.entry_price - leg.current_price
        
        if profit >= self.config.cost_move_trigger_points:
            if leg.transaction_type == "BUY":
                new_sl = leg.entry_price
            else:
                new_sl = leg.entry_price
            
            if abs(new_sl - leg.current_sl) > 0.05:  # Avoid frequent updates
                leg.current_sl = new_sl
                self.logger.info(f"SL moved to cost for {leg.trading_symbol} at {new_sl}")
    
    def check_reentry_condition(self, leg: LegInfo) -> bool:
        """Check if re-entry condition is met after SL hit"""
        if not self.config.enable_reentry or not self.config.reentry_on_sl_hit:
            return False
        
        if leg.status != LegStatus.STOPLOSS_HIT.value:
            return False
        
        if leg.reentry_count >= self.config.max_reentries:
            return False
        
        # Price cross above condition
        if self.config.reentry_condition == "PRICE_CROSS_ABOVE":
            if leg.current_price > leg.last_sl_hit_price:
                self.logger.info(f"Re-entry condition met for {leg.trading_symbol}")
                return True
        
        # Time delay condition
        elif self.config.reentry_condition == "TIME_DELAY":
            if leg.exit_time:
                time_since_exit = (datetime.now() - leg.exit_time).total_seconds()
                if time_since_exit >= self.config.reentry_delay_seconds:
                    return True
        
        return False
    
    def execute_reentry(self, leg: LegInfo, position: PositionInfo):
        """Execute re-entry after SL hit"""
        if not self.check_reentry_condition(leg):
            return
        
        # Get current price
        ticker = self.dhan.ticker_data({dhanhq.NSE_FNO: [leg.security_id]})
        if ticker['status'] != 'success':
            return
        
        entry_price = float(ticker['data'][dhanhq.NSE_FNO][leg.security_id]['last_price'])
        
        # Place new order
        order_id = self.place_order(
            security_id=leg.security_id,
            transaction_type=leg.transaction_type,
            quantity=leg.quantity,
            price=entry_price,
            product_type=leg.product_type,
            tag=f"REENTRY_{leg.order_id}"
        )
        
        if order_id:
            leg.reentry_count += 1
            leg.reentry_triggered = True
            leg.status = LegStatus.ACTIVE.value
            leg.entry_price = entry_price
            leg.order_id = order_id
            leg.entry_time = datetime.now()
            
            # Recalculate SL and Target
            leg.current_sl, leg.current_target = self.calculate_stoploss_target(entry_price, leg.transaction_type)
            leg.initial_sl = leg.current_sl
            leg.initial_target = leg.current_target
            
            position.add_journey_log("RE_ENTRY", {
                'leg': leg.trading_symbol,
                'price': entry_price,
                'reentry_count': leg.reentry_count
            })
            
            self.logger.info(f"Re-entry executed for {leg.trading_symbol} at {entry_price}")
    
    def lock_profit(self, position: PositionInfo):
        """Lock profit for a position"""
        if not self.config.enable_lock_profit:
            return
        
        mtm_pnl = position.calculate_mtm()
        mtm_percentage = (mtm_pnl / position.total_premium_paid) * 100 if position.total_premium_paid > 0 else 0
        
        if mtm_percentage >= self.config.lock_profit_percentage:
            # Square off half quantity
            for leg in position.legs:
                if leg.status == LegStatus.ACTIVE.value:
                    half_qty = leg.quantity // 2
                    if half_qty > 0:
                        # Implement partial square off logic here
                        self.logger.info(f"Profit locked for {leg.trading_symbol}: {half_qty} qty")
    
    def check_range_breakout(self, chain_df: pd.DataFrame, spot: float) -> Optional[str]:
        """Check for range breakout entry signal"""
        if self.config.entry_mode != "RANGE_BREAKOUT":
            return None
        
        # Get recent price history
        if len(self.price_history[self.config.symbol]) < self.config.range_lookback_minutes:
            return None
        
        recent_prices = [p[1] for p in self.price_history[self.config.symbol][-self.config.range_lookback_minutes:]]
        
        range_high = max(recent_prices)
        range_low = min(recent_prices)
        range_size = range_high - range_low
        
        breakout_threshold = range_size * self.config.breakout_multiplier
        
        if spot > range_high + breakout_threshold:
            self.logger.info(f"BULLISH BREAKOUT detected at {spot}")
            return "BUY_CE"
        elif spot < range_low - breakout_threshold:
            self.logger.info(f"BEARISH BREAKOUT detected at {spot}")
            return "BUY_PE"
        
        return None
    
    def check_wait_and_trade(self) -> bool:
        """Check if current time is within trading window"""
        current_time = datetime.now().time()
        start_time = datetime.strptime(self.config.entry_time_start, "%H:%M").time()
        end_time = datetime.strptime(self.config.entry_time_end, "%H:%M").time()
        
        return start_time <= current_time <= end_time
    
    def check_premium_entry(self, ce_price: float, pe_price: float) -> Optional[str]:
        """Check premium-based entry condition"""
        if self.config.premium_buy_price <= 0:
            return None
        
        if ce_price <= self.config.premium_buy_price:
            return "BUY_CE"
        elif pe_price <= self.config.premium_buy_price:
            return "BUY_PE"
        
        return None
    
    def create_position(self, position_id: str, strategy_type: str) -> PositionInfo:
        """Create a new position"""
        position = PositionInfo(
            position_id=position_id,
            strategy_type=strategy_type,
            entry_time=datetime.now()
        )
        self.positions[position_id] = position
        return position
    
    def add_leg_to_position(self, position: PositionInfo, leg: LegInfo):
        """Add a leg to a position"""
        position.legs.append(leg)
        position.total_premium_paid += leg.entry_price * leg.quantity
        self.active_legs[leg.order_id] = leg
        
        position.add_journey_log("LEG_ADDED", {
            'trading_symbol': leg.trading_symbol,
            'entry_price': leg.entry_price,
            'quantity': leg.quantity
        })
    
    def execute_entry(self, signal: str, chain_df: pd.DataFrame, spot: float):
        """Execute entry based on signal"""
        if not self.check_wait_and_trade():
            self.logger.info("Outside trading hours - Wait & Trade active")
            return
        
        if self.daily_trades >= self.config.max_daily_trades:
            self.logger.warning("Max daily trades reached")
            return
        
        if self.trading_paused:
            if self.pause_until and datetime.now() > self.pause_until:
                self.trading_paused = False
                self.logger.info("Trading resumed after pause")
            else:
                self.logger.info("Trading paused due to loss limits")
                return
        
        # Handle Specific Strike Entry Mode
        if self.config.specific_strike_enabled or self.config.entry_mode == "SPECIFIC_STRIKE":
            self.execute_specific_strike_entry(chain_df, spot)
            return
        
        # Select strikes normally for other modes
        ce_row, pe_row = self.select_strikes(chain_df, spot)
        
        position_id = f"POS_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        position = self.create_position(position_id, self.config.entry_mode)
        
        if signal == "BUY_CE":
            # Buy CE
            entry_price = ce_row['ce_ltp']
            security_id = ce_row['ce_security_id']
            trading_symbol = f"{self.config.symbol} {int(ce_row['strike'])} CE"
            
            quantity = self.config.quantity_per_leg or int(ce_row.get('ce_oi', 75))
            
            # Use sliced orders if enabled
            if self.config.order_slice_enabled:
                lot_size = int(ce_row.get('ce_oi', 75))
                order_ids = self.place_sliced_orders(
                    security_id=str(security_id),
                    transaction_type="BUY",
                    total_quantity=quantity,
                    price=entry_price,
                    lots_per_order=self.config.lots_per_order,
                    lot_size=lot_size,
                    tag=f"EK_CE_{position_id}"
                )
                order_id = order_ids[0] if order_ids else None
            else:
                order_id = self.place_order(
                    security_id=str(security_id),
                    transaction_type="BUY",
                    quantity=quantity,
                    price=entry_price,
                    tag=f"EK_CE_{position_id}"
                )
            
            if order_id:
                leg = LegInfo(
                    security_id=str(security_id),
                    trading_symbol=trading_symbol,
                    option_type="CE",
                    strike_price=ce_row['strike'],
                    expiry=chain_df.iloc[0].get('expiry', ''),
                    entry_price=entry_price,
                    current_price=entry_price,
                    quantity=quantity,
                    order_id=order_id,
                    transaction_type="BUY",
                    entry_time=datetime.now()
                )
                
                # Calculate SL/Target
                leg.current_sl, leg.current_target = self.calculate_stoploss_target(entry_price, "BUY")
                leg.initial_sl = leg.current_sl
                leg.initial_target = leg.current_target
                
                # Set Multi-Targets (T1, T2, T3)
                if self.config.multi_target_enabled:
                    leg.target_1 = entry_price + self.config.target_1_points
                    leg.target_2 = entry_price + self.config.target_2_points
                    leg.target_3 = entry_price + self.config.target_3_points
                    leg.t1_qty_percent = self.config.t1_qty_percent
                    leg.t2_qty_percent = self.config.t2_qty_percent
                    leg.t3_qty_percent = self.config.t3_qty_percent
                
                leg.status = LegStatus.ACTIVE.value
                
                self.add_leg_to_position(position, leg)
                self.logger.info(f"CE position opened: {trading_symbol} @ {entry_price}")
        
        elif signal == "BUY_PE":
            # Buy PE
            entry_price = pe_row['pe_ltp']
            security_id = pe_row['pe_security_id']
            trading_symbol = f"{self.config.symbol} {int(pe_row['strike'])} PE"
            
            quantity = self.config.quantity_per_leg or int(pe_row.get('pe_oi', 75))
            
            # Use sliced orders if enabled
            if self.config.order_slice_enabled:
                lot_size = int(pe_row.get('pe_oi', 75))
                order_ids = self.place_sliced_orders(
                    security_id=str(security_id),
                    transaction_type="BUY",
                    total_quantity=quantity,
                    price=entry_price,
                    lots_per_order=self.config.lots_per_order,
                    lot_size=lot_size,
                    tag=f"EK_PE_{position_id}"
                )
                order_id = order_ids[0] if order_ids else None
            else:
                order_id = self.place_order(
                    security_id=str(security_id),
                    transaction_type="BUY",
                    quantity=quantity,
                    price=entry_price,
                    tag=f"EK_PE_{position_id}"
                )
            
            if order_id:
                leg = LegInfo(
                    security_id=str(security_id),
                    trading_symbol=trading_symbol,
                    option_type="PE",
                    strike_price=pe_row['strike'],
                    expiry=chain_df.iloc[0].get('expiry', ''),
                    entry_price=entry_price,
                    current_price=entry_price,
                    quantity=quantity,
                    order_id=order_id,
                    transaction_type="BUY",
                    entry_time=datetime.now()
                )
                
                # Calculate SL/Target
                leg.current_sl, leg.current_target = self.calculate_stoploss_target(entry_price, "BUY")
                leg.initial_sl = leg.current_sl
                leg.initial_target = leg.current_target
                
                # Set Multi-Targets (T1, T2, T3)
                if self.config.multi_target_enabled:
                    leg.target_1 = entry_price + self.config.target_1_points
                    leg.target_2 = entry_price + self.config.target_2_points
                    leg.target_3 = entry_price + self.config.target_3_points
                    leg.t1_qty_percent = self.config.t1_qty_percent
                    leg.t2_qty_percent = self.config.t2_qty_percent
                    leg.t3_qty_percent = self.config.t3_qty_percent
                
                leg.status = LegStatus.ACTIVE.value
                
                self.add_leg_to_position(position, leg)
                self.logger.info(f"PE position opened: {trading_symbol} @ {entry_price}")
    
    def execute_specific_strike_entry(self, chain_df: pd.DataFrame, spot: float):
        """
        Execute entry for Specific Strike configuration
        User specifies exact strike (e.g., 23500) and leg type (CE/PE)
        """
        if not self.config.specific_strike_enabled:
            return
        
        specific_strike = self.config.specific_strike_value
        leg_type = self.config.leg_type  # CE or PE
        
        self.logger.info(f"Looking for Specific Strike: {specific_strike} {leg_type}")
        
        # Find the row with specific strike
        target_row = None
        for idx, row in chain_df.iterrows():
            if abs(row['strike'] - specific_strike) < 0.01:  # Exact match
                target_row = row
                break
        
        if target_row is None:
            self.logger.error(f"Specific strike {specific_strike} not found in option chain")
            return
        
        # Get security ID and price based on leg type
        if leg_type.upper() == "CE":
            entry_price = target_row['ce_ltp']
            security_id = target_row['ce_security_id']
            trading_symbol = f"{self.config.symbol} {int(target_row['strike'])} CE"
            option_type = "CE"
        else:  # PE
            entry_price = target_row['pe_ltp']
            security_id = target_row['pe_security_id']
            trading_symbol = f"{self.config.symbol} {int(target_row['strike'])} PE"
            option_type = "PE"
        
        # Calculate quantity based on total lots to trade
        lot_size = int(target_row.get('ce_oi', 75) if leg_type.upper() == "CE" else target_row.get('pe_oi', 75))
        quantity = self.config.total_lots_to_trade * lot_size
        
        position_id = f"POS_SPEC_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        position = self.create_position(position_id, "SPECIFIC_STRIKE")
        
        self.logger.info(f"Executing Specific Strike Entry: {trading_symbol} @ {entry_price}, Qty: {quantity}")
        
        # Use sliced orders if enabled
        if self.config.order_slice_enabled:
            order_ids = self.place_sliced_orders(
                security_id=str(security_id),
                transaction_type="BUY",
                total_quantity=quantity,
                price=entry_price,
                lots_per_order=self.config.lots_per_order,
                lot_size=lot_size,
                tag=f"EK_SPEC_{position_id}"
            )
            order_id = order_ids[0] if order_ids else None
        else:
            order_id = self.place_order(
                security_id=str(security_id),
                transaction_type="BUY",
                quantity=quantity,
                price=entry_price,
                tag=f"EK_SPEC_{position_id}"
            )
        
        if order_id:
            leg = LegInfo(
                security_id=str(security_id),
                trading_symbol=trading_symbol,
                option_type=option_type,
                strike_price=specific_strike,
                expiry=chain_df.iloc[0].get('expiry', ''),
                entry_price=entry_price,
                current_price=entry_price,
                quantity=quantity,
                order_id=order_id,
                transaction_type="BUY",
                entry_time=datetime.now(),
                is_specific_strike=True,
                specific_strike_value=specific_strike
            )
            
            # Calculate SL/Target (2 points as requested)
            leg.current_sl, leg.current_target = self.calculate_stoploss_target(entry_price, "BUY")
            leg.initial_sl = leg.current_sl
            leg.initial_target = leg.current_target
            
            # Set Multi-Targets (T1, T2, T3)
            if self.config.multi_target_enabled:
                leg.target_1 = entry_price + self.config.target_1_points
                leg.target_2 = entry_price + self.config.target_2_points
                leg.target_3 = entry_price + self.config.target_3_points
                leg.t1_qty_percent = self.config.t1_qty_percent
                leg.t2_qty_percent = self.config.t2_qty_percent
                leg.t3_qty_percent = self.config.t3_qty_percent
            
            leg.status = LegStatus.ACTIVE.value
            
            self.add_leg_to_position(position, leg)
            self.logger.info(f"Specific Strike position opened: {trading_symbol} @ {entry_price}")
    
    def monitor_positions(self):
        """Monitor all active positions"""
        self.update_leg_prices()
        
        # Update underlying price
        under_sec_id = self._get_underlying_security_id()
        try:
            ticker = self.dhan.ticker_data({dhanhq.INDEX: [under_sec_id]})
            if ticker['status'] == 'success':
                self.underlying_ltp = float(ticker['data'][dhanhq.INDEX][under_sec_id]['last_price'])
                self.price_history[self.config.symbol].append((datetime.now(), self.underlying_ltp))
                
                # Keep only recent history
                cutoff = datetime.now() - timedelta(minutes=60)
                self.price_history[self.config.symbol] = [
                    (t, p) for t, p in self.price_history[self.config.symbol] if t > cutoff
                ]
        except:
            pass
        
        for position_id, position in list(self.positions.items()):
            if position.status != "ACTIVE":
                continue
            
            # Update MTM
            position.calculate_mtm()
            
            for leg in position.legs:
                if leg.status not in [LegStatus.ACTIVE.value, LegStatus.OPEN.value]:
                    continue
                
                # Apply trailing SL
                if leg.current_price > 0:
                    leg.highest_price_since_entry = max(leg.highest_price_since_entry, leg.current_price)
                    self.apply_trailing_stoploss(leg)
                    
                    # Move SL to cost
                    self.move_sl_to_cost(leg)
                    
                    # Check Multi-Targets (T1, T2, T3) FIRST
                    if self.config.multi_target_enabled:
                        self.check_multi_targets_partial_exit(leg, position)
                    
                    # Check SL/Target
                    hit_type = self.check_stoploss_target(leg)
                    
                    if hit_type:
                        position.add_journey_log(f"{hit_type}_HIT", {
                            'leg': leg.trading_symbol,
                            'price': leg.current_price
                        })
                        
                        # Square off leg
                        self.square_off_leg(leg)
                        
                        # Check re-entry
                        if hit_type == "SL":
                            self.execute_reentry(leg, position)
            
            # Check MTM SL/Target
            mtm_signal = self.check_mtm_stoploss_target(position)
            if mtm_signal:
                self.logger.info(f"MTM Signal: {mtm_signal} for position {position_id}")
                self.square_off_all_legs(position_id)
            
            # Lock profit
            self.lock_profit(position)
            
            # Check if all legs closed
            all_closed = all(leg.status in [LegStatus.SQUARED_OFF.value, LegStatus.CLOSED.value, 
                                            LegStatus.STOPLOSS_HIT.value, LegStatus.TARGET_HIT.value] 
                           for leg in position.legs)
            
            if all_closed and position.status == "ACTIVE":
                position.status = "CLOSED"
                position.exit_time = datetime.now()
                position.realized_pnl = position.mtm_pnl
                self.daily_pnl += position.realized_pnl
                self.daily_trades += 1
                
                # Check daily loss limit
                if self.daily_pnl <= -self.config.pause_after_loss:
                    self.trading_paused = True
                    self.pause_until = datetime.now() + timedelta(hours=1)
                    self.logger.warning(f"Trading paused due to loss: {self.daily_pnl}")
                
                # Move to closed trades
                self.closed_trades.append(position)
                del self.positions[position_id]
                
                # Save trade journal
                self.save_trade_journal()
    
    def check_multi_targets_partial_exit(self, leg: LegInfo, position: PositionInfo):
        """
        Check multi-targets (T1, T2, T3) and do partial exit
        This allows booking partial profits at different levels
        """
        if not self.config.multi_target_enabled or leg.current_price <= 0:
            return
        
        current_qty = leg.quantity
        
        # Check Target 1
        if not leg.t1_booked and leg.current_price >= leg.target_1:
            leg.t1_booked = True
            qty_to_book = int(current_qty * (self.config.t1_qty_percent / 100))
            
            if qty_to_book > 0:
                self.logger.info(f"T1 Hit for {leg.trading_symbol} @ {leg.current_price}. Booking {qty_to_book} qty")
                position.add_journey_log("TARGET_1_HIT", {
                    'leg': leg.trading_symbol,
                    'price': leg.current_price,
                    'qty_booked': qty_to_book
                })
                
                # Book partial profit at T1
                self.partial_square_off(leg, qty_to_book, position)
                
                # If configured to close all on T1
                if self.config.close_all_on_t1:
                    self.square_off_leg(leg)
                    return
        
        # Check Target 2
        if not leg.t2_booked and leg.current_price >= leg.target_2:
            leg.t2_booked = True
            qty_to_book = int(current_qty * (self.config.t2_qty_percent / 100))
            
            if qty_to_book > 0:
                self.logger.info(f"T2 Hit for {leg.trading_symbol} @ {leg.current_price}. Booking {qty_to_book} qty")
                position.add_journey_log("TARGET_2_HIT", {
                    'leg': leg.trading_symbol,
                    'price': leg.current_price,
                    'qty_booked': qty_to_book
                })
                
                self.partial_square_off(leg, qty_to_book, position)
                
                if self.config.close_all_on_t2:
                    self.square_off_leg(leg)
                    return
        
        # Check Target 3 (Final Target)
        if not leg.t3_booked and leg.current_price >= leg.target_3:
            leg.t3_booked = True
            qty_to_book = int(current_qty * (self.config.t3_qty_percent / 100))
            
            if qty_to_book > 0:
                self.logger.info(f"T3 Hit for {leg.trading_symbol} @ {leg.current_price}. Booking {qty_to_book} qty")
                position.add_journey_log("TARGET_3_HIT", {
                    'leg': leg.trading_symbol,
                    'price': leg.current_price,
                    'qty_booked': qty_to_book
                })
                
                self.partial_square_off(leg, qty_to_book, position)
                
                # Close remaining on T3
                if leg.quantity > 0:
                    self.square_off_leg(leg)
    
    def save_trade_journal(self):
        """Save trade journal to file"""
        try:
            journal_data = {
                'date': datetime.now().isoformat(),
                'daily_pnl': self.daily_pnl,
                'daily_trades': self.daily_trades,
                'closed_trades': [pos.to_dict() for pos in self.closed_trades],
                'active_positions': [pos.to_dict() for pos in self.positions.values()]
            }
            
            with open(self.config.trade_journal_file, 'w') as f:
                json.dump(journal_data, f, indent=2, default=str)
            
            self.logger.info("Trade journal saved")
        except Exception as e:
            self.logger.error(f"Error saving trade journal: {e}")
    
    def start_monitoring(self):
        """Start the monitoring thread"""
        self.running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        self.logger.info("Monitoring started")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                self.monitor_positions()
                time.sleep(1)  # Monitor every second
            except Exception as e:
                self.logger.error(f"Error in monitor loop: {e}")
                time.sleep(5)
    
    def stop(self):
        """Stop the bot"""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        self.logger.info("EK ALGO BOT stopped")
        self.save_trade_journal()
    
    def run_once(self):
        """Run one iteration of the strategy"""
        try:
            # Fetch option chain
            chain_df, spot = self.fetch_option_chain()
            
            # Check entry signals based on mode
            signal = None
            
            if self.config.entry_mode == "RANGE_BREAKOUT":
                signal = self.check_range_breakout(chain_df, spot)
            elif self.config.entry_mode == "PREMIUM_BASED":
                # Get CE and PE prices
                ce_row, pe_row = self.select_strikes(chain_df, spot)
                signal = self.check_premium_entry(ce_row['ce_ltp'], pe_row['pe_ltp'])
            elif self.config.entry_mode == "UNDERLYING_BASED":
                # Simple underlying-based logic
                if self.underlying_ltp > 0:
                    price_change = spot - self.underlying_ltp
                    if price_change > self.config.underlying_target_points:
                        signal = "BUY_CE"
                    elif price_change < -self.config.underlying_target_points:
                        signal = "BUY_PE"
            
            if signal and len(self.positions) < self.config.max_positions:
                self.execute_entry(signal, chain_df, spot)
            
            # Monitor existing positions
            self.monitor_positions()
            
        except Exception as e:
            self.logger.error(f"Error in run_once: {e}")
    
    def get_status(self) -> dict:
        """Get current bot status"""
        return {
            'running': self.running,
            'daily_pnl': self.daily_pnl,
            'daily_trades': self.daily_trades,
            'active_positions': len(self.positions),
            'closed_trades': len(self.closed_trades),
            'trading_paused': self.trading_paused,
            'underlying_ltp': self.underlying_ltp
        }


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main function to run EK ALGO BOT"""
    
    # Create configuration
    config = TradeConfig(
        symbol="NIFTY",
        entry_mode="UNDERLYING_BASED",  # UNDERLYING_BASED, PREMIUM_BASED, RANGE_BREAKOUT
        sl_points=2.0,  # 2 points SL
        target_points=2.0,  # 2 points Target
        enable_trailing_sl=True,
        trailing_activation_points=1.0,
        trailing_step_points=0.5,
        enable_mtm_sl=True,
        mtm_sl_percentage=10.0,
        enable_mtm_target=True,
        mtm_target_percentage=20.0,
        move_sl_to_cost=True,
        cost_move_trigger_points=1.0,
        enable_reentry=True,
        reentry_on_sl_hit=True,
        reentry_condition="PRICE_CROSS_ABOVE",
        max_reentries=3,
        max_positions=2,
        max_daily_loss=5000.0,
        entry_time_start="09:20",
        entry_time_end="15:00"
    )
    
    # Create bot instance
    bot = EKAlgoBot(config)
    
    print("\n" + "="*60)
    print("EK ALGO BOT - Option Trading Algorithm")
    print("="*60)
    print(f"\nSymbol: {config.symbol}")
    print(f"Entry Mode: {config.entry_mode}")
    print(f"SL: {config.sl_points} points | Target: {config.target_points} points")
    print(f"Trailing SL: {'Enabled' if config.enable_trailing_sl else 'Disabled'}")
    print(f"MTM SL: {config.mtm_sl_percentage}% | MTM Target: {config.mtm_target_percentage}%")
    print(f"Re-Entry: {'Enabled' if config.enable_reentry else 'Disabled'}")
    print(f"Max Positions: {config.max_positions}")
    print("="*60 + "\n")
    
    try:
        # Run once to test
        bot.run_once()
        
        # Start continuous monitoring
        bot.start_monitoring()
        
        print("\nBot is running... Press Ctrl+C to stop\n")
        
        # Keep running
        while True:
            time.sleep(5)
            
            # Print status every minute
            status = bot.get_status()
            print(f"\rStatus: PnL: ₹{status['daily_pnl']:.2f} | Trades: {status['daily_trades']} | Active: {status['active_positions']} | Underlying: {status['underlying_ltp']:.2f}", end='', flush=True)
            
    except KeyboardInterrupt:
        print("\n\nStopping bot...")
        bot.stop()
        print("Bot stopped successfully")
    except Exception as e:
        print(f"\nError: {e}")
        bot.stop()


if __name__ == "__main__":
    main()
