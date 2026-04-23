from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError
from datetime import datetime
import random
from bson.objectid import ObjectId

# MongoDB Connection
MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "stock_exchange"

def get_db():
    """Returns MongoDB database connection"""
    client = MongoClient(MONGO_URI)
    return client[DB_NAME]

def serialize_doc(doc):
    """Convert ObjectId fields to strings for JSON serialization"""
    if isinstance(doc, list):
        return [serialize_doc(d) for d in doc]
    if isinstance(doc, dict):
        result = {}
        for key, value in doc.items():
            if isinstance(value, ObjectId):
                result[key] = str(value)
            elif isinstance(value, dict):
                result[key] = serialize_doc(value)
            elif isinstance(value, list):
                result[key] = serialize_doc(value)
            else:
                result[key] = value
        return result
    if isinstance(doc, ObjectId):
        return str(doc)
    return doc

def init_db():
    """Initialize MongoDB collections with indexes and sample data"""
    db = get_db()
    
    # Create collections if they don't exist
    if "brokers" not in db.list_collection_names():
        db.create_collection("brokers")
    if "companies" not in db.list_collection_names():
        db.create_collection("companies")
    if "stocks" not in db.list_collection_names():
        db.create_collection("stocks")
    if "investors" not in db.list_collection_names():
        db.create_collection("investors")
    if "trades" not in db.list_collection_names():
        db.create_collection("trades")
    if "portfolios" not in db.list_collection_names():
        db.create_collection("portfolios")
    
    # Create indexes
    db.brokers.create_index([("license", ASCENDING)], unique=True)
    db.companies.create_index([("name", ASCENDING)], unique=True)
    db.stocks.create_index([("ticker", ASCENDING)], unique=True)
    db.stocks.create_index([("companyId", ASCENDING)])
    db.investors.create_index([("brokerId", ASCENDING)])
    db.trades.create_index([("investorId", ASCENDING)])
    db.trades.create_index([("stockId", ASCENDING)])
    db.trades.create_index([("timestamp", DESCENDING)])
    db.portfolios.create_index([("investorId", ASCENDING)])
    db.portfolios.create_index([("investorId", ASCENDING), ("stockId", ASCENDING)], unique=True)
    
    # Populate with sample data if collections are empty
    if db.brokers.count_documents({}) == 0:
        _populate_sample_data(db)

# ============================================
# STOCK FUNCTIONS
# ============================================

def get_all_stocks():
    """Get all stocks with company information"""
    db = get_db()
    stocks = list(db.stocks.aggregate([
        {
            "$lookup": {
                "from": "companies",
                "localField": "companyId",
                "foreignField": "_id",
                "as": "company"
            }
        },
        {
            "$unwind": "$company"
        },
        {
            "$project": {
                "StockID": {"$toString": "$_id"},
                "Ticker": "$ticker",
                "Price": "$price",
                "TotalShares": "$totalShares",
                "CompanyID": {"$toString": "$company._id"},
                "CompanyName": "$company.name",
                "Sector": "$company.sector",
                "ListedYear": "$company.listedYear"
            }
        },
        {
            "$sort": {"Ticker": 1}
        }
    ]))
    return stocks

def get_stock_by_id(stock_id):
    """Get specific stock details"""
    db = get_db()
    try:
        stock_oid = ObjectId(stock_id) if isinstance(stock_id, str) else stock_id
    except:
        return None
    
    stock = db.stocks.aggregate([
        {
            "$match": {"_id": stock_oid}
        },
        {
            "$lookup": {
                "from": "companies",
                "localField": "companyId",
                "foreignField": "_id",
                "as": "company"
            }
        },
        {
            "$unwind": "$company"
        },
        {
            "$project": {
                "StockID": {"$toString": "$_id"},
                "Ticker": "$ticker",
                "Price": "$price",
                "TotalShares": "$totalShares",
                "CompanyID": {"$toString": "$company._id"},
                "CompanyName": "$company.name",
                "Sector": "$company.sector",
                "ListedYear": "$company.listedYear"
            }
        }
    ])
    return next(stock, None)

