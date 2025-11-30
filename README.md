# Trading Strategy Simulator

A modular trading strategy simulator that implements two algorithmic trading strategies using a simulated XTS Symphony API environment.

## 🚀 Quick Start - Testing the Code

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Run the Simulator

```bash
python main.py
```

### Step 3: Complete Testing Workflow

Follow these commands **in order**:

```bash
# 1. Start the simulator (required first step)
> start

# 2. Create both strategies with testing configuration
> create straddle_seller STRADDLE_1 testing
> create mean_reversion MEANREV_1 testing

# 3. Start the strategies
> start_strategy STRADDLE_1
> start_strategy MEANREV_1

# 4. Open live monitor to see real-time activity
> monitor
```

**In the Monitor:**
- Press **Enter** to refresh and see updated data
- Type **`q`** and press Enter to exit monitor (returns to main menu)
- View live PnL, positions, and orders

**Back in Main Menu - Check Results:**
```bash
> positions                    # View all open positions
> orders                       # View all orders (filled/pending)
> pnl                          # View total PnL across all strategies
> pnl STRADDLE_1               # View PnL for specific strategy
> generate_report              # Generate detailed report with all data
> exit                         # Exit simulator
```

### What to Expect During Testing

#### Straddle Seller Strategy
- ✅ **Automatic Entry**: In test mode, enters immediately when market data is received
- ✅ **Creates 2 Orders**: One Call and one Put (both will be filled automatically)
- ✅ **Positions Created**: 2 short positions (Call and Put)
- ✅ **PnL Tracking**: Real-time PnL calculation
- ✅ **Stop-Loss/Target**: Monitors for exit conditions

#### Mean Reversion Strategy
- ✅ **Indicator Building**: Needs ~20-30 price points to build indicator history
- ✅ **Automatic Data Feed**: Market data feed provides this automatically
- ✅ **Relaxed Entry**: Uses alternative entry logic (RSI < 40 for long, RSI > 60 for short)
- ✅ **Position Entry**: Enters when conditions are met
- ✅ **Auto Exit**: Exits when price crosses EMA or RSI returns to 50

### Market Data Feed (Automatic)

**✅ No manual data publishing needed!** The market data feed runs automatically:

- When you `start` the simulator, the market data feed thread starts
- When you create strategies, the feed detects their symbols
- Market data is automatically fed from the pickle file
- Strategies receive MARKET_TICK events automatically
- Data flows continuously at configured speed (10x by default)

**Optional Manual Testing:**
- Use `publish_market NIFTY 50000` to manually test specific prices
- Useful for testing specific scenarios

### Viewing Logs and Reports

All activity is automatically logged:

**Strategy Logs** (Detailed):
- `logs/strategyLog/STRADDLE_1.log` - Every event, decision, order
- `logs/strategyLog/MEANREV_1.log` - Indicator calculations, entry/exit logic

**System Logs**:
- `logs/server/server_YYYYMMDD.log` - System events, errors

**Reports** (Generated every 60 seconds or manually):
- `logs/reports/report_YYYYMMDD_HHMMSS.txt` - Complete trading report
- `logs/orders/orders_YYYYMMDD.log` - Continuous order log
- `logs/orders/orders_YYYYMMDD_HHMMSS.txt` - Order snapshots

**Generate Report Anytime:**
```
> generate_report
```

### Troubleshooting

**No positions/orders appearing?**
- Make sure you ran `start` before creating strategies
- Check strategy status: `> list_strategies`
- Check strategy logs in `logs/strategyLog/`
- Market data feed needs a few seconds to start feeding data

**Mean Reversion not entering?**
- Strategy needs ~20-30 price points to build indicators
- Wait a few seconds for market data feed to provide enough data
- Check `logs/strategyLog/MEANREV_1.log` to see indicator values

**Monitor not showing data?**
- Make sure strategies are started: `> start_strategy <id>`
- Check if simulator is running: `> status`

---

## Overview

