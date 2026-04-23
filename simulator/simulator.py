import sys
import os
import random
import time
import sqlite3

# Add project root to path so we can import backend.models
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

DB_TYPE = "sql"
if "--db" in sys.argv:
    db_index = sys.argv.index("--db")
    if db_index + 1 < len(sys.argv):
        DB_TYPE = sys.argv[db_index + 1].lower()
        sys.argv.pop(db_index)
        sys.argv.pop(db_index)

if DB_TYPE == "mongodb":
    import backend.models_mongodb as models
    from database.populate_mongodb import populate_mongodb
    from bson.objectid import ObjectId
    models.init_db()
elif DB_TYPE == "sql":
    import backend.models as models
else:
    print(f"Invalid --db option: {DB_TYPE}")
    sys.exit(1)

# ============================================
# SEED DATA
# ============================================

BROKERS = [
    ("Alpha Capital",     "LIC-001", 0.5),
    ("BetaTrade Inc",     "LIC-002", 0.75),
    ("Crest Securities",  "LIC-003", 1.0),
    ("Delta Brokers",     "LIC-004", 1.25),
    ("Eagle Investments", "LIC-005", 1.5),
    ("FalconFin",         "LIC-006", 2.0),
]

COMPANIES = [
    # (Name, Sector, Listed Year)
    # Tech
    ("NovaTech Systems",    "Technology",  2005),
    ("Pixel Dynamics",      "Technology",  2010),
    ("CloudCore Inc",       "Technology",  2015),
    ("ByteWave Ltd",        "Technology",  2008),
    # Finance
    ("Meridian Bank",       "Finance",     1998),
    ("Apex Capital Group",  "Finance",     2001),
    ("SilverVault Finance", "Finance",     2003),
    ("ClearFund Holdings",  "Finance",     2007),
    # Healthcare
    ("GeneCure Labs",       "Healthcare",  2012),
    ("PharmaVita Corp",     "Healthcare",  2009),
    ("BioNova Research",    "Healthcare",  2014),
    ("MedCore Solutions",   "Healthcare",  2016),
    # Energy
    ("SolarPeak Energy",    "Energy",      2011),
    ("TerraFuel Corp",      "Energy",      2006),
    ("GreenWatt Systems",   "Energy",      2013),
    ("PetroBridge Ltd",     "Energy",      2000),
    # Retail
    ("ShopNexus Inc",       "Retail",      2004),
    ("UrbanMart Group",     "Retail",      2009),
    ("SwiftGoods Co",       "Retail",      2017),
    ("PrimeBuy Holdings",   "Retail",      2002),
]

# (Ticker, Initial Price, Total Shares) — one per company in same order
STOCKS = [
    ("NVTS", 142.50,  50_000_000),
    ("PXLD",  87.30,  30_000_000),
    ("CLDC", 215.00,  25_000_000),
    ("BTWV",  54.80,  40_000_000),
    ("MRDX", 320.00,  80_000_000),
    ("APXC", 185.40,  60_000_000),
    ("SLVF",  98.20,  45_000_000),
    ("CLRF", 267.00,  35_000_000),
    ("GNCR",  73.60,  20_000_000),
    ("PHVT",  45.90,  30_000_000),
    ("BNVA", 128.00,  22_000_000),
    ("MDCR",  62.40,  18_000_000),
    ("SLPK",  38.75,  55_000_000),
    ("TRFL", 112.90,  40_000_000),
    ("GRWT",  29.50,  48_000_000),
    ("PTBR", 198.60,  70_000_000),
    ("SHNX",  82.10,  35_000_000),
    ("UMRT",  57.30,  42_000_000),
    ("SWGT",  33.90,  28_000_000),
    ("PRMB", 145.70,  50_000_000),
]

FIRST_NAMES = [
    "Alice", "Bob", "Carol", "David", "Eva",
    "Frank", "Grace", "Henry", "Iris", "Jack",
    "Karen", "Leo", "Mia", "Nathan", "Olivia",
    "Paul", "Quinn", "Rachel", "Sam", "Tina",
    "Uma", "Victor", "Wendy", "Xavier", "Yara",
    "Zara", "Aaron", "Beth", "Chris", "Diana",
    "Ethan", "Fiona", "George", "Hannah", "Ian",
    "Julia", "Kevin", "Laura", "Mike", "Nina",
    "Oscar", "Pam", "Raj", "Sara", "Tom",
    "Ursula", "Vince", "Will", "Xena", "Yusuf",
]

LAST_NAMES = [
    "Smith", "Jones", "Williams", "Brown", "Davis",
    "Miller", "Wilson", "Moore", "Taylor", "Anderson",
    "Thomas", "Jackson", "White", "Harris", "Martin",
    "Garcia", "Martinez", "Robinson", "Clark", "Lewis",
]

