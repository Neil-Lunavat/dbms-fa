from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from bson.objectid import ObjectId
import sys
import models
import models_mongodb
import json

from flask.json.provider import DefaultJSONProvider

# Custom JSON provider to handle ObjectId serialization
class CustomJSONProvider(DefaultJSONProvider):
    def default(self, o):
        if isinstance(o, ObjectId):
            return str(o)
        return super().default(o)

# Parse --db argument
DB_TYPE = "sql"  # default
if "--db" in sys.argv:
    db_index = sys.argv.index("--db")
    if db_index + 1 < len(sys.argv):
        DB_TYPE = sys.argv[db_index + 1].lower()
        # Remove the --db flag from sys.argv so Flask doesn't complain
        sys.argv.pop(db_index)
        sys.argv.pop(db_index)

# Select appropriate models module
if DB_TYPE == "mongodb":
    models = models_mongodb
    # Initialize MongoDB
    try:
        models.init_db()
        print("✓ Connected to MongoDB")
    except Exception as e:
        print(f"✗ MongoDB connection error: {e}")
        print("  Make sure MongoDB is running on localhost:27017")
        sys.exit(1)
elif DB_TYPE != "sql":
    print(f"Invalid --db option: {DB_TYPE}")
    print("Options: sql, mongodb")
    sys.exit(1)

app = Flask(__name__,
            template_folder='../frontend/templates',
            static_folder='../frontend/static')
app.json = CustomJSONProvider(app)
CORS(app)  # Enable CORS for all routes

# ============================================
# FRONTEND ROUTE
# ============================================

@app.route('/')
def index():
    """Serve the main frontend page"""
    return render_template('index.html')

# ============================================
# STOCK ENDPOINTS
# ============================================

