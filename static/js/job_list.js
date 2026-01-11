/**
 * Job List Page JavaScript
 */

let jobsList = [];
let selectedJob = null;

function initJobListPage() {
    checkJenkinsConnection();
    setupEventListeners();
}

function checkJenkinsConnection() {
    const sessionId = AppState.jenkinsSessionId || localStorage.getItem('jenkinsSessionId');
    
    if (!sessionId) {
        document.getElementById('jenkinsNotConnected').style.display = 'block';
        document.getElementById('jobListContent').style.display = 'none';
        return;
    }
    
    AppState.jenkinsSessionId = sessionId;
    document.getElementById('jenkinsNotConnected').style.display = 'none';
    document.getElementById('jobListContent').style.display = 'block';
    
    loadJobs();
}

function setupEventListeners() {
    const searchInput = document.getElementById('jobSearch');
    const statusFilter = document.getElementById('jobStatusFilter');
    
    if (searchInput) {
        searchInput.addEventListener('input', filterJobs);
    }
    
    if (statusFilter) {
        statusFilter.addEventListener('change', filterJobs);
    }
}

async function loadJobs() {
    showLoading('Job listesi yükleniyor...');
    
    try {
        const result = await apiCall(`/jenkins/jobs?session_id=${AppState.jenkinsSessionId}`);
        
        if (result.success) {
            jobsList = result.jobs;
            displayJobs(jobsList);
            showToast(`✅ ${jobsList.length} job bulundu`, 'success');
        }
    } catch (error) {
        showToast(`❌ Job listesi alınamadı: ${error.message}`, 'error');
        document.getElementById('jenkinsNotConnected').style.display = 'block';
        document.getElementById('jobListContent').style.display = 'none';
    } finally {
        hideLoading();
    }
}

function filterJobs() {
    const searchTerm = document.getElementById('jobSearch')?.value.toLowerCase() || '';
    const statusFilter = document.getElementById('jobStatusFilter')?.value || 'all';
    
    let filtered = jobsList;
    
    if (searchTerm) {
        filtered = filtered.filter(job => job.name.toLowerCase().includes(searchTerm));
    }
    
    if (statusFilter === 'failed') {
        filtered = filtered.filter(job => ['red', 'red_anime'].includes(job.status));
    } else if (statusFilter === 'success') {
        filtered = filtered.filter(job => ['blue', 'blue_anime'].includes(job.status));
    } else if (statusFilter === 'unstable') {
        filtered = filtered.filter(job => ['yellow', 'yellow_anime'].includes(job.status));
    }
    
    displayJobs(filtered);
}

function displayJobs(jobs) {
    const container = document.getElementById('jobsList');
    if (!container) return;
    
    if (jobs.length === 0) {
        container.innerHTML = '<div class="info-badge"><i class="fas fa-info-circle"></i> Job bulunamadı</div>';
        return;
    }
    
    container.innerHTML = jobs.map(job => `
        <div class="job-card card">
            <div class="card-body">
                <div class="job-header">
                    <div class="job-info">
                        <h3>${job.name}</h3>
                        <span class="job-status status-${job.status}">${getStatusText(job.status)}</span>
                    </div>
                    <div class="job-actions">
                        <button class="btn btn-primary" onclick="loadBuilds('${job.name}')">
                            <i class="fas fa-list"></i>
                            <span>Build'leri Gör</span>
                        </button>
                    </div>
                </div>
                <div class="job-details">
                    <div class="detail-item">
                        <i class="fas fa-heartbeat"></i>
                        <span>Sağlık Skoru: ${job.health_score || 0}</span>
                    </div>
                </div>
                <div id="builds-${job.name.replace(/\s+/g, '-')}" class="builds-container" style="display: none;"></div>
            </div>
        </div>
    `).join('');
}

function getStatusText(status) {
    const statusMap = {
        'blue': 'Başarılı',
        'blue_anime': 'Çalışıyor (Başarılı)',
        'red': 'Başarısız',
        'red_anime': 'Çalışıyor (Başarısız)',
        'yellow': 'Kararsız',
        'yellow_anime': 'Çalışıyor (Kararsız)',
        'aborted': 'İptal Edildi',
        'aborted_anime': 'Çalışıyor (İptal)',
        'disabled': 'Devre Dışı',
        'notbuilt': 'Henüz Build Edilmedi'
    };
    return statusMap[status] || status;
}