This project implements:
1. **9:20 AM Straddle Seller Strategy** - Sells ATM straddle at 9:20 AM with stop-loss and target
2. **Mean Reversion Strategy** - Uses Bollinger Bands, RSI, and EMA for mean reversion trading

## Architecture

The system follows an event-driven architecture with the following components:

### Core Components

- **Event Bus**: Pub/Sub pattern for decoupled event communication
- **Strategy Manager**: Manages strategies with a configurable thread pool
- **Command Handler**: Routes commands to appropriate handlers
- **XTS Simulator**: Mocks XTS Symphony API (order book, position manager, market data)

### Task Threads (Long-running)

- **Order Execution Thread**: Continuously executes pending orders
- **PnL Calculation Thread**: Continuously calculates PnL for all positions
- **Market Data Feed Thread**: Feeds market data from historical data
- **Report Generation Thread**: Generates periodic reports
- **Timer Thread**: Publishes timer events at specific times

### Strategies

- **Base Strategy**: Abstract base class for all strategies
- **Straddle Seller**: Implements the 9:20 AM straddle selling strategy
- **Mean Reversion**: Implements Bollinger Bands + RSI + EMA strategy

## Project Structure

```
assignment/
├── src/
│   ├── core/
│   │   ├── event_bus.py          # Pub/Sub event bus
│   │   ├── strategy_manager.py    # Strategy manager with thread pool
│   │   └── command_handler.py    # Command routing
│   ├── simulator/
│   │   ├── xts_simulator.py       # XTS API simulator
│   │   ├── order_book.py          # Order tracking
│   │   └── position_manager.py   # Position tracking
│   ├── strategies/
│   │   ├── base_strategy.py       # Base strategy class
│   │   ├── straddle_seller.py     # Straddle seller strategy
│   │   └── mean_reversion.py      # Mean reversion strategy
│   ├── indicators/
│   │   └── technical_indicators.py # Technical indicators
│   ├── tasks/
│   │   ├── order_execution_thread.py
│   │   ├── pnl_calculation_thread.py
│   │   ├── market_data_feed_thread.py
│   │   ├── report_generation_thread.py
│   │   └── timer_thread.py
│   └── data/
│       └── data_loader.py         # Data loading utilities
├── main.py                         # Main entry point
├── requirements.txt                # Python dependencies
├── Contract_File.csv               # Contract mapping
├── One_Day_Data_For_Simulaion.pkl  # Market data
└── logs/                           # Generated reports
```

## Setup

### Prerequisites

- Python 3.7+
- pip

### Installation

1. Clone or download the project
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Interactive Commands

The simulator provides an interactive CLI. Type `help` to see all commands:

**Core Commands:**
```
> help                          # Show all available commands
> start                         # Start the simulator (required before creating strategies)
> stop                          # Stop the simulator
> status                        # Check simulator status
> exit                          # Exit the program
```

**Strategy Management:**
```
> create <type> <id> [config]   # Create strategy
  # type: straddle_seller or mean_reversion
  # id: unique strategy ID
  # config: production (default) or testing
  
> start_strategy <id>          # Start a strategy
> stop_strategy <id>            # Stop a strategy
> list_strategies               # List all registered strategies
```

**Monitoring & Analysis:**
```
> monitor                       # Open interactive live monitor (PnL, positions, orders)
> positions [strategy_id]       # View all positions (or for specific strategy)
> orders [strategy_id]          # View all orders (or for specific strategy)
> pnl [strategy_id]             # View total PnL (or for specific strategy)
> square_off [strategy_id]      # Square off all positions
> generate_report               # Generate detailed report and order logs
```

**Testing Commands:**
```
> publish_market <sym> <price>  # Manually publish market data (for testing)
  # Example: publish_market NIFTY 50000
```

### Complete Testing Workflow