def get_stock_history(stock_id, limit=50):
    """Get trade history for a stock"""
    db = get_db()
    try:
        stock_oid = ObjectId(stock_id) if isinstance(stock_id, str) else stock_id
    except:
        return []
    
    history = list(db.trades.aggregate([
        {
            "$match": {"stockId": stock_oid}
        },
        {
            "$lookup": {
                "from": "investors",
                "localField": "investorId",
                "foreignField": "_id",
                "as": "investor"
            }
        },
        {
            "$unwind": "$investor"
        },
        {
            "$lookup": {
                "from": "brokers",
                "localField": "brokerId",
                "foreignField": "_id",
                "as": "broker"
            }
        },
        {
            "$unwind": "$broker"
        },
        {
            "$project": {
                "TradeID": {"$toString": "$_id"},
                "Quantity": "$quantity",
                "Price": "$price",
                "TradeType": "$tradeType",
                "Timestamp": "$timestamp",
                "InvestorName": "$investor.name",
                "BrokerName": "$broker.name"
            }
        },
        {
            "$sort": {"Timestamp": -1}
        },
        {
            "$limit": limit
        }
    ]))
    return history

def update_stock_price(stock_id, new_price):
    """Update stock price"""
    db = get_db()
    try:
        stock_oid = ObjectId(stock_id) if isinstance(stock_id, str) else stock_id
        result = db.stocks.update_one(
            {"_id": stock_oid},
            {"$set": {"price": new_price}}
        )
        return result.modified_count > 0
    except:
        return False

# ============================================
# INVESTOR FUNCTIONS
# ============================================

def get_all_investors():
    """Get all investors"""
    db = get_db()
    investors = list(db.investors.aggregate([
        {
            "$lookup": {
                "from": "brokers",
                "localField": "brokerId",
                "foreignField": "_id",
                "as": "broker"
            }
        },
        {
            "$unwind": "$broker"
        },
        {
            "$project": {
                "InvestorID": {"$toString": "$_id"},
                "Name": "$name",
                "Contact": "$contact",
                "AccountBalance": "$accountBalance",
                "BrokerID": {"$toString": "$broker._id"},
                "BrokerName": "$broker.name"
            }
        },
        {
            "$sort": {"Name": 1}
        }
    ]))
    return investors

def get_investor_by_id(investor_id):
    """Get specific investor details"""
    db = get_db()
    try:
        investor_oid = ObjectId(investor_id) if isinstance(investor_id, str) else investor_id
    except:
        return None
    
    investor = db.investors.aggregate([
        {
            "$match": {"_id": investor_oid}
        },
        {
            "$lookup": {
                "from": "brokers",
                "localField": "brokerId",
                "foreignField": "_id",
                "as": "broker"
            }
        },
        {
            "$unwind": "$broker"
        },
        {
            "$project": {
                "InvestorID": {"$toString": "$_id"},
                "Name": "$name",
                "Contact": "$contact",
                "AccountBalance": "$accountBalance",
                "BrokerID": {"$toString": "$broker._id"},
                "BrokerName": "$broker.name",
                "CommissionRate": "$broker.commissionRate"
            }
        }
    ])
    return next(investor, None)

def get_investor_portfolio(investor_id):
    """Get investor's portfolio with current values"""
    db = get_db()
    try:
        investor_oid = ObjectId(investor_id) if isinstance(investor_id, str) else investor_id
    except:
        return []
    
    portfolio = list(db.portfolios.aggregate([
        {
            "$match": {"investorId": investor_oid, "quantity": {"$gt": 0}}
        },
        {
            "$lookup": {
                "from": "stocks",
                "localField": "stockId",
                "foreignField": "_id",
                "as": "stock"
            }
        },
        {
            "$unwind": "$stock"
        },
        {
            "$lookup": {
                "from": "companies",
                "localField": "stock.companyId",
                "foreignField": "_id",
                "as": "company"
            }
        },
        {
            "$unwind": "$company"
        },
        {
            "$project": {
                "InvestorID": {"$toString": "$investorId"},
                "StockID": {"$toString": "$stockId"},
                "Quantity": "$quantity",
                "AvgBuyPrice": "$avgBuyPrice",
                "Ticker": "$stock.ticker",
                "CurrentPrice": "$stock.price",
                "CompanyName": "$company.name",
                "Sector": "$company.sector",
                "CurrentValue": {"$multiply": ["$quantity", "$stock.price"]},
                "InvestedAmount": {"$multiply": ["$quantity", "$avgBuyPrice"]},
                "ProfitLoss": {"$multiply": [{"$subtract": ["$stock.price", "$avgBuyPrice"]}, "$quantity"]},
                "ProfitLossPercent": {
                    "$multiply": [
                        {"$divide": [{"$subtract": ["$stock.price", "$avgBuyPrice"]}, "$avgBuyPrice"]},
                        100
                    ]
                }
            }
        },
        {
            "$sort": {"StockID": 1}
        }
    ]))
    return portfolio

