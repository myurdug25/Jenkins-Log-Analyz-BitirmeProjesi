/**
 * Analysis Page JavaScript
 */

let currentLogContent = '';
let currentResults = null;
let errorCategoriesChart = null;

function initAnalysisPage() {
    // File input
    const fileInput = document.getElementById('fileInput');
    const textInput = document.getElementById('logTextarea');
    const useTextInput = document.getElementById('useTextInput');
    const analyzeBtn = document.getElementById('analyzeBtn');
    const clearBtn = document.getElementById('clearBtn');
    
    if (fileInput) {
        fileInput.addEventListener('change', handleFileSelect);
    }
    
    if (useTextInput) {
        useTextInput.addEventListener('change', (e) => {
            const container = document.getElementById('textInputContainer');
            if (e.target.checked) {
                container.style.display = 'block';
                checkLogContent();
            } else {
                container.style.display = 'none';
                currentLogContent = '';
                checkLogContent();
            }
        });
    }
    
    if (textInput) {
        textInput.addEventListener('input', () => {
            currentLogContent = textInput.value;
            checkLogContent();
        });
    }
    
    if (analyzeBtn) {
        analyzeBtn.addEventListener('click', analyzeLog);
    }
    
    if (clearBtn) {
        clearBtn.addEventListener('click', clearAll);
    }
    
    // Tab switching
    const tabBtns = document.querySelectorAll('.tab-btn');
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tab = btn.dataset.tab;
            switchTab(tab);
        });
    });
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = (event) => {
        currentLogContent = event.target.result;
        displayFileInfo(file);
        checkLogContent();
    };
    reader.readAsText(file);
}

function displayFileInfo(file) {
    const fileInfo = document.getElementById('fileInfo');
    const fileName = document.getElementById('fileName');
    const fileSize = document.getElementById('fileSize');
    
    if (fileInfo && fileName && fileSize) {
        fileName.textContent = file.name;
        fileSize.textContent = `(${(file.size / 1024).toFixed(2)} KB)`;
        fileInfo.style.display = 'block';
    }
}

function checkLogContent() {
    const analyzeBtn = document.getElementById('analyzeBtn');
    if (analyzeBtn) {
        analyzeBtn.disabled = !currentLogContent || currentLogContent.trim().length === 0;
    }
}

function clearAll() {
    currentLogContent = '';
    currentResults = null;
    
    const fileInput = document.getElementById('fileInput');
    const textInput = document.getElementById('logTextarea');
    const useTextInput = document.getElementById('useTextInput');
    const fileInfo = document.getElementById('fileInfo');
    const resultsContainer = document.getElementById('resultsContainer');
    
    if (fileInput) fileInput.value = '';
    if (textInput) textInput.value = '';
    if (useTextInput) useTextInput.checked = false;
    if (fileInfo) fileInfo.style.display = 'none';
    if (resultsContainer) resultsContainer.style.display = 'none';
    
    checkLogContent();
}

async function analyzeLog() {
    if (!currentLogContent) {
        showToast('Lütfen log içeriği girin', 'warning');
        return;
    }
    
    showLoading('AI analiz yapıyor, lütfen bekleyin...');
    
    const progressCard = document.getElementById('progressCard');
    const progressFill = document.getElementById('progressFill');
    const progressText = document.getElementById('progressText');
    
    if (progressCard) progressCard.style.display = 'block';
    
    try {
        // Update progress
        if (progressText) progressText.textContent = 'Özellik çıkarımı yapılıyor...';
        if (progressFill) progressFill.style.width = '20%';
        
        const result = await apiCall('/analyze', {
            method: 'POST',
            body: JSON.stringify({
                log_content: currentLogContent
            })
        });
        
        if (progressText) progressText.textContent = 'Kategorilendirme yapılıyor...';
        if (progressFill) progressFill.style.width = '60%';
        
        if (result.success) {
            currentResults = result.results;
            
            if (progressText) progressText.textContent = 'Sonuçlar hazırlanıyor...';
            if (progressFill) progressFill.style.width = '100%';
            
            // Save to history
            const historyItem = {
                timestamp: result.results.analyzed_at || new Date().toISOString(),
                status: result.results.status,
                category: result.results.category || 'Unknown',
                total_errors: result.results.total_errors || 0,
                confidence: result.results.confidence,
                log_preview: currentLogContent.substring(0, 500) + (currentLogContent.length > 500 ? '...' : ''),
                results: result.results
            };
            
            AppState.analysisHistory.unshift(historyItem);
            localStorage.setItem('analysisHistory', JSON.stringify(AppState.analysisHistory));
            updateQuickStats();
            
            // Display results
            displayResults(result.results);
            
            showToast('✅ Analiz tamamlandı!', 'success');
        }
    } catch (error) {
        showToast(`❌ Analiz hatası: ${error.message}`, 'error');
    } finally {
        hideLoading();
        setTimeout(() => {
            if (progressCard) progressCard.style.display = 'none';
            if (progressFill) progressFill.style.width = '0%';
        }, 500);
    }
}

