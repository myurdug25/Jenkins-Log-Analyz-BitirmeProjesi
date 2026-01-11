/**
 * Trend Analysis Page JavaScript
 */

let trendCharts = {};

function initTrendPage() {
    const history = AppState.analysisHistory || JSON.parse(localStorage.getItem('analysisHistory') || '[]');
    
    if (history.length === 0) {
        document.getElementById('trendEmpty').style.display = 'block';
        document.getElementById('trendContent').style.display = 'none';
        return;
    }
    
    document.getElementById('trendEmpty').style.display = 'none';
    document.getElementById('trendContent').style.display = 'block';
    
    setupFilters(history);
    displayTrends(history);
}

function setupFilters(history) {
    // Date range
    const dates = history.map(h => new Date(h.timestamp)).sort((a, b) => a - b);
    const startDate = document.getElementById('trendDateStart');
    const endDate = document.getElementById('trendDateEnd');
    
    if (startDate && dates.length > 0) {
        startDate.value = dates[0].toISOString().split('T')[0];
        startDate.max = dates[dates.length - 1].toISOString().split('T')[0];
    }
    
    if (endDate && dates.length > 0) {
        endDate.value = dates[dates.length - 1].toISOString().split('T')[0];
        endDate.min = dates[0].toISOString().split('T')[0];
    }
    
    // Category filter
    const categories = [...new Set(history.map(h => h.category))].sort();
    const categoryFilter = document.getElementById('trendCategoryFilter');
    if (categoryFilter) {
        categoryFilter.innerHTML = categories.map(cat => 
            `<option value="${cat}">${cat}</option>`
        ).join('');
    }
    
    // Event listeners
    if (startDate) startDate.addEventListener('change', () => applyTrendFilters(history));
    if (endDate) endDate.addEventListener('change', () => applyTrendFilters(history));
    if (categoryFilter) categoryFilter.addEventListener('change', () => applyTrendFilters(history));
}

function applyTrendFilters(history) {
    const startDate = document.getElementById('trendDateStart')?.value;
    const endDate = document.getElementById('trendDateEnd')?.value;
    const categoryFilter = document.getElementById('trendCategoryFilter');
    const selectedCategories = Array.from(categoryFilter?.selectedOptions || []).map(opt => opt.value);
    
    let filtered = history;
    
    if (startDate) {
        filtered = filtered.filter(h => new Date(h.timestamp) >= new Date(startDate));
    }
    
    if (endDate) {
        filtered = filtered.filter(h => new Date(h.timestamp) <= new Date(endDate + 'T23:59:59'));
    }
    
    if (selectedCategories.length > 0) {
        filtered = filtered.filter(h => selectedCategories.includes(h.category));
    }
    
    displayTrends(filtered);
}

function displayTrends(history) {
    if (history.length === 0) {
        showToast('Filtrelere uygun veri bulunamadı', 'info');
        return;
    }
    
    // Group by date
    const byDate = {};
    history.forEach(h => {
        const date = new Date(h.timestamp).toISOString().split('T')[0];
        if (!byDate[date]) {
            byDate[date] = [];
        }
        byDate[date].push(h);
    });
    
    const dates = Object.keys(byDate).sort();
    
    // Status Trend Chart
    createStatusTrendChart(dates, byDate);
    
    // Confidence Trend Chart
    createConfidenceTrendChart(dates, byDate);
    
    // Category Trend Chart
    createCategoryTrendChart(dates, byDate);
    
    // Statistics
    updateTrendStatistics(history, dates);
}