def create_investor(name, contact, initial_balance, broker_id):
    """Create a new investor"""
    db = get_db()
    try:
        broker_oid = ObjectId(broker_id) if isinstance(broker_id, str) else broker_id
        result = db.investors.insert_one({
            "name": name,
            "contact": contact,
            "accountBalance": initial_balance,
            "brokerId": broker_oid
        })
        return str(result.inserted_id)
    except:
        return None

# ============================================
# TRADE FUNCTIONS
# ============================================

def get_all_trades(limit=100, offset=0):
    """Get all trades with pagination"""
    db = get_db()
    trades = list(db.trades.aggregate([
        {
            "$lookup": {
                "from": "investors",
                "localField": "investorId",
                "foreignField": "_id",
                "as": "investor"
            }
        },
        {
            "$unwind": "$investor"
        },
        {
            "$lookup": {
                "from": "brokers",
                "localField": "brokerId",
                "foreignField": "_id",
                "as": "broker"
            }
        },
        {
            "$unwind": "$broker"
        },
        {
            "$lookup": {
                "from": "stocks",
                "localField": "stockId",
                "foreignField": "_id",
                "as": "stock"
            }
        },
        {
            "$unwind": "$stock"
        },
        {
            "$lookup": {
                "from": "companies",
                "localField": "stock.companyId",
                "foreignField": "_id",
                "as": "company"
            }
        },
        {
            "$unwind": "$company"
        },
        {
            "$project": {
                "TradeID": {"$toString": "$_id"},
                "Quantity": "$quantity",
                "Price": "$price",
                "TradeType": "$tradeType",
                "Timestamp": "$timestamp",
                "InvestorID": {"$toString": "$investor._id"},
                "InvestorName": "$investor.name",
                "BrokerID": {"$toString": "$broker._id"},
                "BrokerName": "$broker.name",
                "StockID": {"$toString": "$stock._id"},
                "Ticker": "$stock.ticker",
                "CompanyName": "$company.name",
                "TotalAmount": {"$multiply": ["$quantity", "$price"]}
            }
        },
        {
            "$sort": {"Timestamp": -1}
        },
        {
            "$skip": offset
        },
        {
            "$limit": limit
        }
    ]))
    return trades

def get_trade_by_id(trade_id):
    """Get specific trade details"""
    db = get_db()
    try:
        trade_oid = ObjectId(trade_id) if isinstance(trade_id, str) else trade_id
    except:
        return None
    
    trade = db.trades.aggregate([
        {
            "$match": {"_id": trade_oid}
        },
        {
            "$lookup": {
                "from": "investors",
                "localField": "investorId",
                "foreignField": "_id",
                "as": "investor"
            }
        },
        {
            "$unwind": "$investor"
        },
        {
            "$lookup": {
                "from": "brokers",
                "localField": "brokerId",
                "foreignField": "_id",
                "as": "broker"
            }
        },
        {
            "$unwind": "$broker"
        },
        {
            "$lookup": {
                "from": "stocks",
                "localField": "stockId",
                "foreignField": "_id",
                "as": "stock"
            }
        },
        {
            "$unwind": "$stock"
        },
        {
            "$lookup": {
                "from": "companies",
                "localField": "stock.companyId",
                "foreignField": "_id",
                "as": "company"
            }
        },
        {
            "$unwind": "$company"
        },
        {
            "$project": {
                "TradeID": {"$toString": "$_id"},
                "Quantity": "$quantity",
                "Price": "$price",
                "TradeType": "$tradeType",
                "Timestamp": "$timestamp",
                "InvestorID": {"$toString": "$investor._id"},
                "InvestorName": "$investor.name",
                "BrokerID": {"$toString": "$broker._id"},
                "BrokerName": "$broker.name",
                "StockID": {"$toString": "$stock._id"},
                "Ticker": "$stock.ticker",
                "CompanyName": "$company.name"
            }
        }
    ])
    return next(trade, None)

