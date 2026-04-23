import sqlite3
import os
import random
from datetime import datetime

# Database path
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'stock_exchange.db')

def get_db_connection():
    """Returns a SQLite database connection with foreign keys enabled"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row  # Return rows as dictionaries
    return conn

def dict_from_row(row):
    """Convert sqlite3.Row to dictionary"""
    return dict(zip(row.keys(), row))

# ============================================
# STOCK FUNCTIONS
# ============================================

def get_all_stocks():
    """Get all stocks with company information"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            s.StockID,
            s.Ticker,
            s.Price,
            s.TotalShares,
            c.CompanyID,
            c.Name as CompanyName,
            c.Sector,
            c.ListedYear
        FROM Stock s
        JOIN Company c ON s.CompanyID = c.CompanyID
        ORDER BY s.Ticker
    ''')

    stocks = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return stocks

def get_stock_by_id(stock_id):
    """Get specific stock details"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            s.StockID,
            s.Ticker,
            s.Price,
            s.TotalShares,
            c.CompanyID,
            c.Name as CompanyName,
            c.Sector,
            c.ListedYear
        FROM Stock s
        JOIN Company c ON s.CompanyID = c.CompanyID
        WHERE s.StockID = ?
    ''', (stock_id,))

    row = cursor.fetchone()
    conn.close()
    return dict_from_row(row) if row else None

def get_stock_history(stock_id, limit=50):
    """Get trade history for a stock"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            t.TradeID,
            t.Quantity,
            t.Price,
            t.TradeType,
            t.Timestamp,
            i.Name as InvestorName,
            b.Name as BrokerName
        FROM Trade t
        JOIN Investor i ON t.InvestorID = i.InvestorID
        JOIN Broker b ON t.BrokerID = b.BrokerID
        WHERE t.StockID = ?
        ORDER BY t.Timestamp DESC
        LIMIT ?
    ''', (stock_id, limit))

    history = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return history

def update_stock_price(stock_id, new_price):
    """Update stock price"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('''
            UPDATE Stock
            SET Price = ?
            WHERE StockID = ?
        ''', (new_price, stock_id))
        conn.commit()
        return True
    except sqlite3.Error as e:
        conn.rollback()
        return False
    finally:
        conn.close()

# ============================================
# INVESTOR FUNCTIONS
# ============================================

def get_all_investors():
    """Get all investors"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            i.InvestorID,
            i.Name,
            i.Contact,
            i.AccountBalance,
            i.BrokerID,
            b.Name as BrokerName
        FROM Investor i
        JOIN Broker b ON i.BrokerID = b.BrokerID
        ORDER BY i.Name
    ''')

    investors = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return investors

def get_investor_by_id(investor_id):
    """Get specific investor details"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            i.InvestorID,
            i.Name,
            i.Contact,
            i.AccountBalance,
            i.BrokerID,
            b.Name as BrokerName,
            b.CommissionRate
        FROM Investor i
        JOIN Broker b ON i.BrokerID = b.BrokerID
        WHERE i.InvestorID = ?
    ''', (investor_id,))

    row = cursor.fetchone()
    conn.close()
    return dict_from_row(row) if row else None

def get_investor_portfolio(investor_id):
    """Get investor's portfolio with current values"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            p.InvestorID,
            p.StockID,
            p.Quantity,
            p.AvgBuyPrice,
            s.Ticker,
            s.Price as CurrentPrice,
            c.Name as CompanyName,
            c.Sector,
            (p.Quantity * s.Price) as CurrentValue,
            (p.Quantity * p.AvgBuyPrice) as InvestedAmount,
            ((s.Price - p.AvgBuyPrice) * p.Quantity) as ProfitLoss,
            (((s.Price - p.AvgBuyPrice) / p.AvgBuyPrice) * 100) as ProfitLossPercent
        FROM Portfolio p
        JOIN Stock s ON p.StockID = s.StockID
        JOIN Company c ON s.CompanyID = c.CompanyID
        WHERE p.InvestorID = ? AND p.Quantity > 0
        ORDER BY p.StockID
    ''', (investor_id,))

    portfolio = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return portfolio

def create_investor(name, contact, initial_balance, broker_id):
    """Create a new investor"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('''
            INSERT INTO Investor (Name, Contact, AccountBalance, BrokerID)
            VALUES (?, ?, ?, ?)
        ''', (name, contact, initial_balance, broker_id))
        conn.commit()
        investor_id = cursor.lastrowid
        conn.close()
        return investor_id
    except sqlite3.Error as e:
        conn.rollback()
        conn.close()
        return None

# ============================================
# TRADE FUNCTIONS
# ============================================

def get_all_trades(limit=100, offset=0):
    """Get all trades with pagination"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            t.TradeID,
            t.Quantity,
            t.Price,
            t.TradeType,
            t.Timestamp,
            i.InvestorID,
            i.Name as InvestorName,
            b.BrokerID,
            b.Name as BrokerName,
            s.StockID,
            s.Ticker,
            c.Name as CompanyName,
            (t.Quantity * t.Price) as TotalAmount
        FROM Trade t
        JOIN Investor i ON t.InvestorID = i.InvestorID
        JOIN Broker b ON t.BrokerID = b.BrokerID
        JOIN Stock s ON t.StockID = s.StockID
        JOIN Company c ON s.CompanyID = c.CompanyID
        ORDER BY t.Timestamp DESC
        LIMIT ? OFFSET ?
    ''', (limit, offset))

    trades = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return trades

