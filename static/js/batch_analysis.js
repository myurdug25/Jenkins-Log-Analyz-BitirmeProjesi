/**
 * Batch Analysis Page JavaScript
 */

let batchResults = [];
let batchCharts = {};

function initBatchAnalysisPage() {
    checkJenkinsConnection();
    setupEventListeners();
    loadJobOptions();
}

function checkJenkinsConnection() {
    const sessionId = AppState.jenkinsSessionId || localStorage.getItem('jenkinsSessionId');
    
    if (!sessionId) {
        document.getElementById('batchNotConnected').style.display = 'block';
        document.getElementById('batchContent').style.display = 'none';
        return;
    }
    
    AppState.jenkinsSessionId = sessionId;
    document.getElementById('batchNotConnected').style.display = 'none';
    document.getElementById('batchContent').style.display = 'block';
}

function setupEventListeners() {
    const startBtn = document.getElementById('startBatchBtn');
    const exportBtn = document.getElementById('exportBatchBtn');
    
    if (startBtn) {
        startBtn.addEventListener('click', startBatchAnalysis);
    }
    
    if (exportBtn) {
        exportBtn.addEventListener('click', exportBatchResults);
    }
}

async function loadJobOptions() {
    try {
        const result = await apiCall(`/jenkins/jobs?session_id=${AppState.jenkinsSessionId}`);
        
        if (result.success && result.jobs) {
            const select = document.getElementById('batchJobSelect');
            if (select) {
                select.innerHTML = '<option value="">Job seçin...</option>' + 
                    result.jobs.map(job => `<option value="${job.name}">${job.name}</option>`).join('');
            }
        }
    } catch (error) {
        console.error('Error loading jobs:', error);
    }
}

async function startBatchAnalysis() {
    const jobName = document.getElementById('batchJobSelect')?.value;
    const buildCount = parseInt(document.getElementById('buildCount')?.value || 10);
    
    if (!jobName) {
        showToast('Lütfen bir job seçin', 'warning');
        return;
    }
    
    showLoading('Build listesi yükleniyor...');
    
    try {
        // Build listesini çek
        const buildsResult = await apiCall(`/jenkins/builds?session_id=${AppState.jenkinsSessionId}&job_name=${encodeURIComponent(jobName)}&limit=${buildCount}`);
        
        if (!buildsResult.success || !buildsResult.builds || buildsResult.builds.length === 0) {
            throw new Error('Build bulunamadı');
        }
        
        const builds = buildsResult.builds;
        hideLoading();
        
        // Progress göster
        const progressCard = document.createElement('div');
        progressCard.className = 'card progress-card';
        progressCard.innerHTML = `
            <div class="card-body">
                <div class="progress-info">
                    <p class="progress-text" id="batchProgressText">Analiz başlıyor...</p>
                    <div class="progress-bar">
                        <div class="progress-fill" id="batchProgressFill"></div>
                    </div>
                </div>
            </div>
        `;
        document.getElementById('batchContent').appendChild(progressCard);
        
        // Her build için log çek ve analiz et
        const results = [];
        const progressText = document.getElementById('batchProgressText');
        const progressFill = document.getElementById('batchProgressFill');
        
        for (let i = 0; i < builds.length; i++) {
            const build = builds[i];
            
            if (progressText) {
                progressText.textContent = `Analiz ediliyor: Build #${build.number} (${i + 1}/${builds.length})`;
            }
            if (progressFill) {
                progressFill.style.width = `${((i + 1) / builds.length) * 100}%`;
            }
            
            try {
                // Log çek
                const logResult = await apiCall(`/jenkins/log?session_id=${AppState.jenkinsSessionId}&job_name=${encodeURIComponent(jobName)}&build_number=${build.number}`);
                
                if (logResult.success && logResult.log_content) {
                    // Analiz et - job_name parametresini ekle
                    const analysisResult = await apiCall('/analyze', {
                        method: 'POST',
                        body: JSON.stringify({
                            log_content: logResult.log_content,
                            job_name: jobName  // Job adını ekle
                        })
                    });
                    
                    if (analysisResult.success) {
                        results.push({
                            build_number: build.number,
                            build_date: build.date,
                            build_result: build.result,
                            status: analysisResult.results.status,
                            category: analysisResult.results.category || 'Unknown',
                            category_reason: analysisResult.results.category_reason || '',
                            confidence: analysisResult.results.confidence,
                            total_errors: analysisResult.results.total_errors || 0,
                            errors: analysisResult.results.errors || [],
                            error_types: analysisResult.results.error_types || {}
                        });
                    }
                }
            } catch (error) {
                console.error(`Build #${build.number} analiz edilemedi:`, error);
            }
        }
        
        // Progress card'ı kaldır
        progressCard.remove();
        
        if (results.length > 0) {
            batchResults = results;
            displayBatchResults(results);
            showToast(`✅ ${results.length} build analiz edildi!`, 'success');
        } else {
            showToast('Hiçbir build analiz edilemedi', 'error');
        }
        
    } catch (error) {
        hideLoading();
        showToast(`❌ Batch analiz hatası: ${error.message}`, 'error');
    }
}

