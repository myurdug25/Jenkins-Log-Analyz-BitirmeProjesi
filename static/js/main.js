/**
 * Main JavaScript - Navigation, Sidebar, Utilities
 */

// Global state
const AppState = {
    currentPage: 'home',
    analysisHistory: JSON.parse(localStorage.getItem('analysisHistory') || '[]'),
    jenkinsSessionId: localStorage.getItem('jenkinsSessionId') || null
};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initSidebar();
    initNavigation();
    updateQuickStats();
    
    // Set active nav item
    const currentPath = window.location.pathname;
    if (currentPath === '/' || currentPath === '/index.html') {
        document.querySelector('.nav-item[data-page="home"]')?.classList.add('active');
        if (typeof initAnalysisPage === 'function') {
            setTimeout(initAnalysisPage, 100);
        }
    }
});

// Sidebar Toggle
function initSidebar() {
    const sidebar = document.getElementById('sidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const menuToggle = document.getElementById('menuToggle');
    
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', () => {
            sidebar.classList.toggle('collapsed');
        });
    }
    
    if (menuToggle) {
        menuToggle.addEventListener('click', () => {
            sidebar.classList.toggle('show');
        });
    }
    
    // Close sidebar on mobile when clicking outside
    document.addEventListener('click', (e) => {
        if (window.innerWidth <= 768) {
            if (!sidebar.contains(e.target) && !menuToggle.contains(e.target)) {
                sidebar.classList.remove('show');
            }
        }
    });
}

// Navigation
function initNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    
    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const page = item.dataset.page;
            loadPage(page);
            
            // Update active state
            navItems.forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');
            
            // Update page title
            updatePageTitle(page);
        });
    });
}

// Load Page
async function loadPage(page) {
    AppState.currentPage = page;
    
    const contentWrapper = document.querySelector('.content-wrapper');
    if (!contentWrapper) return;
    
    // Show loading
    showLoading('Sayfa yükleniyor...');
    
    // Hide all content temporarily
    contentWrapper.style.opacity = '0';
    
    setTimeout(async () => {
        // Update page title first
        updatePageTitle(page);
        
        switch(page) {
            case 'home':
                await loadHomePage();
                break;
            case 'jenkins-connect':
                loadJenkinsConnectPage();
                break;
            case 'job-list':
                await loadJobListPage();
                break;
            case 'batch-analysis':
                await loadBatchAnalysisPage();
                break;
            case 'history':
                await loadHistoryPage();
                break;
            case 'dashboard':
                await loadDashboardPage();
                break;
            case 'trend':
                await loadTrendPage();
                break;
            case 'about':
                await loadAboutPage();
                break;
        }
        
        setTimeout(() => {
            contentWrapper.style.opacity = '1';
            hideLoading();
        }, 300);
    }, 100);
}

// Update Page Title
function updatePageTitle(page) {
    const titles = {
        'home': 'Yeni Analiz',
        'jenkins-connect': 'Jenkins Bağlantı',
        'job-list': 'Job Listesi',
        'batch-analysis': 'Batch Analiz',
        'history': 'Geçmiş Loglar',
        'dashboard': 'Dashboard',
        'trend': 'Trend Analizi',
        'about': 'Hakkında'
    };
    
    const pageTitle = document.getElementById('pageTitle');
    if (pageTitle) {
        pageTitle.textContent = titles[page] || 'Jenkins Log Analyzer AI';
    }
}

// Quick Stats
function updateQuickStats() {
    const history = AppState.analysisHistory;
    const total = history.length;
    const success = history.filter(h => h.status === 'SUCCESS').length;
    const failure = history.filter(h => h.status === 'FAILURE').length;
    
    const totalEl = document.getElementById('totalAnalyses');
    const successEl = document.getElementById('successCount');
    const failureEl = document.getElementById('failureCount');
    
    if (totalEl) totalEl.textContent = total;
    if (successEl) successEl.textContent = success;
    if (failureEl) failureEl.textContent = failure;
}

