#!/usr/bin/env python3
"""
MongoDB Data Population Script
Run this after initializing MongoDB collections to populate sample data
"""

from pymongo import MongoClient
from datetime import datetime
import random

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "stock_exchange"

def populate_mongodb():
    """Populate MongoDB with sample data matching SQL schema"""
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    
    # Clear existing data
    print("Clearing existing collections...")
    db.trades.delete_many({})
    db.portfolios.delete_many({})
    db.stocks.delete_many({})
    db.investors.delete_many({})
    db.companies.delete_many({})
    db.brokers.delete_many({})
    
    # Insert Brokers
    print("Inserting brokers...")
    brokers_data = [
        {"name": "Morgan Stanley", "license": "MS-2024-001", "commissionRate": 0.5},
        {"name": "Goldman Sachs", "license": "GS-2024-001", "commissionRate": 0.75},
        {"name": "Merrill Lynch", "license": "ML-2024-001", "commissionRate": 0.6},
    ]
    broker_result = db.brokers.insert_many(brokers_data)
    broker_ids = broker_result.inserted_ids
    
    # Insert Companies
    print("Inserting companies...")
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
    print("Inserting stocks...")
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
    print("Inserting investors...")
    investors_data = [
        {
            "name": "John Doe",
            "contact": "john@example.com",
            "accountBalance": 50000.00,
            "brokerId": broker_ids[0]
        },
        {
            "name": "Jane Smith",
            "contact": "jane@example.com",
            "accountBalance": 75000.00,
            "brokerId": broker_ids[1]
        },
        {
            "name": "Bob Johnson",
            "contact": "bob@example.com",
            "accountBalance": 100000.00,
            "brokerId": broker_ids[2]
        },
    ]
    investor_result = db.investors.insert_many(investors_data)
    investor_ids = investor_result.inserted_ids
    
    # Insert Sample Trades
    print("Inserting trades...")
    trades = []
    for i in range(15):
        trades.append({
            "quantity": random.randint(10, 100),
            "price": random.choice([s["price"] for s in stocks_data]),
            "tradeType": random.choice(["BUY", "SELL"]),
            "timestamp": datetime.now(),
            "investorId": random.choice(investor_ids),
            "brokerId": random.choice(broker_ids),
            "stockId": random.choice(stock_ids)
        })
    db.trades.insert_many(trades)
    
    # Insert Sample Portfolios
    print("Inserting portfolios...")
    portfolios = [
        {
            "investorId": investor_ids[0],
            "stockId": stock_ids[0],
            "quantity": 50,
            "avgBuyPrice": 145.00
        },
        {
            "investorId": investor_ids[0],
            "stockId": stock_ids[1],
            "quantity": 30,
            "avgBuyPrice": 315.00
        },
        {
            "investorId": investor_ids[1],
            "stockId": stock_ids[2],
            "quantity": 20,
            "avgBuyPrice": 190.00
        },
        {
            "investorId": investor_ids[2],
            "stockId": stock_ids[3],
            "quantity": 10,
            "avgBuyPrice": 370.00
        },
    ]
    db.portfolios.insert_many(portfolios)
    
    print(f"\n✓ MongoDB populated successfully!")
    print(f"  - Brokers: {len(broker_ids)}")
    print(f"  - Companies: {len(company_ids)}")
    print(f"  - Stocks: {len(stock_ids)}")
    print(f"  - Investors: {len(investor_ids)}")
    print(f"  - Trades: {len(trades)}")
    print(f"  - Portfolios: {len(portfolios)}")
    
    client.close()

if __name__ == "__main__":
    try:
        populate_mongodb()
    except Exception as e:
        print(f"Error: {e}")
        print("\nMake sure MongoDB is running:")
        print("  Linux: sudo systemctl start mongod")
        print("  macOS: brew services start mongodb-community")
        print("  Windows: net start MongoDB")