```bash
# 1. Start the simulator
python main.py

# 2. In the interactive CLI:
> start                                    # Start simulator threads
> create straddle_seller STRADDLE_1 testing
> create mean_reversion MEANREV_1 testing
> start_strategy STRADDLE_1
> start_strategy MEANREV_1

# 3. Monitor live activity
> monitor                                  # Opens live dashboard
  # Press Enter to refresh, type 'q' to exit

# 4. Check results
> positions                                # See all open positions
> orders                                   # See all orders
> pnl                                      # See total PnL
> generate_report                          # Generate detailed report

# 5. Exit
> exit
```

### Configuration

All configuration is in `config.yaml`. Key sections:

**Simulator Settings:**
```yaml
simulator:
  slippage_bps: 5.0           # Slippage in basis points
  feed_speed: 10.0             # Market data feed speed (10x = faster)
  strategy_pool_size: 10       # Thread pool size for strategies
  report_interval: 60.0        # Report generation interval (seconds)
```

**Strategy Configurations:**
- Each strategy has `production` and `testing` config blocks
- Use `testing` config for easier testing (relaxed conditions)
- Use `production` config for realistic conditions

**Example - Testing Config:**
```yaml
mean_reversion:
  testing:
    symbol: "NIFTY"
    use_alternative_entry: true    # Simpler entry logic for testing
    alternative_rsi_long: 40      # Enter long if RSI < 40
    alternative_rsi_short: 60      # Enter short if RSI > 60
```

Edit `config.yaml` to adjust strategy parameters, then recreate the strategy with the updated config.

## Interactive Monitor

The `monitor` command opens a live dashboard showing:

- **Strategy Status**: All strategies with their current status and PnL
- **Positions**: All open positions with:
  - Symbol, quantity, average price
  - Current price, unrealized PnL, realized PnL
  - Grouped by strategy
- **Recent Orders**: Last 10 orders with status
- **Summary**: Total statistics (strategies, positions, orders, PnL)