function createStatusTrendChart(dates, byDate) {
    const ctx = document.getElementById('statusTrendChart');
    if (!ctx) return;
    
    const statuses = ['SUCCESS', 'FAILURE', 'UNSTABLE', 'ABORTED'];
    const datasets = statuses.map(status => ({
        label: status,
        data: dates.map(date => {
            return (byDate[date] || []).filter(h => h.status === status).length;
        }),
        borderWidth: 3,
        tension: 0.4
    }));
    
    datasets[0].borderColor = 'rgba(16, 185, 129, 1)';
    datasets[1].borderColor = 'rgba(239, 68, 68, 1)';
    datasets[2].borderColor = 'rgba(251, 191, 36, 1)';
    datasets[3].borderColor = 'rgba(245, 158, 11, 1)';
    
    if (trendCharts.statusTrend) {
        trendCharts.statusTrend.destroy();
    }
    
    trendCharts.statusTrend = new Chart(ctx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: datasets
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

function createConfidenceTrendChart(dates, byDate) {
    const ctx = document.getElementById('confidenceTrendChart');
    if (!ctx) return;
    
    const avgConfidence = dates.map(date => {
        const items = byDate[date] || [];
        if (items.length === 0) return 0;
        return items.reduce((sum, h) => sum + (h.confidence || 0), 0) / items.length;
    });
    
    if (trendCharts.confidenceTrend) {
        trendCharts.confidenceTrend.destroy();
    }
    
    trendCharts.confidenceTrend = new Chart(ctx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [{
                label: 'Ortalama Güven Skoru',
                data: avgConfidence,
                borderColor: 'rgba(99, 102, 241, 1)',
                backgroundColor: 'rgba(99, 102, 241, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 1,
                    ticks: {
                        callback: function(value) {
                            return (value * 100).toFixed(0) + '%';
                        }
                    }
                }
            }
        }
    });
}

function createCategoryTrendChart(dates, byDate) {
    const ctx = document.getElementById('categoryTrendChart');
    if (!ctx) return;
    
    // Get all categories
    const categories = new Set();
    Object.values(byDate).forEach(items => {
        items.forEach(h => categories.add(h.category || 'Unknown'));
    });
    
    const datasets = Array.from(categories).map((cat, index) => {
        const colors = [
            'rgba(99, 102, 241, 0.8)',
            'rgba(16, 185, 129, 0.8)',
            'rgba(239, 68, 68, 0.8)',
            'rgba(251, 191, 36, 0.8)',
            'rgba(245, 158, 11, 0.8)',
            'rgba(139, 92, 246, 0.8)',
            'rgba(59, 130, 246, 0.8)'
        ];
        
        return {
            label: cat,
            data: dates.map(date => {
                return (byDate[date] || []).filter(h => (h.category || 'Unknown') === cat).length;
            }),
            backgroundColor: colors[index % colors.length],
            borderWidth: 0
        };
    });
    
    if (trendCharts.categoryTrend) {
        trendCharts.categoryTrend.destroy();
    }
    
    trendCharts.categoryTrend = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: dates,
            datasets: datasets
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            },
            scales: {
                x: {
                    stacked: true
                },
                y: {
                    stacked: true,
                    beginAtZero: true
                }
            }
        }
    });
}

function updateTrendStatistics(history, dates) {
    // Daily average
    const dailyAvg = history.length / (dates.length || 1);
    const dailyAvgEl = document.getElementById('dailyAvg');
    if (dailyAvgEl) {
        dailyAvgEl.textContent = dailyAvg.toFixed(1);
    }
    
    // Confidence change
    if (history.length > 1) {
        const firstConf = history[history.length - 1].confidence || 0;
        const lastConf = history[0].confidence || 0;
        const change = lastConf - firstConf;
        const changeEl = document.getElementById('confidenceChange');
        if (changeEl) {
            changeEl.textContent = `${change >= 0 ? '+' : ''}${(change * 100).toFixed(2)}%`;
            changeEl.style.color = change >= 0 ? 'var(--success)' : 'var(--failure)';
        }
    }
    
    // Failure rate
    const failureRate = (history.filter(h => h.status === 'FAILURE').length / history.length) * 100;
    const failureRateEl = document.getElementById('failureRate');
    if (failureRateEl) {
        failureRateEl.textContent = `${failureRate.toFixed(1)}%`;
    }
}

