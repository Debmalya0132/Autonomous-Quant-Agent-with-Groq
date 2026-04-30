let currentChart = null;

function fillQuery(text) {
    document.getElementById('query-input').value = text;
    document.getElementById('query-input').focus();
}

let isDeployMode = false;

document.getElementById('deploy-btn').addEventListener('click', () => {
    isDeployMode = true;
    document.getElementById('submit-btn').click();
});

document.getElementById('query-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const query = document.getElementById('query-input').value;
    if (!query) return;

    // UI State: Loading
    document.getElementById('loading-state').classList.remove('hidden');
    document.getElementById('results-dashboard').classList.add('hidden');
    document.getElementById('error-state').classList.add('hidden');
    document.getElementById('submit-btn').disabled = true;
    document.getElementById('submit-btn').innerText = 'Running...';

    const endpoint = isDeployMode ? '/deploy' : '/run';
    isDeployMode = false; // reset flag

    try {
        const response = await fetch(endpoint, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query })
        });

        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.detail || 'An error occurred during backtesting.');
        }

        if (data.status === 'approved') {
            renderSuccess(data.strategy, data.execution);
        } else {
            renderError(data);
        }

    } catch (error) {
        document.getElementById('error-title').innerText = 'System Error';
        document.getElementById('error-message').innerText = error.message;
        document.getElementById('error-state').classList.remove('hidden');
    } finally {
        document.getElementById('loading-state').classList.add('hidden');
        document.getElementById('submit-btn').disabled = false;
        document.getElementById('submit-btn').innerText = 'Run Backtest';
    }
});

function renderSuccess(strategy, execution) {
    const hyp = strategy.hypothesis;
    const m = strategy.metrics;

    // Text
    document.getElementById('res-strategy-title').innerText = `${hyp.strategy_type.replace('_', ' ').toUpperCase()} on ${hyp.symbol}`;
    document.getElementById('res-description').innerText = strategy.description;

    // Metrics
    document.getElementById('val-sharpe').innerText = m.sharpe.toFixed(2);
    document.getElementById('val-cagr').innerText = (m.cagr * 100).toFixed(2) + '%';
    
    const dd = document.getElementById('val-drawdown');
    dd.innerText = (m.max_drawdown * 100).toFixed(2) + '%';
    dd.className = 'value ' + (m.max_drawdown < -0.2 ? 'bad' : '');

    document.getElementById('val-winrate').innerText = (m.win_rate * 100).toFixed(1) + '%';
    document.getElementById('val-trades').innerText = m.total_trades;

    // Show Dashboard
    document.getElementById('results-dashboard').classList.remove('hidden');

    // Show Execution Card if data exists
    const execCard = document.getElementById('execution-card');
    if (execution) {
        document.getElementById('exec-message').innerText = execution.message;
        execCard.classList.remove('hidden');
    } else {
        execCard.classList.add('hidden');
    }

    // Render Chart
    renderChart(strategy.equity_curve);
}

function renderError(data) {
    document.getElementById('error-title').innerText = 'Strategy Rejected ❌';
    document.getElementById('error-message').innerText = data.reason;
    
    let historyHtml = '<strong>History:</strong><br>';
    data.history.forEach(h => {
        if (h.metrics) {
            historyHtml += `Attempt ${h.attempt}: ${h.hypothesis.strategy_type} on ${h.hypothesis.symbol} → Sharpe ${h.metrics.sharpe.toFixed(2)}<br>`;
        }
    });
    document.getElementById('error-history').innerHTML = historyHtml;
    
    document.getElementById('error-state').classList.remove('hidden');
}

function renderChart(curveData) {
    const ctx = document.getElementById('equityChart').getContext('2d');
    
    if (currentChart) {
        currentChart.destroy();
    }

    // Generate pseudo-labels (Day 1, Day 2...)
    const labels = Array.from({length: curveData.length}, (_, i) => `Day ${i}`);

    currentChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Equity Multiplier',
                data: curveData,
                borderColor: '#6C5CE7',
                backgroundColor: 'rgba(108, 92, 231, 0.1)',
                borderWidth: 2,
                pointRadius: 0,
                fill: true,
                tension: 0.1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                intersect: false,
                mode: 'index',
            },
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: { display: false },
                y: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#8B949E' }
                }
            }
        }
    });
}