@app.route('/api/stocks', methods=['GET'])
def get_stocks():
    """Get all stocks with current prices"""
    try:
        stocks = models.get_all_stocks()
        return jsonify({
            'success': True,
            'data': stocks,
            'count': len(stocks)
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/stocks/<stock_id>', methods=['GET'])
def get_stock(stock_id):
    """Get specific stock details"""
    try:
        stock = models.get_stock_by_id(stock_id)
        if stock:
            return jsonify({
                'success': True,
                'data': stock
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Stock not found'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/stocks/<stock_id>/history', methods=['GET'])
def get_stock_history(stock_id):
    """Get price history for a stock (from trades)"""
    try:
        limit = request.args.get('limit', 50, type=int)
        history = models.get_stock_history(stock_id, limit)
        return jsonify({
            'success': True,
            'data': history,
            'count': len(history)
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ============================================
# INVESTOR ENDPOINTS
# ============================================

@app.route('/api/investors', methods=['GET', 'POST'])
def investors():
    """Get all investors or create a new investor"""
    if request.method == 'GET':
        try:
            investors = models.get_all_investors()
            return jsonify({
                'success': True,
                'data': investors,
                'count': len(investors)
            }), 200
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500

    elif request.method == 'POST':
        try:
            data = request.get_json()

            # Validate required fields
            required_fields = ['name', 'broker_id']
            for field in required_fields:
                if field not in data:
                    return jsonify({
                        'success': False,
                        'error': f'Missing required field: {field}'
                    }), 400

            name = data['name']
            contact = data.get('contact', '')
            initial_balance = data.get('initial_balance', 10000.0)
            broker_id = data['broker_id']

            investor_id = models.create_investor(name, contact, initial_balance, broker_id)

            if investor_id:
                return jsonify({
                    'success': True,
                    'message': 'Investor created successfully',
                    'investor_id': investor_id
                }), 201
            else:
                return jsonify({
                    'success': False,
                    'error': 'Failed to create investor'
                }), 500
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500

@app.route('/api/investors/<investor_id>', methods=['GET'])
def get_investor(investor_id):
    """Get specific investor details"""
    try:
        investor = models.get_investor_by_id(investor_id)
        if investor:
            return jsonify({
                'success': True,
                'data': investor
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Investor not found'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/investors/<investor_id>/portfolio', methods=['GET'])
def get_investor_portfolio(investor_id):
    """Get investor's portfolio"""
    try:
        portfolio = models.get_investor_portfolio(investor_id)

        # Calculate total portfolio value and P&L
        total_current_value = sum(item['CurrentValue'] for item in portfolio)
        total_invested = sum(item['InvestedAmount'] for item in portfolio)
        total_profit_loss = total_current_value - total_invested
        total_profit_loss_percent = (total_profit_loss / total_invested * 100) if total_invested > 0 else 0

        return jsonify({
            'success': True,
            'data': portfolio,
            'summary': {
                'total_current_value': round(total_current_value, 2),
                'total_invested': round(total_invested, 2),
                'total_profit_loss': round(total_profit_loss, 2),
                'total_profit_loss_percent': round(total_profit_loss_percent, 2)
            }
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ============================================
# TRADE ENDPOINTS
# ============================================

@app.route('/api/trades', methods=['GET', 'POST'])
def trades():
    """Get all trades or execute a new trade"""
    if request.method == 'GET':
        try:
            limit = request.args.get('limit', 100, type=int)
            offset = request.args.get('offset', 0, type=int)
            trades = models.get_all_trades(limit, offset)
            return jsonify({
                'success': True,
                'data': trades,
                'count': len(trades)
            }), 200
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500

    elif request.method == 'POST':
        try:
            data = request.get_json()

            # Validate required fields
            required_fields = ['investor_id', 'stock_id', 'quantity', 'trade_type']
            for field in required_fields:
                if field not in data:
                    return jsonify({
                        'success': False,
                        'error': f'Missing required field: {field}'
                    }), 400

            investor_id = data['investor_id']
            stock_id = data['stock_id']
            quantity = data['quantity']
            trade_type = data['trade_type'].upper()

            # Validate trade type
            if trade_type not in ['BUY', 'SELL']:
                return jsonify({
                    'success': False,
                    'error': 'Invalid trade type. Must be BUY or SELL'
                }), 400

            # Validate quantity
            if quantity <= 0:
                return jsonify({
                    'success': False,
                    'error': 'Quantity must be positive'
                }), 400

            # Execute trade
            success, message, trade_id = models.execute_trade(investor_id, stock_id, quantity, trade_type)

            if success:
                return jsonify({
                    'success': True,
                    'message': message,
                    'trade_id': trade_id
                }), 201
            else:
                return jsonify({
                    'success': False,
                    'error': message
                }), 400

        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500

@app.route('/api/trades/<trade_id>', methods=['GET'])
def get_trade(trade_id):
    """Get specific trade details"""
    try:
        trade = models.get_trade_by_id(trade_id)
        if trade:
            return jsonify({
                'success': True,
                'data': trade
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Trade not found'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ============================================
# BROKER ENDPOINTS
# ============================================

@app.route('/api/brokers', methods=['GET'])
def get_brokers():
    """Get all brokers"""
    try:
        brokers = models.get_all_brokers()
        return jsonify({
            'success': True,
            'data': brokers,
            'count': len(brokers)
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/brokers/<broker_id>', methods=['GET'])
def get_broker(broker_id):
    """Get specific broker details"""
    try:
        broker = models.get_broker_by_id(broker_id)
        if broker:
            return jsonify({
                'success': True,
                'data': broker
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Broker not found'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/brokers/<broker_id>/investors', methods=['GET'])
def get_broker_investors(broker_id):
    """Get all investors for a specific broker"""
    try:
        investors = models.get_broker_investors(broker_id)
        return jsonify({
            'success': True,
            'data': investors,
            'count': len(investors)
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ============================================
# COMPANY ENDPOINTS
# ============================================

@app.route('/api/companies', methods=['GET'])
def get_companies():
    """Get all companies"""
    try:
        companies = models.get_all_companies()
        return jsonify({
            'success': True,
            'data': companies,
            'count': len(companies)
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/companies/<company_id>', methods=['GET'])
def get_company(company_id):
    """Get specific company details"""
    try:
        company = models.get_company_by_id(company_id)
        if company:
            return jsonify({
                'success': True,
                'data': company
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'Company not found'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': 'Endpoint not found'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500

# ============================================
# MAIN
# ============================================

if __name__ == '__main__':
    print(f"Starting Stock Exchange API Server (Database: {DB_TYPE.upper()})...")
    print("API Documentation:")
    print("\nStock Endpoints:")
    print("  GET  /api/stocks")
    print("  GET  /api/stocks/<id>")
    print("  GET  /api/stocks/<id>/history")
    print("\nInvestor Endpoints:")
    print("  GET  /api/investors")
    print("  POST /api/investors")
    print("  GET  /api/investors/<id>")
    print("  GET  /api/investors/<id>/portfolio")
    print("\nTrade Endpoints:")
    print("  GET  /api/trades")
    print("  POST /api/trades")
    print("  GET  /api/trades/<id>")
    print("\nBroker Endpoints:")
    print("  GET  /api/brokers")
    print("  GET  /api/brokers/<id>")
    print("  GET  /api/brokers/<id>/investors")
    print("\nCompany Endpoints:")
    print("  GET  /api/companies")
    print("  GET  /api/companies/<id>")
    print("\nServer running on http://localhost:5000")

    app.run(debug=True, host='0.0.0.0', port=5000)