// Loading Overlay
function showLoading(text = 'Yükleniyor...') {
    const overlay = document.getElementById('loadingOverlay');
    const loadingText = document.getElementById('loadingText');
    if (overlay) {
        overlay.classList.add('show');
        if (loadingText) loadingText.textContent = text;
    }
}

function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.classList.remove('show');
    }
}

// Toast Notifications
function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const icons = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };
    
    toast.innerHTML = `
        <i class="fas ${icons[type] || icons.info} toast-icon"></i>
        <span class="toast-message">${message}</span>
        <button class="toast-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    container.appendChild(toast);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        toast.remove();
    }, 5000);
}

// API Helper
async function apiCall(endpoint, options = {}) {
    try {
        const response = await fetch(`/api${endpoint}`, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'API hatası');
        }
        
        return data;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// Page Loaders
async function loadHomePage() {
    console.log('[DEBUG] Home sayfası yükleniyor...');
    try {
        // Ana sayfa içeriğini yükle
        const response = await fetch('/templates/index.html');
        if (!response.ok) {
            // Eğer template yüklenemezse, sayfayı yeniden yükle
            console.warn('[WARN] Template yüklenemedi, sayfa yeniden yükleniyor...');
            window.location.href = '/';
            return;
        }
        
        let html = await response.text();
        const contentWrapper = document.querySelector('.content-wrapper');
        
        if (!contentWrapper) {
            console.error('[ERROR] Content wrapper bulunamadı');
            return;
        }
        
        // Flask template syntax'unu temizle ({% extends %} ve {% block %} kısımlarını kaldır)
        // Sadece {% block content %} içindeki içeriği al
        const contentMatch = html.match(/{%\s*block\s+content\s*%}([\s\S]*?){%\s*endblock\s*%}/);
        if (contentMatch) {
            html = contentMatch[1].trim();
            // Script tag'ini kaldır (dinamik yüklenecek)
            html = html.replace(/<script[^>]*>[\s\S]*?<\/script>/gi, '');
        }
        
        // İçeriği temizle ve yeni içeriği yükle
        contentWrapper.innerHTML = html;
        console.log('[DEBUG] Ana sayfa içeriği yüklendi');
        
        // Script'i yükle ve initialize et
        loadScript('/static/js/analysis.js', () => {
            setTimeout(() => {
                if (typeof initAnalysisPage === 'function') {
                    console.log('[DEBUG] initAnalysisPage çağrılıyor');
                    initAnalysisPage();
                } else {
                    console.warn('[WARN] initAnalysisPage fonksiyonu bulunamadı');
                }
            }, 100);
        });
        
        // Sayfa başlığını güncelle
        updatePageTitle('home');
    } catch (error) {
        console.error('[ERROR] Ana sayfa yüklenirken hata:', error);
        // Hata durumunda sayfayı yeniden yükle
        window.location.href = '/';
    }
}

function loadJenkinsConnectPage() {
    const html = `
        <div class="page-header">
            <div class="header-content">
                <h1><i class="fas fa-link"></i> Jenkins Bağlantı</h1>
                <p>Jenkins sunucunuza bağlanın ve logları otomatik çekin</p>
            </div>
        </div>
        <div class="container">
            <div class="card">
                <div class="card-header">
                    <h2><i class="fas fa-server"></i> Bağlantı Bilgileri</h2>
                </div>
                <div class="card-body">
                    <form id="jenkinsConnectForm">
                        <div class="form-grid">
                            <div class="form-group">
                                <label>Jenkins URL</label>
                                <input type="text" id="jenkinsUrl" class="form-input" 
                                       placeholder="https://jenkins.example.com" required>
                            </div>
                            <div class="form-group">
                                <label>Bağlantı Tipi</label>
                                <select id="connectionType" class="form-input">
                                    <option value="token">API Token</option>
                                    <option value="password">Username/Password</option>
                                </select>
                            </div>
                            <div class="form-group">
                                <label>Kullanıcı Adı</label>
                                <input type="text" id="jenkinsUsername" class="form-input" 
                                       placeholder="jenkins_user" required>
                            </div>
                            <div class="form-group" id="tokenGroup">
                                <label>API Token</label>
                                <input type="password" id="jenkinsToken" class="form-input" 
                                       placeholder="11a1a1a1a1a1a1a1a1a1a1a1a1a1">
                            </div>
                            <div class="form-group" id="passwordGroup" style="display: none;">
                                <label>Şifre</label>
                                <input type="password" id="jenkinsPassword" class="form-input">
                            </div>
                        </div>
                        <div class="action-buttons">
                            <button type="submit" class="btn btn-primary btn-lg">
                                <i class="fas fa-link"></i>
                                <span>Bağlan</span>
                            </button>
                        </div>
                    </form>
                    <div id="connectionStatus" style="display: none;"></div>
                </div>
            </div>
        </div>
    `;
    
    document.querySelector('.content-wrapper').innerHTML = html;
    
    // Connection type toggle
    document.getElementById('connectionType').addEventListener('change', (e) => {
        const isToken = e.target.value === 'token';
        document.getElementById('tokenGroup').style.display = isToken ? 'block' : 'none';
        document.getElementById('passwordGroup').style.display = isToken ? 'none' : 'block';
    });
    
    // Form submit
    document.getElementById('jenkinsConnectForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        await connectJenkins();
    });
}

async function connectJenkins() {
    showLoading('Jenkins sunucusuna bağlanılıyor...');
    
    try {
        const url = document.getElementById('jenkinsUrl').value;
        const username = document.getElementById('jenkinsUsername').value;
        const connectionType = document.getElementById('connectionType').value;
        const token = document.getElementById('jenkinsToken').value;
        const password = document.getElementById('jenkinsPassword').value;
        
        const data = {
            jenkins_url: url,
            username: username,
            api_token: connectionType === 'token' ? token : null,
            password: connectionType === 'password' ? password : null
        };
        
        const result = await apiCall('/jenkins/connect', {
            method: 'POST',
            body: JSON.stringify(data)
        });
        
        if (result.success) {
            AppState.jenkinsSessionId = result.session_id;
            localStorage.setItem('jenkinsSessionId', result.session_id);
            
            showToast(`✅ Bağlantı başarılı! Jenkins versiyonu: ${result.jenkins_version}`, 'success');
            
            const statusDiv = document.getElementById('connectionStatus');
            statusDiv.style.display = 'block';
            statusDiv.innerHTML = `
                <div class="info-badge success mt-3">
                    <i class="fas fa-check-circle"></i>
                    <span>Jenkins sunucusuna bağlı: ${url}</span>
                    <button class="btn btn-secondary" onclick="disconnectJenkins()">
                        <i class="fas fa-unlink"></i> Bağlantıyı Kes
                    </button>
                </div>
            `;
        }
    } catch (error) {
        showToast(`❌ Bağlantı hatası: ${error.message}`, 'error');
    } finally {
        hideLoading();
    }
}

function disconnectJenkins() {
    AppState.jenkinsSessionId = null;
    localStorage.removeItem('jenkinsSessionId');
    showToast('Bağlantı kesildi', 'info');
    loadJenkinsConnectPage();
}

// Load pages from templates
async function loadJobListPage() {
    console.log('[DEBUG] Job List sayfası yükleniyor...');
    try {
        const response = await fetch('/templates/job_list.html');
        console.log('[DEBUG] Response status:', response.status, response.statusText);
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ error: `HTTP ${response.status}: Template yüklenemedi` }));
            throw new Error(errorData.error || `HTTP ${response.status}: Template yüklenemedi`);
        }
        
        const html = await response.text();
        console.log('[DEBUG] HTML alındı, uzunluk:', html.length);
        
        const contentWrapper = document.querySelector('.content-wrapper');
        if (!contentWrapper) {
            throw new Error('Content wrapper bulunamadı');
        }
        
        contentWrapper.innerHTML = html;
        console.log('[DEBUG] HTML içerik eklendi');
        
        // Load script dynamically
        loadScript('/static/js/job_list.js', () => {
            setTimeout(() => {
                console.log('[DEBUG] Script yüklendi, initJobListPage kontrol ediliyor...');
                if (typeof initJobListPage === 'function') {
                    console.log('[DEBUG] initJobListPage çağrılıyor');
                    initJobListPage();
                } else {
                    console.warn('[WARN] initJobListPage fonksiyonu bulunamadı');
                }
            }, 100);
        });
    } catch (error) {
        console.error('[ERROR] Job list sayfası yüklenirken hata:', error);
        const contentWrapper = document.querySelector('.content-wrapper');
        if (contentWrapper) {
            contentWrapper.innerHTML = `
                <div class="card">
                    <div class="card-body text-center">
                        <i class="fas fa-exclamation-triangle" style="font-size: 3rem; color: var(--warning);"></i>
                        <h3>Sayfa Yüklenemedi</h3>
                        <p>${error.message}</p>
                        <pre style="text-align: left; margin-top: 1rem; padding: 1rem; background: #f5f5f5; border-radius: 8px;">${error.stack || ''}</pre>
                    </div>
                </div>
            `;
        }
        hideLoading();
    }
}

async function loadBatchAnalysisPage() {
    try {
        const response = await fetch('/templates/batch_analysis.html');
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ error: 'Template yüklenemedi' }));
            throw new Error(errorData.error || 'Template yüklenemedi');
        }
        const html = await response.text();
        document.querySelector('.content-wrapper').innerHTML = html;
        
        loadScript('/static/js/batch_analysis.js', () => {
            setTimeout(() => {
                if (typeof initBatchAnalysisPage === 'function') {
                    initBatchAnalysisPage();
                } else {
                    console.warn('initBatchAnalysisPage fonksiyonu bulunamadı');
                }
            }, 100);
        });
    } catch (error) {
        console.error('Error loading batch analysis page:', error);
        document.querySelector('.content-wrapper').innerHTML = `
            <div class="card">
                <div class="card-body text-center">
                    <i class="fas fa-exclamation-triangle" style="font-size: 3rem; color: var(--warning);"></i>
                    <h3>Sayfa Yüklenemedi</h3>
                    <p>${error.message}</p>
                </div>
            </div>
        `;
        hideLoading();
    }
}

async function loadHistoryPage() {
    try {
        const response = await fetch('/templates/history.html');
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ error: 'Template yüklenemedi' }));
            throw new Error(errorData.error || 'Template yüklenemedi');
        }
        const html = await response.text();
        document.querySelector('.content-wrapper').innerHTML = html;
        
        loadScript('/static/js/history.js', () => {
            setTimeout(() => {
                if (typeof initHistoryPage === 'function') {
                    initHistoryPage();
                } else {
                    console.warn('initHistoryPage fonksiyonu bulunamadı');
                }
            }, 100);
        });
    } catch (error) {
        console.error('Error loading history page:', error);
        document.querySelector('.content-wrapper').innerHTML = `
            <div class="card">
                <div class="card-body text-center">
                    <i class="fas fa-exclamation-triangle" style="font-size: 3rem; color: var(--warning);"></i>
                    <h3>Sayfa Yüklenemedi</h3>
                    <p>${error.message}</p>
                </div>
            </div>
        `;
        hideLoading();
    }
}

async function loadDashboardPage() {
    try {
        const response = await fetch('/templates/dashboard.html');
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ error: 'Template yüklenemedi' }));
            throw new Error(errorData.error || 'Template yüklenemedi');
        }
        const html = await response.text();
        document.querySelector('.content-wrapper').innerHTML = html;
        
        loadScript('/static/js/dashboard.js', () => {
            setTimeout(() => {
                if (typeof initDashboardPage === 'function') {
                    initDashboardPage();
                } else {
                    console.warn('initDashboardPage fonksiyonu bulunamadı');
                }
            }, 100);
        });
    } catch (error) {
        console.error('Error loading dashboard page:', error);
        document.querySelector('.content-wrapper').innerHTML = `
            <div class="card">
                <div class="card-body text-center">
                    <i class="fas fa-exclamation-triangle" style="font-size: 3rem; color: var(--warning);"></i>
                    <h3>Sayfa Yüklenemedi</h3>
                    <p>${error.message}</p>
                </div>
            </div>
        `;
        hideLoading();
    }
}

async function loadTrendPage() {
    try {
        const response = await fetch('/templates/trend.html');
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ error: 'Template yüklenemedi' }));
            throw new Error(errorData.error || 'Template yüklenemedi');
        }
        const html = await response.text();
        document.querySelector('.content-wrapper').innerHTML = html;
        
        loadScript('/static/js/trend.js', () => {
            setTimeout(() => {
                if (typeof initTrendPage === 'function') {
                    initTrendPage();
                } else {
                    console.warn('initTrendPage fonksiyonu bulunamadı');
                }
            }, 100);
        });
    } catch (error) {
        console.error('Error loading trend page:', error);
        document.querySelector('.content-wrapper').innerHTML = `
            <div class="card">
                <div class="card-body text-center">
                    <i class="fas fa-exclamation-triangle" style="font-size: 3rem; color: var(--warning);"></i>
                    <h3>Sayfa Yüklenemedi</h3>
                    <p>${error.message}</p>
                </div>
            </div>
        `;
        hideLoading();
    }
}

async function loadAboutPage() {
    try {
        const response = await fetch('/templates/about.html');
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ error: 'Template yüklenemedi' }));
            throw new Error(errorData.error || 'Template yüklenemedi');
        }
        const html = await response.text();
        document.querySelector('.content-wrapper').innerHTML = html;
        hideLoading();
    } catch (error) {
        console.error('Error loading about page:', error);
        document.querySelector('.content-wrapper').innerHTML = `
            <div class="card">
                <div class="card-body text-center">
                    <i class="fas fa-exclamation-triangle" style="font-size: 3rem; color: var(--warning);"></i>
                    <h3>Sayfa Yüklenemedi</h3>
                    <p>${error.message}</p>
                </div>
            </div>
        `;
        hideLoading();
    }
}

// Dynamic script loader (with duplicate check)
const loadedScripts = new Set();

function loadScript(src, callback) {
    // Check if script already loaded
    if (loadedScripts.has(src)) {
        console.log(`Script zaten yüklü: ${src}`);
        if (callback) setTimeout(callback, 100);
        return;
    }
    
    // Check if script tag already exists
    const existingScript = document.querySelector(`script[src="${src}"]`);
    if (existingScript) {
        console.log(`Script tag zaten var: ${src}`);
        if (callback) setTimeout(callback, 100);
        return;
    }
    
    const script = document.createElement('script');
    script.src = src;
    script.onload = () => {
        loadedScripts.add(src);
        console.log(`Script yüklendi: ${src}`);
        if (callback) callback();
    };
    script.onerror = () => {
        console.error(`Script yüklenemedi: ${src}`);
        if (callback) callback();
    };
    document.head.appendChild(script);
}

// Export for use in other scripts
window.AppState = AppState;
window.showToast = showToast;
window.showLoading = showLoading;
window.hideLoading = hideLoading;
window.apiCall = apiCall;
window.loadPage = loadPage;
window.updateQuickStats = updateQuickStats;