def execute_trade(investor_id, stock_id, quantity, trade_type):
    """
    Execute a trade (BUY or SELL) and update all related documents
    Returns: (success: bool, message: str, trade_id: str or None)
    """
    db = get_db()
    
    try:
        investor_oid = ObjectId(investor_id) if isinstance(investor_id, str) else investor_id
        stock_oid = ObjectId(stock_id) if isinstance(stock_id, str) else stock_id
    except:
        return False, "Invalid ID format", None
    
    try:
        # Get investor details
        investor = db.investors.find_one({"_id": investor_oid})
        if not investor:
            return False, "Investor not found", None
        
        account_balance = investor["accountBalance"]
        broker_id = investor["brokerId"]
        
        # Get broker commission rate
        broker = db.brokers.find_one({"_id": broker_id})
        commission_rate = broker["commissionRate"] / 100
        
        # Get stock details
        stock = db.stocks.find_one({"_id": stock_oid})
        if not stock:
            return False, "Stock not found", None
        
        current_price = stock["price"]
        total_shares = stock["totalShares"]
        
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
            db.investors.update_one({"_id": investor_oid}, {"$set": {"accountBalance": new_balance}})
            
            # Update or insert portfolio
            portfolio = db.portfolios.find_one({"investorId": investor_oid, "stockId": stock_oid})
            
            if portfolio:
                # Update existing position
                old_quantity = portfolio["quantity"]
                old_avg_price = portfolio["avgBuyPrice"]
                new_quantity = old_quantity + quantity
                new_avg_price = ((old_quantity * old_avg_price) + (quantity * current_price)) / new_quantity
                
                db.portfolios.update_one(
                    {"investorId": investor_oid, "stockId": stock_oid},
                    {"$set": {"quantity": new_quantity, "avgBuyPrice": new_avg_price}}
                )
            else:
                # Create new position
                db.portfolios.insert_one({
                    "investorId": investor_oid,
                    "stockId": stock_oid,
                    "quantity": quantity,
                    "avgBuyPrice": current_price
                })
            
            # Update stock price (increase based on demand + random noise)
            price_impact = (quantity / total_shares) * 0.5
            noise = random.uniform(-0.003, 0.003)
            new_price = current_price * (1 + price_impact + noise)
            db.stocks.update_one({"_id": stock_oid}, {"$set": {"price": new_price}})
        
        elif trade_type.upper() == 'SELL':
            # Check if investor owns the stock
            portfolio = db.portfolios.find_one({"investorId": investor_oid, "stockId": stock_oid})
            
            if not portfolio or portfolio["quantity"] < quantity:
                owned = portfolio["quantity"] if portfolio else 0
                return False, f"Insufficient shares. Trying to sell: {quantity}, Owned: {owned}", None
            
            # Update investor balance (add, minus commission)
            new_balance = account_balance + trade_amount - commission
            db.investors.update_one({"_id": investor_oid}, {"$set": {"accountBalance": new_balance}})
            
            # Update portfolio
            new_quantity = portfolio["quantity"] - quantity
            if new_quantity == 0:
                # Remove from portfolio if all shares sold
                db.portfolios.delete_one({"investorId": investor_oid, "stockId": stock_oid})
            else:
                db.portfolios.update_one(
                    {"investorId": investor_oid, "stockId": stock_oid},
                    {"$set": {"quantity": new_quantity}}
                )
            
            # Update stock price (decrease based on supply + random noise)
            price_impact = (quantity / total_shares) * 0.5
            noise = random.uniform(-0.003, 0.003)
            new_price = current_price * (1 - price_impact + noise)
            new_price = max(new_price, 1.0)
            db.stocks.update_one({"_id": stock_oid}, {"$set": {"price": new_price}})
        
        else:
            return False, "Invalid trade type. Must be 'BUY' or 'SELL'", None
        
        # Insert trade record
        trade_result = db.trades.insert_one({
            "quantity": quantity,
            "price": current_price,
            "tradeType": trade_type.upper(),
            "timestamp": datetime.now(),
            "investorId": investor_oid,
            "brokerId": broker_id,
            "stockId": stock_oid
        })
        
        trade_id = str(trade_result.inserted_id)
        return True, f"Trade executed successfully. Commission: ${commission:.2f}", trade_id
    
    except Exception as e:
        return False, f"Database error: {str(e)}", None