# ============================================
# DATABASE WIPE + SEED
# ============================================

def wipe_database(conn):
    """Delete all data in FK-safe order"""
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Portfolio")
    cursor.execute("DELETE FROM Trade")
    cursor.execute("DELETE FROM Stock")
    cursor.execute("DELETE FROM Company")
    cursor.execute("DELETE FROM Investor")
    cursor.execute("DELETE FROM Broker")
    # Reset autoincrement counters
    cursor.execute("DELETE FROM sqlite_sequence")
    conn.commit()

def seed_brokers(conn):
    cursor = conn.cursor()
    for name, license_num, commission in BROKERS:
        cursor.execute(
            "INSERT INTO Broker (Name, License, CommissionRate) VALUES (?, ?, ?)",
            (name, license_num, commission)
        )
    conn.commit()

def seed_companies_and_stocks(conn):
    cursor = conn.cursor()
    for i, (cname, sector, year) in enumerate(COMPANIES):
        cursor.execute(
            "INSERT INTO Company (Name, Sector, ListedYear) VALUES (?, ?, ?)",
            (cname, sector, year)
        )
        company_id = cursor.lastrowid
        ticker, price, total_shares = STOCKS[i]
        cursor.execute(
            "INSERT INTO Stock (Ticker, Price, TotalShares, CompanyID) VALUES (?, ?, ?, ?)",
            (ticker, price, total_shares, company_id)
        )
    conn.commit()

def seed_investors(conn, count=50):
    cursor = conn.cursor()
    cursor.execute("SELECT BrokerID FROM Broker")
    broker_ids = [row[0] for row in cursor.fetchall()]

    used_names = set()
    for _ in range(count):
        # Generate a unique name
        while True:
            name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            if name not in used_names:
                used_names.add(name)
                break

        contact = f"{name.lower().replace(' ', '.')}@email.com"
        balance = round(random.uniform(5_000, 100_000), 2)
        broker_id = random.choice(broker_ids)

        cursor.execute(
            "INSERT INTO Investor (Name, Contact, AccountBalance, BrokerID) VALUES (?, ?, ?, ?)",
            (name, contact, balance, broker_id)
        )
    conn.commit()

def seed_initial_portfolios(conn, position_count=30):
    """Give some investors starting stock positions"""
    cursor = conn.cursor()
    cursor.execute("SELECT InvestorID FROM Investor")
    investor_ids = [row[0] for row in cursor.fetchall()]

    cursor.execute("SELECT StockID, Price FROM Stock")
    stocks = cursor.fetchall()

    seeded = 0
    attempts = 0
    while seeded < position_count and attempts < position_count * 5:
        attempts += 1
        investor_id = random.choice(investor_ids)
        stock_id, price = random.choice(stocks)
        quantity = random.randint(5, 100)

        # Check investor balance
        cursor.execute("SELECT AccountBalance FROM Investor WHERE InvestorID = ?", (investor_id,))
        balance = cursor.fetchone()[0]
        cost = quantity * price
        if balance < cost:
            continue

        # Check if they already own this stock
        cursor.execute("SELECT 1 FROM Portfolio WHERE InvestorID = ? AND StockID = ?",
                      (investor_id, stock_id))
        if cursor.fetchone():
            continue

        # Insert portfolio position
        cursor.execute(
            "INSERT INTO Portfolio (InvestorID, StockID, Quantity, AvgBuyPrice) VALUES (?, ?, ?, ?)",
            (investor_id, stock_id, quantity, price)
        )
        # Deduct from balance
        cursor.execute(
            "UPDATE Investor SET AccountBalance = AccountBalance - ? WHERE InvestorID = ?",
            (cost, investor_id)
        )
        seeded += 1

    conn.commit()
    return seeded

def seed_all():
    if DB_TYPE == "mongodb":
        populate_mongodb()
        return

    conn = models.get_db_connection()
    print("Wiping database...")
    wipe_database(conn)

    print("Seeding brokers...")
    seed_brokers(conn)

    print("Seeding companies and stocks...")
    seed_companies_and_stocks(conn)

    print("Seeding investors...")
    seed_investors(conn, count=50)

    print("Seeding initial portfolio positions...")
    seeded = seed_initial_portfolios(conn, position_count=30)

    # Print summary
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM Broker")
    nb = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM Company")
    nc = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM Stock")
    ns = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM Investor")
    ni = cursor.fetchone()[0]
    conn.close()

    print(f"\n✓ Database seeded:")
    print(f"  {nb} brokers | {nc} companies | {ns} stocks | {ni} investors | {seeded} portfolio positions")

