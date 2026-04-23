// ============================================
// STATE
// ============================================
const state = {
    investors: [],
    stocks: [],
    selectedInvestorId: null,
    selectedStockId: null,
    tradeType: 'BUY',
    lastStockPrices: {},   // { stockId: price } — used to detect up/down
    sortCol: null,
    sortDir: 1,
};

// ============================================
// UTILS
// ============================================
const fmt = {
    currency: v => v == null ? '—' : '$' + Number(v).toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ','),
    pct:      v => v == null ? '—' : (v >= 0 ? '+' : '') + Number(v).toFixed(2) + '%',
    num:      v => v == null ? '—' : Number(v).toLocaleString(),
    time:     v => v ? new Date(v).toLocaleTimeString() : '—',
};

function el(id) { return document.getElementById(id); }

// ============================================
// CLOCK
// ============================================
function updateClock() {
    const now = new Date();
    el('clock').textContent = now.toLocaleTimeString([], { hour12: false });
}
setInterval(updateClock, 1000);
updateClock();

// ============================================
// LOAD INVESTORS
// ============================================
async function loadInvestors() {
    try {
        const res = await fetch('/api/investors');
        const data = await res.json();
        if (!data.success) return;
        state.investors = data.data;

        const sel1 = el('investor-select');
        const sel2 = el('portfolio-investor-select');

        const prevVal1 = sel1.value;
        const prevVal2 = sel2.value;

        [sel1, sel2].forEach(sel => {
            sel.innerHTML = '<option value="">— Select Investor —</option>';
            state.investors.forEach(inv => {
                const opt = document.createElement('option');
                opt.value = inv.InvestorID;
                opt.textContent = `${inv.Name} (${inv.BrokerName})`;
                sel.appendChild(opt);
            });
        });

        // Restore previous selections
        if (prevVal1) sel1.value = prevVal1;
        if (prevVal2) sel2.value = prevVal2;
    } catch (e) { /* silent */ }
}

// ============================================
// LOAD STOCKS
// ============================================
async function loadStocks() {
    try {
        const res = await fetch('/api/stocks');
        const data = await res.json();
        if (!data.success) return;

        // Detect price changes
        const newPrices = {};
        data.data.forEach(s => { newPrices[s.StockID] = s.Price; });

        renderStockTable(data.data);

        // Update stock prices state after rendering
        state.lastStockPrices = newPrices;
        state.stocks = data.data;

        // Refresh stock dropdown
        const sel = el('stock-select');
        const prev = sel.value;
        sel.innerHTML = '<option value="">— Select Stock —</option>';
        data.data.forEach(s => {
            const opt = document.createElement('option');
            opt.value = s.StockID;
            opt.textContent = `${s.Ticker} — ${s.CompanyName}`;
            sel.appendChild(opt);
        });
        if (prev) sel.value = prev;

        updateCostSummary();
    } catch (e) { /* silent */ }
}

// ============================================
// STOCK TABLE
// ============================================
function renderStockTable(stocks) {
    const tbody = el('stock-tbody');
    if (!stocks.length) {
        tbody.innerHTML = '<tr class="empty-row"><td colspan="6">No stocks found. Run the simulator first.</td></tr>';
        return;
    }

    tbody.innerHTML = stocks.map(s => {
        const prev = state.lastStockPrices[s.StockID];
        let changeClass = '';
        let changeStr = '—';

        if (prev != null && prev !== s.Price) {
            const pct = ((s.Price - prev) / prev) * 100;
            changeClass = pct >= 0 ? 'up' : 'down';
            changeStr = fmt.pct(pct);
        }

        return `
            <tr>
                <td class="ticker">${s.Ticker}</td>
                <td>${s.CompanyName}</td>
                <td>${s.Sector}</td>
                <td class="num">${fmt.currency(s.Price)}</td>
                <td class="num ${changeClass}">${changeStr}</td>
                <td class="num">${fmt.num(s.TotalShares)}</td>
            </tr>`;
    }).join('');
}