function displayResults(results) {
    const container = document.getElementById('resultsContainer');
    if (!container) return;
    
    container.style.display = 'block';
    container.classList.add('show');
    setTimeout(() => {
        container.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
    
    // Status Card
    updateStatusCard(results);
    
    // Metrics
    updateMetrics(results);
    
    // Detailed Analysis
    updateDetailedAnalysis(results);
    
    // Errors
    updateErrors(results);
    
    // Recommendations
    updateRecommendations(results);
    
    // Raw Log
    updateRawLog();
}

function updateStatusCard(results) {
    const statusCard = document.getElementById('statusCard');
    const statusIcon = document.getElementById('statusIcon');
    const statusTitle = document.getElementById('statusTitle');
    const statusValue = document.getElementById('statusValue');
    const confidenceValue = document.getElementById('confidenceValue');
    
    if (!statusCard) return;
    
    const statusConfig = {
        'SUCCESS': {
            icon: 'fa-check-circle',
            title: 'Build Başarılı',
            class: 'success'
        },
        'FAILURE': {
            icon: 'fa-times-circle',
            title: 'Build Başarısız',
            class: 'failure'
        },
        'ABORTED': {
            icon: 'fa-exclamation-triangle',
            title: 'Build İptal Edildi',
            class: 'aborted'
        },
        'UNSTABLE': {
            icon: 'fa-exclamation-circle',
            title: 'Build Kararsız',
            class: 'unstable'
        },
        'UNKNOWN': {
            icon: 'fa-question-circle',
            title: 'Durum Belirlenemedi',
            class: 'unknown'
        }
    };
    
    const config = statusConfig[results.status] || statusConfig['UNKNOWN'];
    
    statusCard.className = `status-card ${config.class}`;
    if (statusIcon) statusIcon.innerHTML = `<i class="fas ${config.icon}"></i>`;
    if (statusTitle) statusTitle.textContent = config.title;
    if (statusValue) statusValue.textContent = results.status;
    if (confidenceValue) confidenceValue.textContent = `${(results.confidence * 100).toFixed(1)}%`;
}

function updateMetrics(results) {
    const totalErrors = document.getElementById('totalErrors');
    const errorCategory = document.getElementById('errorCategory');
    const errorTypeCount = document.getElementById('errorTypeCount');
    const topException = document.getElementById('topException');
    
    if (totalErrors) totalErrors.textContent = results.total_errors || 0;
    if (errorCategory) errorCategory.textContent = results.category || '-';
    if (errorTypeCount) errorTypeCount.textContent = results.error_type_count || 0;
    if (topException) {
        const exc = results.top_exception || 'Yok';
        topException.textContent = exc.length > 20 ? exc.substring(0, 17) + '...' : exc;
    }
}

function updateDetailedAnalysis(results) {
    // Error Categories Chart
    const errorTypes = results.error_types || {};
    const categories = Object.keys(errorTypes).filter(k => errorTypes[k] > 0);
    const values = categories.map(k => errorTypes[k]);
    
    const ctx = document.getElementById('errorCategoriesChart');
    if (ctx) {
        if (errorCategoriesChart) {
            errorCategoriesChart.destroy();
        }
        
        errorCategoriesChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: categories,
                datasets: [{
                    label: 'Hata Sayısı',
                    data: values,
                    backgroundColor: 'rgba(139, 92, 246, 0.8)',
                    borderColor: 'rgba(139, 92, 246, 1)',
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
    
    // Error Categories Table
    const tableBody = document.querySelector('#errorCategoriesTable tbody');
    if (tableBody) {
        tableBody.innerHTML = '';
        categories.forEach(cat => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${cat}</td>
                <td>${errorTypes[cat]}</td>
            `;
            tableBody.appendChild(row);
        });
    }
    
    // Summary Table
    const summaryTable = document.getElementById('summaryTable');
    if (summaryTable) {
        summaryTable.innerHTML = `
            <tr>
                <td>Build Durumu</td>
                <td>${results.status}</td>
            </tr>
            <tr>
                <td>Ana Kategori</td>
                <td>${results.category || 'Bilinmiyor'}</td>
            </tr>
            ${results.category_reason ? `
            <tr>
                <td colspan="2" style="padding-top: 10px;">
                    <div style="background: #e7f3ff; padding: 10px; border-radius: 5px; border-left: 3px solid var(--primary);">
                        <strong style="color: var(--primary);">📌 Kategori Seçim Nedeni:</strong>
                        <div style="margin-top: 5px; font-size: 0.9em;">${results.category_reason}</div>
                    </div>
                </td>
            </tr>
            ` : ''}
            <tr>
                <td>Toplam Hata</td>
                <td>${results.total_errors || 0}</td>
            </tr>
            <tr>
                <td>Hata Türü</td>
                <td>${results.error_type_count || 0}</td>
            </tr>
            <tr>
                <td>Güven Skoru</td>
                <td>${(results.confidence * 100).toFixed(1)}%</td>
            </tr>
            <tr>
                <td>Ana Exception</td>
                <td>${(results.top_exception || 'Yok').substring(0, 30)}</td>
            </tr>
        `;
    }
    
    // Features List
    const featureList = document.getElementById('featureList');
    if (featureList && results.features) {
        featureList.innerHTML = '';
        const features = results.features;
        let count = 0;
        for (const [key, value] of Object.entries(features)) {
            if (value > 0 && !['error_lines', 'total_error_patterns'].includes(key) && count < 10) {
                const li = document.createElement('li');
                li.textContent = `${key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}: ${value}`;
                featureList.appendChild(li);
                count++;
            }
        }
    }
}

function updateErrors(results) {
    const errorsList = document.getElementById('errorsList');
    if (!errorsList) return;
    
    errorsList.innerHTML = '';
    
    if (!results.errors || results.errors.length === 0) {
        errorsList.innerHTML = '<div class="info-badge success"><i class="fas fa-check-circle"></i> Tespit edilen hata yok!</div>';
        return;
    }
    
    results.errors.forEach((error, index) => {
        const severity = error.severity || 'Orta';
        const severityClass = severity.toLowerCase();
        
        // Detaylı bilgileri hazırla
        const matchedLines = error.matched_lines || [];
        const matchedPatterns = error.matched_patterns || [];
        const matchedExamples = error.matched_examples || [];
        const detailedReason = error.detailed_reason || '';
        
        const errorDiv = document.createElement('div');
        errorDiv.className = `error-item ${severityClass}`;
        errorDiv.innerHTML = `
            <div class="error-header">
                <div class="error-title">
                    <i class="fas ${severity === 'Yüksek' ? 'fa-exclamation-circle' : severity === 'Orta' ? 'fa-exclamation-triangle' : 'fa-info-circle'}"></i>
                    <span>Hata #${index + 1}: ${error.type || 'Bilinmeyen Hata'}</span>
                </div>
                <span class="error-count">${error.count || 0} adet</span>
            </div>
            <div class="error-content">
                <div class="error-details">
                    <p><strong>Kategori:</strong> ${error.category || 'Bilinmiyor'}</p>
                    <p><strong>Önem Seviyesi:</strong> ${severity}</p>
                    ${error.message ? `<div class="error-code">${error.message}</div>` : ''}
                    
                    ${detailedReason ? `
                        <div class="error-detailed-reason" style="margin-top: 10px; padding: 10px; background: #f5f5f5; border-radius: 5px; border-left: 3px solid var(--primary);">
                            <strong style="color: var(--primary);">📋 Detaylı Açıklama:</strong>
                            <div style="margin-top: 5px; white-space: pre-wrap;">${detailedReason}</div>
                        </div>
                    ` : ''}
                    
                    ${matchedLines.length > 0 ? `
                        <div style="margin-top: 10px;">
                            <strong>📍 Tespit Edilen Satırlar:</strong>
                            <div style="margin-top: 5px; display: flex; flex-wrap: wrap; gap: 5px;">
                                ${matchedLines.map(line => `<span style="background: var(--primary); color: white; padding: 3px 8px; border-radius: 3px; font-size: 0.9em;">Satır ${line}</span>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                    
                    ${matchedPatterns.length > 0 ? `
                        <div style="margin-top: 10px;">
                            <strong>🔍 Eşleşen Pattern'ler:</strong>
                            <div style="margin-top: 5px;">
                                ${matchedPatterns.map(pattern => `<code style="display: block; padding: 5px; margin: 3px 0; background: #f0f0f0; border-radius: 3px; font-size: 0.85em;">${pattern.length > 80 ? pattern.substring(0, 80) + '...' : pattern}</code>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                    
                    ${matchedExamples.length > 0 ? `
                        <div style="margin-top: 10px;">
                            <strong>💡 Örnek Eşleşmeler:</strong>
                            <div style="margin-top: 5px;">
                                ${matchedExamples.map(example => `<div style="padding: 5px; margin: 3px 0; background: #fff3cd; border-left: 3px solid #ffc107; border-radius: 3px; font-size: 0.9em;">${example}</div>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                    
                    ${error.explanation ? `<div class="error-explanation" style="margin-top: 10px;">${error.explanation}</div>` : ''}
                </div>
                <div>
                    <p><strong>Görülme Sayısı:</strong> ${error.count || 0}</p>
                    ${error.location ? `<p><strong>Konum:</strong> ${error.location}</p>` : ''}
                </div>
            </div>
        `;
        errorsList.appendChild(errorDiv);
    });
}

function updateRecommendations(results) {
    const recommendationsList = document.getElementById('recommendationsList');
    if (!recommendationsList) return;
    
    recommendationsList.innerHTML = '';
    
    if (!results.recommendations || results.recommendations.length === 0) {
        recommendationsList.innerHTML = '<div class="info-badge"><i class="fas fa-info-circle"></i> Bu log için özel çözüm önerisi bulunmuyor.</div>';
        return;
    }
    
    results.recommendations.forEach((rec, index) => {
        const recDiv = document.createElement('div');
        recDiv.className = 'recommendation-item';
        recDiv.innerHTML = `
            <strong>Öneri #${index + 1}:</strong>
            <p>${rec}</p>
        `;
        recommendationsList.appendChild(recDiv);
    });
}

function updateRawLog() {
    const rawLogContent = document.getElementById('rawLogContent');
    if (rawLogContent) {
        rawLogContent.textContent = currentResults?.error_snippet || currentLogContent.substring(0, 5000) || 'Log içeriği yok';
    }
}

function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.tab === tabName) {
            btn.classList.add('active');
        }
    });
    
    // Update tab panes
    document.querySelectorAll('.tab-pane').forEach(pane => {
        pane.classList.remove('active');
        if (pane.id === `tab-${tabName}`) {
            pane.classList.add('active');
        }
    });
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAnalysisPage);
} else {
    initAnalysisPage();
}