# ============================================
# BROKER FUNCTIONS
# ============================================

def get_all_brokers():
    """Get all brokers"""
    db = get_db()
    brokers = list(db.brokers.find().sort("name", ASCENDING))
    brokers = [
        {
            "BrokerID": str(b["_id"]),
            "Name": b["name"],
            "License": b["license"],
            "CommissionRate": b["commissionRate"]
        }
        for b in brokers
    ]
    return brokers

def get_broker_by_id(broker_id):
    """Get specific broker details"""
    db = get_db()
    try:
        broker_oid = ObjectId(broker_id) if isinstance(broker_id, str) else broker_id
    except:
        return None
    
    broker = db.brokers.find_one({"_id": broker_oid})
    if broker:
        return {
            "BrokerID": str(broker["_id"]),
            "Name": broker["name"],
            "License": broker["license"],
            "CommissionRate": broker["commissionRate"]
        }
    return None

def get_broker_investors(broker_id):
    """Get all investors for a specific broker"""
    db = get_db()
    try:
        broker_oid = ObjectId(broker_id) if isinstance(broker_id, str) else broker_id
    except:
        return []
    
    investors = list(db.investors.find({"brokerId": broker_oid}).sort("name", ASCENDING))
    investors = [
        {
            "InvestorID": str(i["_id"]),
            "Name": i["name"],
            "Contact": i["contact"],
            "AccountBalance": i["accountBalance"]
        }
        for i in investors
    ]
    return investors

# ============================================
# COMPANY FUNCTIONS
# ============================================

def get_all_companies():
    """Get all companies"""
    db = get_db()
    companies = list(db.companies.find().sort("name", ASCENDING))
    companies = [
        {
            "CompanyID": str(c["_id"]),
            "Name": c["name"],
            "Sector": c["sector"],
            "ListedYear": c["listedYear"]
        }
        for c in companies
    ]
    return companies

def get_company_by_id(company_id):
    """Get specific company details"""
    db = get_db()
    try:
        company_oid = ObjectId(company_id) if isinstance(company_id, str) else company_id
    except:
        return None
    
    company = db.companies.find_one({"_id": company_oid})
    if company:
        return {
            "CompanyID": str(company["_id"]),
            "Name": company["name"],
            "Sector": company["sector"],
            "ListedYear": company["listedYear"]
        }
    return None

# ============================================
# INITIALIZATION & SAMPLE DATA
# ============================================