// ============================================
// TRADING PANEL
// ============================================
el('investor-select').addEventListener('change', function () {
    state.selectedInvestorId = this.value || null;
    // Sync portfolio selector
    el('portfolio-investor-select').value = this.value;
    updateInvestorBalance();
    loadPortfolio();
});

el('stock-select').addEventListener('change', function () {
    state.selectedStockId = this.value || null;
    updateCostSummary();
});

el('quantity-input').addEventListener('input', updateCostSummary);

document.querySelectorAll('.toggle-btn').forEach(btn => {
    btn.addEventListener('click', function () {
        document.querySelectorAll('.toggle-btn').forEach(b => b.classList.remove('active'));
        this.classList.add('active');
        state.tradeType = this.dataset.type;
        updateCostSummary();
    });
});

async function updateInvestorBalance() {
    const id = state.selectedInvestorId;
    if (!id) {
        el('balance-display').textContent = '—';
        return;
    }
    try {
        const res = await fetch(`/api/investors/${id}`);
        const data = await res.json();
        if (data.success) {
            el('balance-display').textContent = fmt.currency(data.data.AccountBalance);
        }
    } catch (e) { /* silent */ }
}

function updateCostSummary() {
    const qty = parseInt(el('quantity-input').value) || 0;
    const stock = state.stocks.find(s => s.StockID == state.selectedStockId);

    if (!stock || qty <= 0) {
        el('price-display').textContent = '—';
        el('subtotal-display').textContent = '—';
        el('commission-display').textContent = '—';
        el('total-display').textContent = '—';
        return;
    }

    // Find commission rate from selected investor's broker
    const investor = state.investors.find(i => i.InvestorID == state.selectedInvestorId);
    const commissionRate = investor ? (investor.CommissionRate || 1.0) : 1.0;

    const price = stock.Price;
    const subtotal = qty * price;
    const commission = subtotal * (commissionRate / 100);
    const total = subtotal + commission;

    el('price-display').textContent = fmt.currency(price);
    el('subtotal-display').textContent = fmt.currency(subtotal);
    el('commission-display').textContent = fmt.currency(commission);
    el('total-display').textContent = fmt.currency(total);
}

el('execute-btn').addEventListener('click', async function () {
    const investorId = state.selectedInvestorId;
    const stockId = state.selectedStockId;
    const quantity = parseInt(el('quantity-input').value);

    el('trade-alert').className = 'alert';
    el('trade-alert').textContent = '';

    if (!investorId || !stockId || !quantity || quantity <= 0) {
        showAlert('trade-alert', 'error', 'Please fill in all fields.');
        return;
    }

    this.disabled = true;
    this.textContent = 'Executing...';

    try {
        const res = await fetch('/api/trades', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                investor_id: parseInt(investorId),
                stock_id: parseInt(stockId),
                quantity: quantity,
                trade_type: state.tradeType,
            }),
        });
        const data = await res.json();

        if (data.success) {
            showAlert('trade-alert', 'success', `Trade #${data.trade_id} executed. ${data.message}`);
            el('quantity-input').value = '';
            updateInvestorBalance();
            loadPortfolio();
            loadTrades();
        } else {
            showAlert('trade-alert', 'error', data.error);
        }
    } catch (e) {
        showAlert('trade-alert', 'error', 'Network error. Is the server running?');
    } finally {
        this.disabled = false;
        this.textContent = 'Execute Trade';
    }
});

function showAlert(id, type, msg) {
    const a = el(id);
    a.className = `alert ${type}`;
    a.textContent = msg;
    setTimeout(() => { a.className = 'alert'; a.textContent = ''; }, 5000);
}

// ============================================
// PORTFOLIO
// ============================================
el('portfolio-investor-select').addEventListener('change', function () {
    state.selectedInvestorId = this.value || null;
    // Sync trade panel selector
    el('investor-select').value = this.value;
    updateInvestorBalance();
    loadPortfolio();
});