# ============================================
# MARKET SIMULATION LOOP
# ============================================

def get_random_investor_and_stocks():
    """Fetch a random investor and the stocks they own"""
    if DB_TYPE == "mongodb":
        db = models.get_db()
        investors = list(db.investors.aggregate([{"$sample": {"size": 1}}]))
        if not investors:
            return None, None, None
        inv = investors[0]
        
        portfolios = db.portfolios.find({"investorId": inv['_id'], "quantity": {"$gt": 0}})
        owned_stock_ids = [str(p['stockId']) for p in portfolios]
        return str(inv['_id']), inv['name'], owned_stock_ids

    conn = models.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT InvestorID, Name FROM Investor ORDER BY RANDOM() LIMIT 1")
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None, None, None

    investor_id = row['InvestorID']
    investor_name = row['Name']

    cursor.execute(
        "SELECT StockID FROM Portfolio WHERE InvestorID = ? AND Quantity > 0",
        (investor_id,)
    )
    owned_stock_ids = [r['StockID'] for r in cursor.fetchall()]

    conn.close()
    return investor_id, investor_name, owned_stock_ids

def get_all_stock_ids():
    if DB_TYPE == "mongodb":
        db = models.get_db()
        stocks = db.stocks.find()
        return [{"StockID": str(s['_id']), "Ticker": s['ticker'], "Price": s['price']} for s in stocks]

    conn = models.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT StockID, Ticker, Price FROM Stock")
    stocks = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return stocks

TRADES_PER_BATCH = 3
BATCH_INTERVAL   = 2.0   # seconds between batches

def execute_one_trade(all_stocks, trade_count):
    """Attempt one trade. Returns updated trade_count."""
    investor_id, investor_name, owned_stock_ids = get_random_investor_and_stocks()
    if not investor_id:
        return trade_count

    # Decide BUY or SELL — force BUY if investor owns nothing
    if not owned_stock_ids:
        trade_type = "BUY"
    else:
        trade_type = "BUY" if random.random() < 0.6 else "SELL"

    if trade_type == "BUY":
        stock = random.choice(all_stocks)
        stock_id = stock['StockID']
        ticker   = stock['Ticker']
        price    = stock['Price']
        quantity = random.randint(1, 50)
    else:
        stock_id = random.choice(owned_stock_ids)
        if DB_TYPE == "mongodb":
            db = models.get_db()
            portfolio = db.portfolios.find_one({"investorId": ObjectId(investor_id), "stockId": ObjectId(stock_id)})
            stock_doc = db.stocks.find_one({"_id": ObjectId(stock_id)})
            if not portfolio or portfolio.get('quantity', 0) == 0:
                return trade_count
            ticker = stock_doc['ticker']
            price = stock_doc['price']
            max_sell = max(1, portfolio['quantity'])
            quantity = max(1, int(max_sell * random.uniform(0.1, 0.5)))
        else:
            conn = models.get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT p.Quantity, s.Ticker, s.Price FROM Portfolio p "
                "JOIN Stock s ON p.StockID = s.StockID "
                "WHERE p.InvestorID = ? AND p.StockID = ?",
                (investor_id, stock_id)
            )
            row = cursor.fetchone()
            conn.close()
            if not row or row['Quantity'] == 0:
                return trade_count

            ticker   = row['Ticker']
            price    = row['Price']
            max_sell = max(1, row['Quantity'])
            quantity = max(1, int(max_sell * random.uniform(0.1, 0.5)))

    success, message, trade_id = models.execute_trade(investor_id, stock_id, quantity, trade_type)

    if success:
        trade_count += 1
        action = "BUY " if trade_type == "BUY" else "SELL"
        print(f"[{action}] {investor_name:<22} → {ticker:<5}  x{quantity:<4}  @ ${price:>8.2f}   trade #{trade_count}")

    return trade_count

def run_simulation():
    print(f"\nStarting market simulation ({TRADES_PER_BATCH} trades every {BATCH_INTERVAL}s)... (Ctrl+C to stop)\n")

    trade_count = 0

    while True:
        try:
            all_stocks = get_all_stock_ids()

            for _ in range(TRADES_PER_BATCH):
                trade_count = execute_one_trade(all_stocks, trade_count)

            time.sleep(BATCH_INTERVAL)

        except KeyboardInterrupt:
            raise
        except Exception as e:
            print(e)
            time.sleep(0.5)
            time.sleep(0.5)

# ============================================
# MAIN
# ============================================

if __name__ == "__main__":
    try:
        seed_all()
        run_simulation()
    except KeyboardInterrupt:
        print("\n\nSimulation stopped.")
        print("Database retains all generated data.")