def _populate_sample_data(db):
    """Populate MongoDB with sample data matching SQL schema"""
    
    # Insert Brokers
    brokers_data = [
        {"name": "Goldman Sachs", "license": "GS-001", "commissionRate": 0.5},
        {"name": "Morgan Stanley", "license": "MS-001", "commissionRate": 0.75},
        {"name": "Merrill Lynch", "license": "ML-001", "commissionRate": 0.6},
    ]
    broker_result = db.brokers.insert_many(brokers_data)
    broker_ids = broker_result.inserted_ids
    
    # Insert Companies
    companies_data = [
        {"name": "Apple Inc.", "sector": "Technology", "listedYear": 1980},
        {"name": "Microsoft Corp", "sector": "Technology", "listedYear": 1986},
        {"name": "JPMorgan Chase", "sector": "Finance", "listedYear": 1868},
        {"name": "Goldman Sachs Group", "sector": "Finance", "listedYear": 1869},
        {"name": "ExxonMobil", "sector": "Energy", "listedYear": 1870},
    ]
    company_result = db.companies.insert_many(companies_data)
    company_ids = company_result.inserted_ids
    
    # Insert Stocks
    stocks_data = [
        {"ticker": "AAPL", "price": 150.25, "totalShares": 1000000, "companyId": company_ids[0]},
        {"ticker": "MSFT", "price": 320.50, "totalShares": 800000, "companyId": company_ids[1]},
        {"ticker": "JPM", "price": 195.75, "totalShares": 500000, "companyId": company_ids[2]},
        {"ticker": "GS", "price": 380.00, "totalShares": 300000, "companyId": company_ids[3]},
        {"ticker": "XOM", "price": 110.30, "totalShares": 1200000, "companyId": company_ids[4]},
    ]
    stock_result = db.stocks.insert_many(stocks_data)
    stock_ids = stock_result.inserted_ids
    
    # Insert Investors
    investors_data = [
        {
            "name": "Alice Brown",
            "contact": "alice@email.com",
            "accountBalance": 50000.00,
            "brokerId": broker_ids[0]
        },
        {
            "name": "Bob Smith",
            "contact": "bob@email.com",
            "accountBalance": 75000.00,
            "brokerId": broker_ids[1]
        },
        {
            "name": "Charlie Wilson",
            "contact": "charlie@email.com",
            "accountBalance": 100000.00,
            "brokerId": broker_ids[2]
        },
        {
            "name": "Diana Lee",
            "contact": "diana@email.com",
            "accountBalance": 60000.00,
            "brokerId": broker_ids[0]
        },
    ]
    investor_result = db.investors.insert_many(investors_data)
    investor_ids = investor_result.inserted_ids
    
    # Insert Sample Trades
    trades = [
        {
            "quantity": 50,
            "price": 148.00,
            "tradeType": "BUY",
            "timestamp": datetime.now(),
            "investorId": investor_ids[0],
            "brokerId": broker_ids[0],
            "stockId": stock_ids[0]
        },
        {
            "quantity": 30,
            "price": 318.00,
            "tradeType": "BUY",
            "timestamp": datetime.now(),
            "investorId": investor_ids[1],
            "brokerId": broker_ids[1],
            "stockId": stock_ids[1]
        },
        {
            "quantity": 20,
            "price": 192.00,
            "tradeType": "BUY",
            "timestamp": datetime.now(),
            "investorId": investor_ids[2],
            "brokerId": broker_ids[2],
            "stockId": stock_ids[2]
        },
        {
            "quantity": 10,
            "price": 110.00,
            "tradeType": "BUY",
            "timestamp": datetime.now(),
            "investorId": investor_ids[3],
            "brokerId": broker_ids[0],
            "stockId": stock_ids[4]
        },
        {
            "quantity": 15,
            "price": 375.00,
            "tradeType": "BUY",
            "timestamp": datetime.now(),
            "investorId": investor_ids[0],
            "brokerId": broker_ids[1],
            "stockId": stock_ids[3]
        },
    ]
    db.trades.insert_many(trades)
    
    # Insert Sample Portfolios
    portfolios = [
        {
            "investorId": investor_ids[0],
            "stockId": stock_ids[0],
            "quantity": 50,
            "avgBuyPrice": 148.00
        },
        {
            "investorId": investor_ids[0],
            "stockId": stock_ids[3],
            "quantity": 15,
            "avgBuyPrice": 375.00
        },
        {
            "investorId": investor_ids[1],
            "stockId": stock_ids[1],
            "quantity": 30,
            "avgBuyPrice": 318.00
        },
        {
            "investorId": investor_ids[2],
            "stockId": stock_ids[2],
            "quantity": 20,
            "avgBuyPrice": 192.00
        },
        {
            "investorId": investor_ids[3],
            "stockId": stock_ids[4],
            "quantity": 10,
            "avgBuyPrice": 110.00
        },
    ]
    db.portfolios.insert_many(portfolios)
    
    print("✓ MongoDB populated with sample data")