async function loadBuilds(jobName) {
    const buildsContainer = document.getElementById(`builds-${jobName.replace(/\s+/g, '-')}`);
    if (!buildsContainer) return;
    
    if (buildsContainer.style.display === 'none') {
        showLoading('Build listesi yükleniyor...');
        
        try {
            const result = await apiCall(`/jenkins/builds?session_id=${AppState.jenkinsSessionId}&job_name=${encodeURIComponent(jobName)}&limit=20`);
            
            if (result.success) {
                displayBuilds(jobName, result.builds, buildsContainer);
                buildsContainer.style.display = 'block';
            }
        } catch (error) {
            showToast(`❌ Build listesi alınamadı: ${error.message}`, 'error');
        } finally {
            hideLoading();
        }
    } else {
        buildsContainer.style.display = 'none';
    }
}

function displayBuilds(jobName, builds, container) {
    if (builds.length === 0) {
        container.innerHTML = '<p class="text-center">Build bulunamadı</p>';
        return;
    }
    
    container.innerHTML = `
        <div class="builds-list">
            <h4 class="mb-3">Son ${builds.length} Build</h4>
            ${builds.map(build => `
                <div class="build-item">
                    <div class="build-info">
                        <span class="build-number">Build #${build.number}</span>
                        <span class="build-status status-${build.result?.toLowerCase() || 'unknown'}">${build.result || 'UNKNOWN'}</span>
                        <span class="build-date">${build.date}</span>
                    </div>
                    <button class="btn btn-secondary btn-sm" onclick="analyzeBuildLog('${jobName}', ${build.number})">
                        <i class="fas fa-download"></i>
                        <span>Log Çek ve Analiz Et</span>
                    </button>
                </div>
            `).join('')}
        </div>
    `;
}

async function analyzeBuildLog(jobName, buildNumber) {
    showLoading(`Build #${buildNumber} log'u çekiliyor ve analiz ediliyor...`);
    
    try {
        // Log çek
        const logResult = await apiCall(`/jenkins/log?session_id=${AppState.jenkinsSessionId}&job_name=${encodeURIComponent(jobName)}&build_number=${buildNumber}`);
        
        if (!logResult.success || !logResult.log_content) {
            throw new Error('Log alınamadı');
        }
        
        // Analiz et
        const analysisResult = await apiCall('/analyze', {
            method: 'POST',
            body: JSON.stringify({
                log_content: logResult.log_content
            })
        });
        
        if (analysisResult.success) {
            // Geçmişe ekle
            const historyItem = {
                timestamp: new Date().toISOString(),
                job_name: jobName,
                build_number: buildNumber,
                status: analysisResult.results.status,
                category: analysisResult.results.category || 'Unknown',
                total_errors: analysisResult.results.total_errors || 0,
                confidence: analysisResult.results.confidence,
                log_preview: logResult.log_content.substring(0, 500) + '...',
                results: analysisResult.results
            };
            
            AppState.analysisHistory.unshift(historyItem);
            localStorage.setItem('analysisHistory', JSON.stringify(AppState.analysisHistory));
            updateQuickStats();
            
            showToast(`✅ Analiz tamamlandı! Durum: ${analysisResult.results.status}, Kategori: ${analysisResult.results.category}`, 'success');
            
            // Sonuçları göster
            displayBuildAnalysisResult(analysisResult.results);
        }
    } catch (error) {
        showToast(`❌ Analiz hatası: ${error.message}`, 'error');
    } finally {
        hideLoading();
    }
}

function displayBuildAnalysisResult(results) {
    const html = `
        <div class="card mt-3">
            <div class="card-header">
                <h3><i class="fas fa-chart-bar"></i> Analiz Sonuçları</h3>
            </div>
            <div class="card-body">
                <div class="metrics-grid">
                    <div class="metric-card">
                        <div class="metric-icon">
                            <i class="fas fa-info-circle"></i>
                        </div>
                        <div class="metric-content">
                            <span class="metric-label">Durum</span>
                            <span class="metric-value">${results.status}</span>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-icon">
                            <i class="fas fa-tag"></i>
                        </div>
                        <div class="metric-content">
                            <span class="metric-label">Kategori</span>
                            <span class="metric-value small">${results.category || 'Unknown'}</span>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-icon">
                            <i class="fas fa-star"></i>
                        </div>
                        <div class="metric-content">
                            <span class="metric-label">Güven</span>
                            <span class="metric-value">${(results.confidence * 100).toFixed(1)}%</span>
                        </div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-icon">
                            <i class="fas fa-exclamation-triangle"></i>
                        </div>
                        <div class="metric-content">
                            <span class="metric-label">Hata Sayısı</span>
                            <span class="metric-value">${results.total_errors || 0}</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // En son build item'ın yanına ekle
    const buildsContainer = document.querySelector('.builds-list');
    if (buildsContainer) {
        buildsContainer.insertAdjacentHTML('beforeend', html);
    }
}

// Export functions
window.loadBuilds = loadBuilds;
window.analyzeBuildLog = analyzeBuildLog;