**Features:**
- Color-coded PnL (green for profit, red for loss)
- Auto-refreshes (press Enter to refresh manually)
- Type `q` or `quit` to exit monitor
- Returns to main menu (doesn't terminate program)

**Usage:**
```
> monitor
# View live data, press Enter to refresh, type 'q' to exit
```

## Strategy Details

### 1. Straddle Seller Strategy

**Entry**: At configured time (9:20 AM in production, immediate in test mode), identifies ATM strike and sells one ATM Call and one ATM Put

**Exit Conditions**:
- Stop-loss: 25% of combined premium
- Target: 50% of combined premium
- Square off at 3:10 PM if not hit

**Parameters** (configurable in `config.yaml`):
- Symbol: NIFTY (configurable)
- Entry time: 9:20 AM (production) / immediate (test mode)
- Exit time: 3:10 PM
- Premium percentage: 1% of spot price
- Stop-loss: 25% of premium
- Target: 50% of premium

**Testing Mode**: 
- `test_mode: true` - Triggers entry immediately when market data is received
- No need to wait for 9:20 AM

### 2. Mean Reversion Strategy

**Indicators**:
- Bollinger Bands (20, 2)
- RSI (14)
- EMA (20)

**Entry Conditions** (Production):
- **Long**: Price touches lower BB, RSI < 30, Price > EMA
- **Short**: Price touches upper BB, RSI > 70, Price < EMA

**Entry Conditions** (Testing - Relaxed):
- **Long**: RSI < 40, Price > EMA (simpler logic)
- **Short**: RSI > 60, Price < EMA (simpler logic)
- Uses `use_alternative_entry: true` for easier testing

**Exit Conditions**:
- Price crosses EMA back
- RSI returns to 50
- Square off at 3:15 PM

**Testing Tips**:
- Strategy needs ~20-30 price points to build indicator history
- Market data feed provides this automatically
- Alternative entry logic makes it easier to trigger trades

## Event Types

The system uses the following event types:

- `MARKET_TICK`: New price data
- `MARKET_CANDLE`: 1-minute candle complete
- `TIMER_EVENT`: Timer events (9:20 AM, 3:10 PM, 3:15 PM)
- `USER_COMMAND`: User commands (start/stop strategy)
- `ORDER_FILLED`: Order execution update
- `ORDER_PLACED`: New order placed
- `POSITION_UPDATE`: Position changed
- `STRATEGY_STARTED`: Strategy started
- `STRATEGY_STOPPED`: Strategy stopped

## Logging and Reports

### Log Structure

```
logs/
├── strategyLog/           # Individual strategy logs (detailed)
│   ├── STRADDLE_1.log
│   └── MEANREV_1.log
├── server/                # System/server logs
│   └── server_YYYYMMDD.log
├── reports/               # Trading reports
│   └── report_YYYYMMDD_HHMMSS.txt
└── orders/                # Order logs
    ├── orders_YYYYMMDD.log        # Continuous log
    └── orders_YYYYMMDD_HHMMSS.txt # Snapshots
```

### Report Contents

Reports include:
- All orders (pending, filled, cancelled) with details
- All positions with PnL breakdown
- Strategy-wise summary
- Total PnL calculations

### Generating Reports

- **Automatic**: Reports generated every 60 seconds (configurable)
- **Manual**: Use `generate_report` command anytime
- **On Exit**: Final reports generated when simulator stops

## Thread Model

### Strategy Thread Pool
- Configurable size (default: 10)
- Strategies acquire threads on event trigger
- Threads are released after processing
- Reacquired on next event

### Task Threads
- Individual long-running threads (no pool)
- Started on creation and keep running
- Handle: order execution, PnL calculation, market data feed, reporting, timer events

## Data Format

### Contract File (CSV)
- Contains instrument tokens and symbol mappings
- Columns: ExchangeSegment, exchangeInstrumentID, Name, etc.

### Market Data (Pickle)
- Dictionary with keys: 'Open', 'High', 'Low', 'Close'
- Structure: `data['Close'][token] = [{'Minute': '...', 'Price': ...}, ...]`

## Error Handling

- All components include error handling
- Errors are logged to console
- Strategies continue running even if one encounters an error

## Trade Alerts (Optional)

The simulator supports optional Telegram and Email alerts for trade notifications.

### Telegram Alerts Setup

1. Create a Telegram bot:
   - Open Telegram and search for `@BotFather`
   - Send `/newbot` and follow instructions
   - Copy the bot token

2. Get your Chat ID:
   - Search for `@userinfobot` on Telegram
   - Send any message to get your chat ID

3. Configure in `config.yaml`:
   ```yaml
   alerts:
     telegram:
       enabled: true
       bot_token: "YOUR_BOT_TOKEN"
       chat_id: "YOUR_CHAT_ID"
   ```

### Email Alerts Setup

1. For Gmail:
   - Enable 2-factor authentication
   - Generate an App Password: Google Account → Security → App passwords
   - Use the app password (not your regular password)

2. Configure in `config.yaml`:
   ```yaml
   alerts:
     email:
       enabled: true
       smtp_server: "smtp.gmail.com"
       smtp_port: 587
       username: "your.email@gmail.com"
       password: "your_app_password"
       from: "your.email@gmail.com"
       to: "recipient@example.com"
   ```

### Alert Types

Alerts are sent for:
- **ORDER_PLACED**: When an order is placed
- **ORDER_FILLED**: When an order is executed
- **ENTRY**: When a strategy enters a position
- **EXIT**: When a strategy exits a position
- **STOP_LOSS**: When stop loss is hit
- **TARGET**: When target is hit

### Disabling Alerts

Set `enabled: false` in the alert configuration or leave the section empty to disable alerts.

## Future Enhancements

- Web dashboard for monitoring
- ZeroMQ PUB/SUB for distributed architecture
- More sophisticated order execution (partial fills, market depth)
- Advanced risk management features

## License

This project is for assignment purposes.

## Author

Quant Developer Assignment - XTS Symphony API & Strategy Design

