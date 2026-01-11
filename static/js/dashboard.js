/**
 * Dashboard Page JavaScript
 */

let dashboardCharts = {};

function initDashboardPage() {
    const history = AppState.analysisHistory || JSON.parse(localStorage.getItem('analysisHistory') || '[]');
    
    if (history.length === 0) {
        document.getElementById('dashboardEmpty').style.display = 'block';
        document.getElementById('dashboardContent').style.display = 'none';
        return;
    }
    
    document.getElementById('dashboardEmpty').style.display = 'none';
    document.getElementById('dashboardContent').style.display = 'block';
    
    displayDashboard(history);
}

function displayDashboard(history) {
    // Metrics
    const total = history.length;
    const success = history.filter(h => h.status === 'SUCCESS').length;
    const failure = history.filter(h => h.status === 'FAILURE').length;
    const avgConfidence = history.reduce((sum, h) => sum + (h.confidence || 0), 0) / total;
    
    const totalEl = document.getElementById('dashboardTotal');
    const successEl = document.getElementById('dashboardSuccess');
    const failureEl = document.getElementById('dashboardFailure');
    const confidenceEl = document.getElementById('dashboardConfidence');
    
    if (totalEl) totalEl.textContent = total;
    if (successEl) successEl.textContent = `${success} (${((success/total)*100).toFixed(1)}%)`;
    if (failureEl) failureEl.textContent = `${failure} (${((failure/total)*100).toFixed(1)}%)`;
    if (confidenceEl) confidenceEl.textContent = `${(avgConfidence * 100).toFixed(1)}%`;
    
    // Status Distribution Chart
    createStatusChart(history);
    
    // Category Distribution Chart
    createCategoryChart(history);
    
    // Export buttons
    setupExportButtons(history);
}

function createStatusChart(history) {
    const ctx = document.getElementById('statusDistributionChart');
    if (!ctx) return;
    
    const statusCounts = {};
    history.forEach(h => {
        statusCounts[h.status] = (statusCounts[h.status] || 0) + 1;
    });
    
    if (dashboardCharts.status) {
        dashboardCharts.status.destroy();
    }
    
    dashboardCharts.status = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: Object.keys(statusCounts),
            datasets: [{
                data: Object.values(statusCounts),
                backgroundColor: [
                    'rgba(16, 185, 129, 0.8)',
                    'rgba(239, 68, 68, 0.8)',
                    'rgba(251, 191, 36, 0.8)',
                    'rgba(245, 158, 11, 0.8)',
                    'rgba(99, 102, 241, 0.8)'
                ],
                borderWidth: 2,
                borderColor: '#ffffff'
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 20,
                        font: {
                            size: 14,
                            weight: '600'
                        }
                    }
                }
            }
        }
    });
}

function createCategoryChart(history) {
    const ctx = document.getElementById('categoryDistributionChart');
    if (!ctx) return;
    
    const categoryCounts = {};
    history.forEach(h => {
        const cat = h.category || 'Unknown';
        categoryCounts[cat] = (categoryCounts[cat] || 0) + 1;
    });
    
    // Top 10 kategorileri al
    const sorted = Object.entries(categoryCounts)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10);
    
    if (dashboardCharts.category) {
        dashboardCharts.category.destroy();
    }
    
    dashboardCharts.category = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: sorted.map(([cat]) => cat),
            datasets: [{
                label: 'Kategori',
                data: sorted.map(([, count]) => count),
                backgroundColor: 'rgba(99, 102, 241, 0.8)',
                borderColor: 'rgba(99, 102, 241, 1)',
                borderWidth: 2,
                borderRadius: 8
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
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

function setupExportButtons(history) {
    const csvBtn = document.getElementById('exportCSVBtn');
    const jsonBtn = document.getElementById('exportJSONBtn');
    
    if (csvBtn) {
        csvBtn.addEventListener('click', () => exportData(history, 'csv'));
    }
    
    if (jsonBtn) {
        jsonBtn.addEventListener('click', () => exportData(history, 'json'));
    }
}

function exportData(history, format) {
    if (history.length === 0) {
        showToast('Export edilecek veri yok', 'warning');
        return;
    }
    
    try {
        // Prepare data
        const exportData = history.map(h => ({
            timestamp: h.timestamp,
            status: h.status,
            category: h.category || 'Unknown',
            total_errors: h.total_errors || 0,
            confidence: h.confidence || 0,
            job_name: h.job_name || '',
            build_number: h.build_number || ''
        }));
        
        if (format === 'csv') {
            // Convert to CSV
            const headers = Object.keys(exportData[0]);
            const csv = [
                headers.join(','),
                ...exportData.map(row => headers.map(header => `"${row[header] || ''}"`).join(','))
            ].join('\n');
            
            const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `analiz_sonuclari_${new Date().toISOString().split('T')[0]}.csv`;
            a.click();
            URL.revokeObjectURL(url);
        } else {
            // JSON
            const json = JSON.stringify(exportData, null, 2);
            const blob = new Blob([json], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `analiz_sonuclari_${new Date().toISOString().split('T')[0]}.json`;
            a.click();
            URL.revokeObjectURL(url);
        }
        
        showToast(`✅ ${format.toUpperCase()} export başarılı!`, 'success');
    } catch (error) {
        showToast(`❌ Export hatası: ${error.message}`, 'error');
    }
}