def get_trade_by_id(trade_id):
    """Get specific trade details"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            t.TradeID,
            t.Quantity,
            t.Price,
            t.TradeType,
            t.Timestamp,
            i.InvestorID,
            i.Name as InvestorName,
            b.BrokerID,
            b.Name as BrokerName,
            s.StockID,
            s.Ticker,
            c.Name as CompanyName
        FROM Trade t
        JOIN Investor i ON t.InvestorID = i.InvestorID
        JOIN Broker b ON t.BrokerID = b.BrokerID
        JOIN Stock s ON t.StockID = s.StockID
        JOIN Company c ON s.CompanyID = c.CompanyID
        WHERE t.TradeID = ?
    ''', (trade_id,))

    row = cursor.fetchone()
    conn.close()
    return dict_from_row(row) if row else None

def execute_trade(investor_id, stock_id, quantity, trade_type):
    """
    Execute a trade (BUY or SELL) and update all related tables
    Returns: (success: bool, message: str, trade_id: int or None)
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Get investor details
        cursor.execute('SELECT AccountBalance, BrokerID FROM Investor WHERE InvestorID = ?', (investor_id,))
        investor = cursor.fetchone()
        if not investor:
            return False, "Investor not found", None

        account_balance = investor['AccountBalance']
        broker_id = investor['BrokerID']

        # Get broker commission rate
        cursor.execute('SELECT CommissionRate FROM Broker WHERE BrokerID = ?', (broker_id,))
        broker = cursor.fetchone()
        commission_rate = broker['CommissionRate'] / 100  # Convert to decimal

        # Get stock details
        cursor.execute('SELECT Price, TotalShares FROM Stock WHERE StockID = ?', (stock_id,))
        stock = cursor.fetchone()
        if not stock:
            return False, "Stock not found", None

        current_price = stock['Price']
        total_shares = stock['TotalShares']

        # Calculate trade amount and commission
        trade_amount = quantity * current_price
        commission = trade_amount * commission_rate
        total_cost = trade_amount + commission

        if trade_type.upper() == 'BUY':
            # Check if investor has sufficient balance
            if account_balance < total_cost:
                return False, f"Insufficient balance. Required: ${total_cost:.2f}, Available: ${account_balance:.2f}", None

            # Update investor balance (deduct)
            new_balance = account_balance - total_cost
            cursor.execute('UPDATE Investor SET AccountBalance = ? WHERE InvestorID = ?', (new_balance, investor_id))

            # Update or insert portfolio
            cursor.execute('SELECT Quantity, AvgBuyPrice FROM Portfolio WHERE InvestorID = ? AND StockID = ?',
                         (investor_id, stock_id))
            portfolio = cursor.fetchone()

            if portfolio:
                # Update existing position
                old_quantity = portfolio['Quantity']
                old_avg_price = portfolio['AvgBuyPrice']
                new_quantity = old_quantity + quantity
                new_avg_price = ((old_quantity * old_avg_price) + (quantity * current_price)) / new_quantity

                cursor.execute('''
                    UPDATE Portfolio
                    SET Quantity = ?, AvgBuyPrice = ?
                    WHERE InvestorID = ? AND StockID = ?
                ''', (new_quantity, new_avg_price, investor_id, stock_id))
            else:
                # Create new position
                cursor.execute('''
                    INSERT INTO Portfolio (InvestorID, StockID, Quantity, AvgBuyPrice)
                    VALUES (?, ?, ?, ?)
                ''', (investor_id, stock_id, quantity, current_price))

            # Update stock price (increase based on demand + random noise)
            price_impact = (quantity / total_shares) * 0.5
            noise = random.uniform(-0.003, 0.003)
            new_price = current_price * (1 + price_impact + noise)
            cursor.execute('UPDATE Stock SET Price = ? WHERE StockID = ?', (new_price, stock_id))

        elif trade_type.upper() == 'SELL':
            # Check if investor owns the stock
            cursor.execute('SELECT Quantity, AvgBuyPrice FROM Portfolio WHERE InvestorID = ? AND StockID = ?',
                         (investor_id, stock_id))
            portfolio = cursor.fetchone()

            if not portfolio or portfolio['Quantity'] < quantity:
                owned = portfolio['Quantity'] if portfolio else 0
                return False, f"Insufficient shares. Trying to sell: {quantity}, Owned: {owned}", None

            # Update investor balance (add, minus commission)
            new_balance = account_balance + trade_amount - commission
            cursor.execute('UPDATE Investor SET AccountBalance = ? WHERE InvestorID = ?', (new_balance, investor_id))

            # Update portfolio
            new_quantity = portfolio['Quantity'] - quantity
            if new_quantity == 0:
                # Remove from portfolio if all shares sold
                cursor.execute('DELETE FROM Portfolio WHERE InvestorID = ? AND StockID = ?',
                             (investor_id, stock_id))
            else:
                cursor.execute('''
                    UPDATE Portfolio
                    SET Quantity = ?
                    WHERE InvestorID = ? AND StockID = ?
                ''', (new_quantity, investor_id, stock_id))

            # Update stock price (decrease based on supply + random noise)
            price_impact = (quantity / total_shares) * 0.5
            noise = random.uniform(-0.003, 0.003)
            new_price = current_price * (1 - price_impact + noise)
            new_price = max(new_price, 1.0)  # Minimum price of $1
            cursor.execute('UPDATE Stock SET Price = ? WHERE StockID = ?', (new_price, stock_id))

        else:
            return False, "Invalid trade type. Must be 'BUY' or 'SELL'", None

        # Insert trade record
        cursor.execute('''
            INSERT INTO Trade (Quantity, Price, TradeType, InvestorID, BrokerID, StockID)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (quantity, current_price, trade_type.upper(), investor_id, broker_id, stock_id))

        trade_id = cursor.lastrowid

        # Commit transaction
        conn.commit()
        return True, f"Trade executed successfully. Commission: ${commission:.2f}", trade_id

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Database error: {str(e)}", None
    finally:
        conn.close()

# ============================================
# BROKER FUNCTIONS
# ============================================

def get_all_brokers():
    """Get all brokers"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM Broker ORDER BY Name')
    brokers = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return brokers

def get_broker_by_id(broker_id):
    """Get specific broker details"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM Broker WHERE BrokerID = ?', (broker_id,))
    row = cursor.fetchone()
    conn.close()
    return dict_from_row(row) if row else None

def get_broker_investors(broker_id):
    """Get all investors for a specific broker"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            InvestorID,
            Name,
            Contact,
            AccountBalance
        FROM Investor
        WHERE BrokerID = ?
        ORDER BY Name
    ''', (broker_id,))

    investors = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return investors

# ============================================
# COMPANY FUNCTIONS
# ============================================

def get_all_companies():
    """Get all companies"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM Company ORDER BY Name')
    companies = [dict_from_row(row) for row in cursor.fetchall()]
    conn.close()
    return companies

def get_company_by_id(company_id):
    """Get specific company details"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM Company WHERE CompanyID = ?', (company_id,))
    row = cursor.fetchone()
    conn.close()
    return dict_from_row(row) if row else None
