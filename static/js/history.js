/**
 * History Page JavaScript
 */

let filteredHistory = [];

function initHistoryPage() {
    loadHistory();
    setupFilters();
}

function loadHistory() {
    const history = AppState.analysisHistory || JSON.parse(localStorage.getItem('analysisHistory') || '[]');
    
    if (history.length === 0) {
        document.getElementById('historyEmpty').style.display = 'block';
        document.getElementById('historyContent').style.display = 'none';
        return;
    }
    
    document.getElementById('historyEmpty').style.display = 'none';
    document.getElementById('historyContent').style.display = 'block';
    
    filteredHistory = history;
    updateCategoryFilter(history);
    displayHistory(history);
}

function setupFilters() {
    const statusFilter = document.getElementById('historyStatusFilter');
    const categoryFilter = document.getElementById('historyCategoryFilter');
    
    if (statusFilter) {
        statusFilter.addEventListener('change', applyFilters);
    }
    
    if (categoryFilter) {
        categoryFilter.addEventListener('change', applyFilters);
    }
}

function updateCategoryFilter(history) {
    const categoryFilter = document.getElementById('historyCategoryFilter');
    if (!categoryFilter) return;
    
    const categories = [...new Set(history.map(h => h.category))].sort();
    categoryFilter.innerHTML = '<option value="all">Tümü</option>' + 
        categories.map(cat => `<option value="${cat}">${cat}</option>`).join('');
}

function applyFilters() {
    const statusFilter = document.getElementById('historyStatusFilter')?.value || 'all';
    const categoryFilter = document.getElementById('historyCategoryFilter')?.value || 'all';
    
    let filtered = AppState.analysisHistory || [];
    
    if (statusFilter !== 'all') {
        filtered = filtered.filter(h => h.status === statusFilter);
    }
    
    if (categoryFilter !== 'all') {
        filtered = filtered.filter(h => h.category === categoryFilter);
    }
    
    filteredHistory = filtered;
    displayHistory(filtered);
}

function displayHistory(history) {
    const container = document.getElementById('historyList');
    const countEl = document.getElementById('historyCount');
    
    if (!container) return;
    
    if (countEl) {
        countEl.textContent = `${history.length} analiz`;
    }
    
    if (history.length === 0) {
        container.innerHTML = '<div class="info-badge"><i class="fas fa-info-circle"></i> Filtrelere uygun analiz bulunamadı</div>';
        return;
    }
    
    container.innerHTML = history.map((analysis, index) => {
        const timestamp = new Date(analysis.timestamp);
        const statusColors = {
            'SUCCESS': 'success',
            'FAILURE': 'failure',
            'UNSTABLE': 'warning',
            'ABORTED': 'warning'
        };
        
        const statusEmoji = {
            'SUCCESS': '🟢',
            'FAILURE': '🔴',
            'UNSTABLE': '🟡',
            'ABORTED': '🟠'
        };
        
        return `
            <div class="history-item card">
                <div class="card-body">
                    <div class="history-header">
                        <div class="history-info">
                            <span class="history-emoji">${statusEmoji[analysis.status] || '⚪'}</span>
                            <div>
                                <h3>${timestamp.toLocaleString('tr-TR')}</h3>
                                <div class="history-badges">
                                    <span class="status-badge status-${statusColors[analysis.status] || 'unknown'}">${analysis.status}</span>
                                    <span class="category-badge">${analysis.category || 'Unknown'}</span>
                                    ${analysis.job_name ? `<span class="job-badge">${analysis.job_name} #${analysis.build_number}</span>` : ''}
                                </div>
                            </div>
                        </div>
                        <div class="history-actions">
                            <button class="btn btn-primary btn-sm" onclick="viewHistoryDetails(${index})">
                                <i class="fas fa-eye"></i>
                                <span>Detayları Gör</span>
                            </button>
                            <button class="btn btn-secondary btn-sm" onclick="deleteHistoryItem(${index})">
                                <i class="fas fa-trash"></i>
                                <span>Sil</span>
                            </button>
                        </div>
                    </div>
                    <div class="history-metrics">
                        <div class="metric-mini">
                            <i class="fas fa-exclamation-triangle"></i>
                            <span>${analysis.total_errors || 0} Hata</span>
                        </div>
                        <div class="metric-mini">
                            <i class="fas fa-star"></i>
                            <span>${(analysis.confidence * 100).toFixed(1)}% Güven</span>
                        </div>
                    </div>
                    <div class="history-preview">
                        <pre class="log-preview-small">${analysis.log_preview || 'Log önizleme yok'}</pre>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function viewHistoryDetails(index) {
    const history = filteredHistory[index];
    if (!history || !history.results) {
        showToast('Detaylar bulunamadı', 'warning');
        return;
    }
    
    // Ana sayfaya git ve sonuçları göster
    loadPage('home');
    setTimeout(() => {
        // Log içeriğini geri yükle
        if (history.log_preview) {
            const textInput = document.getElementById('logTextarea');
            const useTextInput = document.getElementById('useTextInput');
            const textInputContainer = document.getElementById('textInputContainer');
            
            if (textInput && useTextInput && textInputContainer) {
                useTextInput.checked = true;
                textInputContainer.style.display = 'block';
                textInput.value = history.log_preview;
            }
        }
        
        // Sonuçları göster
        if (typeof displayResults === 'function') {
            displayResults(history.results);
        } else {
            // Eğer displayResults henüz yüklenmediyse, script'i yükle
            const script = document.createElement('script');
            script.src = '/static/js/analysis.js';
            script.onload = () => {
                if (typeof displayResults === 'function') {
                    displayResults(history.results);
                }
            };
            document.head.appendChild(script);
        }
    }, 800);
}

function deleteHistoryItem(index) {
    if (!confirm('Bu analizi silmek istediğinize emin misiniz?')) {
        return;
    }
    
    const history = AppState.analysisHistory;
    const itemToDelete = filteredHistory[index];
    
    const globalIndex = history.findIndex(h => 
        h.timestamp === itemToDelete.timestamp && 
        h.status === itemToDelete.status
    );
    
    if (globalIndex !== -1) {
        history.splice(globalIndex, 1);
        AppState.analysisHistory = history;
        localStorage.setItem('analysisHistory', JSON.stringify(history));
        updateQuickStats();
        loadHistory();
        showToast('Analiz silindi', 'success');
    }
}

// Export functions
window.viewHistoryDetails = viewHistoryDetails;
window.deleteHistoryItem = deleteHistoryItem;