async function loadPortfolio() {
    const id = el('portfolio-investor-select').value;
    const tbody = el('portfolio-tbody');

    if (!id) {
        tbody.innerHTML = '<tr class="empty-row"><td colspan="7">Select an investor above.</td></tr>';
        el('pf-value').textContent   = '—';
        el('pf-invested').textContent = '—';
        el('pf-pl').textContent      = '—';
        el('pf-pl-pct').textContent  = '—';
        return;
    }

    try {
        const res = await fetch(`/api/investors/${id}/portfolio`);
        const data = await res.json();
        if (!data.success) return;

        const { data: portfolio, summary } = data;

        if (!portfolio.length) {
            tbody.innerHTML = '<tr class="empty-row"><td colspan="7">No holdings found.</td></tr>';
        } else {
            tbody.innerHTML = portfolio.map(p => {
                const plClass = p.ProfitLoss >= 0 ? 'up' : 'down';
                return `
                    <tr>
                        <td class="ticker">${p.Ticker}</td>
                        <td>${p.CompanyName}</td>
                        <td class="num">${fmt.num(p.Quantity)}</td>
                        <td class="num">${fmt.currency(p.AvgBuyPrice)}</td>
                        <td class="num">${fmt.currency(p.CurrentPrice)}</td>
                        <td class="num ${plClass}">${fmt.currency(p.ProfitLoss)}</td>
                        <td class="num ${plClass}">${fmt.pct(p.ProfitLossPercent)}</td>
                    </tr>`;
            }).join('');
        }

        // Summary boxes
        const plClass = summary.total_profit_loss >= 0 ? 'up' : 'down';
        el('pf-value').textContent    = fmt.currency(summary.total_current_value);
        el('pf-invested').textContent = fmt.currency(summary.total_invested);
        el('pf-pl').className         = `s-value ${plClass}`;
        el('pf-pl').textContent       = fmt.currency(summary.total_profit_loss);
        el('pf-pl-pct').className     = `s-value ${plClass}`;
        el('pf-pl-pct').textContent   = fmt.pct(summary.total_profit_loss_percent);
    } catch (e) { /* silent */ }
}

// ============================================
// TRADE HISTORY
// ============================================
async function loadTrades() {
    try {
        const res = await fetch('/api/trades?limit=50');
        const data = await res.json();
        if (!data.success) return;

        const tbody = el('trades-tbody');
        if (!data.data.length) {
            tbody.innerHTML = '<tr class="empty-row"><td colspan="7">No trades yet. Run the simulator.</td></tr>';
            return;
        }

        tbody.innerHTML = data.data.map(t => {
            const badge = t.TradeType === 'BUY'
                ? '<span class="badge-buy">BUY</span>'
                : '<span class="badge-sell">SELL</span>';
            return `
                <tr>
                    <td>${fmt.time(t.Timestamp)}</td>
                    <td>${t.InvestorName}</td>
                    <td class="ticker">${t.Ticker}</td>
                    <td>${badge}</td>
                    <td class="num">${fmt.num(t.Quantity)}</td>
                    <td class="num">${fmt.currency(t.Price)}</td>
                    <td class="num">${fmt.currency(t.TotalAmount)}</td>
                </tr>`;
        }).join('');
    } catch (e) { /* silent */ }
}

// ============================================
// AUTO REFRESH
// ============================================
async function refreshAll() {
    await loadStocks();
}

// Stocks refresh every 2 seconds
setInterval(refreshAll, 2000);

// Trades refresh every 3 seconds
setInterval(loadTrades, 3000);

// Investors and portfolio refresh every 5 seconds
setInterval(() => {
    loadInvestors();
    if (el('portfolio-investor-select').value) loadPortfolio();
}, 5000);

// ============================================
// INITIAL LOAD
// ============================================
(async function init() {
    await loadInvestors();
    await loadStocks();
    await loadTrades();
})();
