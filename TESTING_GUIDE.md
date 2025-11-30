# Testing Guide

## Quick Test Steps

1. **Start the simulator:**
   ```
   python main.py
   > start
   ```

2. **Create strategies with testing config:**
   ```
   > create straddle_seller STRADDLE_1 testing
   > create mean_reversion MEANREV_1 testing
   ```

3. **Start the strategies:**
   ```
   > start_strategy STRADDLE_1
   > start_strategy MEANREV_1
   ```

4. **Wait a few seconds for market data to flow, then check:**
   ```
   > positions
   > orders
   > pnl
   ```

5. **Check logs:**
   - Strategy logs: `logs/strategyLog/STRADDLE_1.log` and `logs/strategyLog/MEANREV_1.log`
   - Server logs: `logs/server/server_YYYYMMDD.log`
   - Reports: `logs/reports/report_*.txt`
   - Orders: `logs/orders/orders_*.txt`

## Expected Behavior

### Straddle Seller (Testing Mode)
- In test mode, entry should trigger automatically when market data is received
- Should place 2 orders (Call and Put)
- Orders should be filled by order execution thread
- Positions should appear after orders are filled

### Mean Reversion (Testing Mode)
- Needs market data to build indicator history (at least 20-50 data points)
- Will enter when conditions are met (relaxed in testing config)
- Should log indicator calculations

## Troubleshooting

If no orders are placed:

1. **Check if market data is flowing:**
   - Look for "Market Data Feed Thread started" message
   - Check server logs for errors

2. **Check strategy logs:**
   - Should see "Received market tick" messages
   - Should see strategy activity

3. **Verify strategies are running:**
   ```
   > status
   > list_strategies
   ```

4. **Check symbol matching:**
   - Strategies look for "NIFTY" symbol
   - Market data might use different symbols
   - Check market data feed thread output

## Manual Testing

To manually trigger market data for testing, you can modify the market data feed thread or add a command to manually publish market events.