function displayBatchResults(results) {
    const resultsDiv = document.getElementById('batchResults');
    if (!resultsDiv) return;
    
    resultsDiv.style.display = 'block';
    
    // Metrics
    const metricsDiv = document.getElementById('batchMetrics');
    if (metricsDiv) {
        const total = results.length;
        const failure = results.filter(r => r.status === 'FAILURE').length;
        const avgConfidence = results.reduce((sum, r) => sum + r.confidence, 0) / total;
        const totalErrors = results.reduce((sum, r) => sum + r.total_errors, 0);
        
        metricsDiv.innerHTML = `
            <div class="metric-card">
                <div class="metric-icon">
                    <i class="fas fa-list"></i>
                </div>
                <div class="metric-content">
                    <span class="metric-label">Toplam Build</span>
                    <span class="metric-value">${total}</span>
                </div>
            </div>
            <div class="metric-card">
                <div class="metric-icon" style="background: linear-gradient(135deg, var(--failure) 0%, var(--failure-dark) 100%);">
                    <i class="fas fa-times-circle"></i>
                </div>
                <div class="metric-content">
                    <span class="metric-label">Başarısız</span>
                    <span class="metric-value">${failure} (${((failure/total)*100).toFixed(1)}%)</span>
                </div>
            </div>
            <div class="metric-card">
                <div class="metric-icon">
                    <i class="fas fa-star"></i>
                </div>
                <div class="metric-content">
                    <span class="metric-label">Ortalama Güven</span>
                    <span class="metric-value">${(avgConfidence * 100).toFixed(1)}%</span>
                </div>
            </div>
            <div class="metric-card">
                <div class="metric-icon">
                    <i class="fas fa-exclamation-triangle"></i>
                </div>
                <div class="metric-content">
                    <span class="metric-label">Toplam Hata</span>
                    <span class="metric-value">${totalErrors}</span>
                </div>
            </div>
        `;
    }
    
    // Table - Detaylı bilgilerle
    const tableBody = document.querySelector('#batchResultsTable tbody');
    if (tableBody) {
        tableBody.innerHTML = results.map((r, idx) => {
            const categoryReason = r.category_reason || '';
            const errors = r.errors || [];
            const errorDetails = errors.length > 0 ? errors.map((err, errIdx) => {
                const matchedLines = err.matched_lines || [];
                const matchedPatterns = err.matched_patterns || [];
                const detailedReason = err.detailed_reason || '';
                return `
                    <div style="margin: 10px 0; padding: 10px; background: #f9f9f9; border-radius: 5px; border-left: 3px solid var(--primary);">
                        <strong>Hata ${errIdx + 1}:</strong> ${err.type || 'Bilinmeyen'} (${err.count || 0} adet)
                        ${matchedLines.length > 0 ? `<br><small>📍 Satırlar: ${matchedLines.slice(0, 5).join(', ')}${matchedLines.length > 5 ? '...' : ''}</small>` : ''}
                        ${matchedPatterns.length > 0 ? `<br><small>🔍 Pattern'ler: ${matchedPatterns.slice(0, 2).map(p => p.length > 40 ? p.substring(0, 40) + '...' : p).join(', ')}</small>` : ''}
                        ${detailedReason ? `<br><small style="color: #666;">${detailedReason.substring(0, 150)}${detailedReason.length > 150 ? '...' : ''}</small>` : ''}
                    </div>
                `;
            }).join('') : '<div style="color: #999; font-style: italic;">Hata detayı yok</div>';
            
            return `
                <tr>
                    <td>${r.build_number}</td>
                    <td>${r.build_date}</td>
                    <td><span class="status-badge status-${r.status.toLowerCase()}">${r.status}</span></td>
                    <td>
                        <div>
                            <strong>${r.category}</strong>
                            ${categoryReason ? `<br><small style="color: #666; font-size: 0.85em; display: block; margin-top: 5px; padding: 5px; background: #f0f0f0; border-radius: 3px;">📌 ${categoryReason.substring(0, 100)}${categoryReason.length > 100 ? '...' : ''}</small>` : ''}
                        </div>
                    </td>
                    <td>${(r.confidence * 100).toFixed(1)}%</td>
                    <td>
                        <div>
                            <strong>${r.total_errors}</strong>
                            ${errors.length > 0 ? `
                                <button onclick="showErrorDetails(${idx})" style="margin-left: 5px; padding: 2px 8px; background: var(--primary); color: white; border: none; border-radius: 3px; cursor: pointer; font-size: 0.8em;">Detay</button>
                                <div id="errorDetails_${idx}" style="display: none; margin-top: 10px; padding: 10px; background: #f9f9f9; border-radius: 5px; max-height: 300px; overflow-y: auto;">
                                    ${errorDetails}
                                </div>
                            ` : ''}
                        </div>
                    </td>
                </tr>
            `;
        }).join('');
    }
    
    // Charts
    createBatchCharts(results);
}

function createBatchCharts(results) {
    // Status Chart
    const statusCtx = document.getElementById('batchStatusChart');
    if (statusCtx) {
        const statusCounts = {};
        results.forEach(r => {
            statusCounts[r.status] = (statusCounts[r.status] || 0) + 1;
        });
        
        if (batchCharts.status) batchCharts.status.destroy();
        
        batchCharts.status = new Chart(statusCtx, {
            type: 'doughnut',
            data: {
                labels: Object.keys(statusCounts),
                datasets: [{
                    data: Object.values(statusCounts),
                    backgroundColor: [
                        'rgba(16, 185, 129, 0.8)',
                        'rgba(239, 68, 68, 0.8)',
                        'rgba(251, 191, 36, 0.8)',
                        'rgba(245, 158, 11, 0.8)'
                    ]
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }
    
    // Category Chart
    const categoryCtx = document.getElementById('batchCategoryChart');
    if (categoryCtx) {
        const categoryCounts = {};
        results.forEach(r => {
            categoryCounts[r.category] = (categoryCounts[r.category] || 0) + 1;
        });
        
        if (batchCharts.category) batchCharts.category.destroy();
        
        batchCharts.category = new Chart(categoryCtx, {
            type: 'bar',
            data: {
                labels: Object.keys(categoryCounts),
                datasets: [{
                    label: 'Kategori',
                    data: Object.values(categoryCounts),
                    backgroundColor: 'rgba(99, 102, 241, 0.8)'
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: false
                    }
                }
            }
        });
    }
}

// Error details toggle function
function showErrorDetails(index) {
    const detailsDiv = document.getElementById(`errorDetails_${index}`);
    if (detailsDiv) {
        detailsDiv.style.display = detailsDiv.style.display === 'none' ? 'block' : 'none';
    }
}

// Make it global
window.showErrorDetails = showErrorDetails;

async function exportBatchResults() {
    if (batchResults.length === 0) {
        showToast('Export edilecek veri yok', 'warning');
        return;
    }
    
    try {
        const result = await apiCall('/export/csv', {
            method: 'POST',
            body: JSON.stringify({
                results: batchResults
            })
        });
        
        // CSV download
        const blob = new Blob([JSON.stringify(batchResults)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `batch_analysis_${new Date().toISOString().split('T')[0]}.json`;
        a.click();
        URL.revokeObjectURL(url);
        
        showToast('✅ Export başarılı!', 'success');
    } catch (error) {
        showToast(`❌ Export hatası: ${error.message}`, 'error');
    }
}

