import streamlit as st
import pandas as pd
import numpy as np
import re
from typing import Dict, List, Tuple
import warnings
from datetime import datetime
import json
warnings.filterwarnings('ignore')

# Sayfa yapılandırması
st.set_page_config(
    page_title="Jenkins Log Analyzer AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': "Jenkins Log Analiz AI - TF-IDF ve Machine Learning tabanlı log analiz sistemi"
    }
)

# Custom CSS - Morumsu Gradient Tema
st.markdown("""
<style>
    /* Genel Arka Plan ve Renkler */
    .stApp {
        background: linear-gradient(135deg, #f5f3ff 0%, #e9d5ff 50%, #ddd6fe 100%);
    }
    
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        background: rgba(255, 255, 255, 0.95);
        border-radius: 15px;
        box-shadow: 0 8px 32px rgba(139, 92, 246, 0.1);
    }
    
    /* Header - Mor Gradient */
    .main-header {
        background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 50%, #6d28d9 100%);
        color: white !important;
        padding: 2rem;
        border-radius: 15px;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 10px 30px rgba(139, 92, 246, 0.3);
    }
    
    .main-header h1 {
        margin: 0;
        font-size: 2.5rem;
        font-weight: 700;
        color: white !important;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .main-header p {
        margin: 0.5rem 0 0 0;
        font-size: 1.1rem;
        color: rgba(255,255,255,0.95) !important;
        opacity: 0.95;
    }
    
    /* Status Kartları - Mor Tema ile Uyumlu */
    .status-card {
        padding: 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(139, 92, 246, 0.2);
        transition: transform 0.3s ease;
        color: white !important;
    }
    
    .status-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 6px 20px rgba(139, 92, 246, 0.3);
    }
    
    .status-card h2, .status-card p, .status-card strong {
        color: white !important;
    }
    
    .status-success {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white !important;
        border: none;
    }
    
    .status-failure {
        background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
        color: white !important;
        border: none;
    }
    
    .status-aborted {
        background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
        color: white !important;
        border: none;
    }
    
    .status-unstable {
        background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%);
        color: white !important;
        border: none;
    }
    
    .status-unknown {
        background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%);
        color: white !important;
        border: none;
    }
    
    /* Metric Kartları - Mor Border */
    .metric-card {
        background: linear-gradient(135deg, #ffffff 0%, #faf5ff 100%);
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(139, 92, 246, 0.15);
        border-left: 4px solid #8b5cf6;
        margin-bottom: 1rem;
        color: #1f2937 !important;
    }
    
    .metric-card strong {
        color: #6d28d9 !important;
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #7c3aed !important;
        margin: 0;
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #4b5563 !important;
        margin: 0;
    }
    
    /* Error Card - Mor Tema */
    .error-card {
        background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%);
        border-left: 4px solid #f87171;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        color: #1f2937 !important;
    }
    
    .error-card-high {
        border-left-color: #ef4444;
        background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
        color: #991b1b !important;
    }
    
    .error-card-medium {
        border-left-color: #f59e0b;
        background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
        color: #92400e !important;
    }
    
    .error-card-low {
        border-left-color: #10b981;
        background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%);
        color: #065f46 !important;
    }
    
    /* Category Badge - Mor */
    .category-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin: 0.2rem;
        background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%);
        color: white !important;
    }
    
    /* Tab Styling - Mor Tema */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: linear-gradient(135deg, #faf5ff 0%, #f3e8ff 100%);
        border-radius: 10px;
        padding: 5px;
    }
    
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 10px 20px;
        background: transparent;
        color: #6d28d9 !important;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%) !important;
        color: white !important;
    }
    
    /* Sidebar - Mor Gradient */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f5f3ff 0%, #ede9fe 50%, #ddd6fe 100%) !important;
    }
    
    [data-testid="stSidebar"] .css-1d391kg {
        background: transparent !important;
    }
    
    [data-testid="stSidebar"] * {
        color: #374151 !important;
    }
    
    [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
        color: #6d28d9 !important;
    }
    
    [data-testid="stSidebar"] [data-baseweb="radio"] label {
        color: #374151 !important;
    }
    
    [data-testid="stSidebar"] p, [data-testid="stSidebar"] span {
        color: #4b5563 !important;
    }
    
    /* Button - Mor Tema */
    .stButton>button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.3s ease;
        background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%);
        color: white !important;
        border: none;
    }
    
    .stButton>button:hover {
        transform: scale(1.02);
        box-shadow: 0 4px 15px rgba(139, 92, 246, 0.4);
    }
    
    /* Progress Bar - Mor Gradient */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #8b5cf6 0%, #7c3aed 50%, #6d28d9 100%);
    }
    
    /* Metin Renkleri - Okunabilirlik için */
    h1, h2, h3, h4, h5, h6 {
        color: #1f2937 !important;
    }
    
    p, span, div[class*="text"], label {
        color: #374151 !important;
    }
    
    /* DataFrame ve Tablo Stilleri */
    .dataframe {
        background: white;
        border-radius: 8px;
    }
    
    /* Info, Success, Warning, Error Boxları */
    .stInfo {
        background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
        border-left: 4px solid #3b82f6;
        color: #1e40af !important;
    }
    
    .stSuccess {
        background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%);
        border-left: 4px solid #10b981;
        color: #065f46 !important;
    }
    
    .stWarning {
        background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
        border-left: 4px solid #f59e0b;
        color: #92400e !important;
    }
    
    .stError {
        background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
        border-left: 4px solid #ef4444;
        color: #991b1b !important;
    }
    
    /* Metric Styling */
    [data-testid="stMetricValue"] {
        color: #7c3aed !important;
        font-weight: 700;
    }
    
    [data-testid="stMetricLabel"] {
        color: #6b7280 !important;
    }
    
    /* Radio Button ve Checkbox */
    .stRadio label, .stCheckbox label {
        color: #374151 !important;
    }
    
    /* Selectbox ve Text Input */
    .stSelectbox label, .stTextInput label, .stTextArea label {
        color: #374151 !important;
        font-weight: 600;
    }
    
    /* Expander */
    .streamlit-expanderHeader {
        background: linear-gradient(135deg, #faf5ff 0%, #f3e8ff 100%);
        border-radius: 8px;
        color: #6d28d9 !important;
        font-weight: 600;
    }
    
    /* Code Blocks */
    pre, code {
        background: #1f2937 !important;
        color: #f9fafb !important;
    }
    
    /* Animasyonlar ve Geçişler */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    @keyframes slideInRight {
        from { transform: translateX(100px); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    @keyframes pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.05); }
    }
    
    .fade-in {
        animation: fadeIn 0.5s ease-out;
    }
    
    .slide-in {
        animation: slideInRight 0.5s ease-out;
    }
    
    /* Glassmorphism Efektleri */
    .glass-card {
        background: rgba(255, 255, 255, 0.7);
        backdrop-filter: blur(10px);
        border-radius: 15px;
        padding: 1.5rem;
        box-shadow: 0 8px 32px rgba(139, 92, 246, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.3);
        transition: all 0.3s ease;
    }
    
    .glass-card:hover {
        background: rgba(255, 255, 255, 0.85);
        transform: translateY(-2px);
        box-shadow: 0 12px 40px rgba(139, 92, 246, 0.15);
    }
    
    /* Modern Kartlar */
    .modern-card {
        background: white;
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        border: 1px solid rgba(139, 92, 246, 0.1);
    }
    
    .modern-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 24px rgba(139, 92, 246, 0.15);
        border-color: rgba(139, 92, 246, 0.3);
    }
    
    /* Smooth Scroll */
    html {
        scroll-behavior: smooth;
    }
    
    /* Loading States */
    .loading-overlay {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(255, 255, 255, 0.9);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 9999;
        backdrop-filter: blur(5px);
    }
    
    .spinner {
        width: 50px;
        height: 50px;
        border: 4px solid #e5e7eb;
        border-top: 4px solid #8b5cf6;
        border-radius: 50%;
        animation: spin 1s linear infinite;
    }
    
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    /* Toast Notifications */
    .toast {
        position: fixed;
        top: 20px;
        right: 20px;
        background: white;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        z-index: 9999;
        animation: slideInRight 0.3s ease-out;
        max-width: 400px;
    }
    
    /* Badge Improvements */
    .badge {
        display: inline-block;
        padding: 0.4rem 0.8rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
        transition: all 0.2s ease;
    }
    
    .badge:hover {
        transform: scale(1.05);
    }
    
    /* Input Improvements */
    .stTextInput>div>div>input,
    .stTextArea>div>div>textarea {
        border-radius: 8px;
        border: 2px solid #e5e7eb;
        transition: all 0.2s ease;
    }
    
    .stTextInput>div>div>input:focus,
    .stTextArea>div>div>textarea:focus {
        border-color: #8b5cf6;
        box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.1);
    }
    
    /* Button Improvements */
    .stButton>button {
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .stButton>button:active {
        transform: scale(0.98);
    }
    
    /* Table Improvements */
    .dataframe {
        border-radius: 8px;
        overflow: hidden;
    }
    
    .dataframe thead {
        background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%);
        color: white;
    }
    
    .dataframe tbody tr:hover {
        background: rgba(139, 92, 246, 0.05);
        transition: background 0.2s ease;
    }
    
    /* Chart Container */
    .chart-container {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        margin: 1rem 0;
    }
    
    /* Responsive Improvements */
    @media (max-width: 768px) {
        .main-header h1 {
            font-size: 2rem;
        }
        
        .main-header p {
            font-size: 1rem;
        }
    }
</style>
""", unsafe_allow_html=True)

# Session State yönetimi
if 'analysis_history' not in st.session_state:
    st.session_state.analysis_history = []
if 'current_analysis' not in st.session_state:
    st.session_state.current_analysis = None
if 'jenkins_client' not in st.session_state:
    st.session_state.jenkins_client = None
if 'jenkins_url' not in st.session_state:
    st.session_state.jenkins_url = None
if 'jenkins_connected' not in st.session_state:
    st.session_state.jenkins_connected = False
if 'selected_job' not in st.session_state:
    st.session_state.selected_job = None

# Model ve analiz fonksiyonlarını içe aktar
from analyzer import LogAnalyzer
from jenkins_client import JenkinsClient

@st.cache_resource
def load_analyzer():
    """Analyzer'ı cache'le"""
    print("[ANALYZER] Analyzer başlatılıyor...")
    return LogAnalyzer()

analyzer = load_analyzer()

# Analyzer başlatma durumu kontrol et
if analyzer.status_model is not None:
    print("[ANALYZER] Önbelleğe alınmış model başarıyla yüklendi")
else:
    print("[ANALYZER] Model başlatma işlemi devam ediyor")

# Sidebar
with st.sidebar:
    st.markdown("""
    <div style="text-align: center; padding: 1rem 0;">
        <h2 style="color: #7c3aed !important; margin: 0; font-weight: 700;">🤖 AI Log Analyzer</h2>
        <p style="color: #6b7280 !important; margin: 0.5rem 0 0 0; font-size: 0.9rem;">Profesyonel Jenkins Log Analizi</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Navigasyon
    page = st.radio(
        "📑 Menü",
        ["🔍 Yeni Analiz", "🔗 Jenkins Bağlantı", "📋 Job Listesi", "⚡ Batch Analiz", "📊 Geçmiş Loglar", "📈 Dashboard", "📉 Trend Analizi", "ℹ️ Hakkında"],
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    
    # Hızlı İstatistikler
    if st.session_state.analysis_history:
        st.markdown("### 📊 Hızlı İstatistik")
        total_analyses = len(st.session_state.analysis_history)
        success_count = sum(1 for a in st.session_state.analysis_history if a.get('status') == 'SUCCESS')
        failure_count = sum(1 for a in st.session_state.analysis_history if a.get('status') == 'FAILURE')
        
        st.metric("Toplam Analiz", total_analyses)
        col1, col2 = st.columns(2)
        with col1:
            st.metric("✅ Başarılı", success_count)
        with col2:
            st.metric("❌ Başarısız", failure_count)

# Ana İçerik
if page == "🔍 Yeni Analiz":
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🤖 Jenkins Log Analiz AI</h1>
        <p>TF-IDF ve Machine Learning Tabanlı Akıllı Log Analiz Sistemi</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Upload seçenekleri
    col_upload1, col_upload2 = st.columns(2)
    
    with col_upload1:
        uploaded_file = st.file_uploader(
            "📁 Log Dosyası Yükle",
            type=['log', 'txt'],
            help="Jenkins build log dosyasını seçin"
        )
    
    with col_upload2:
        use_text = st.checkbox("✏️ Metin olarak yapıştır")
    
    log_content = None
    
    if uploaded_file is not None:
        log_content = uploaded_file.read().decode('utf-8', errors='ignore')
        st.success(f"✅ Dosya yüklendi: {uploaded_file.name} ({len(log_content):,} karakter)")
    
    if use_text:
        log_content = st.text_area(
            "Log içeriğini buraya yapıştırın",
            height=250,
            help="Jenkins log çıktısını kopyalayıp buraya yapıştırın",
            value=log_content if log_content else ""
        )
    
    # Analiz butonu
    if log_content:
        col_btn1, col_btn2, col_btn3 = st.columns([2, 1, 1])
        
        with col_btn1:
            analyze_btn = st.button("🚀 Analiz Et", type="primary", use_container_width=True)
        
        with col_btn2:
            if st.button("🗑️ Temizle", use_container_width=True):
                log_content = None
                st.rerun()
        
        if analyze_btn:
            with st.spinner("🤖 AI analiz yapıyor, lütfen bekleyin..."):
                try:
                    # Progress bar
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    status_text.text("Özellik çıkarımı yapılıyor...")
                    progress_bar.progress(20)
                    
                    # Analiz yap
                    results = analyzer.analyze_log(log_content)
                    
                    status_text.text("Kategorilendirme yapılıyor...")
                    progress_bar.progress(60)
                    
                    status_text.text("Sonuçlar hazırlanıyor...")
                    progress_bar.progress(100)
                    
                    # Session state'e kaydet
                    analysis_record = {
                        'timestamp': datetime.now().isoformat(),
                        'status': results['status'],
                        'category': results.get('category', 'Unknown'),
                        'total_errors': results.get('total_errors', 0),
                        'confidence': results['confidence'],
                        'log_preview': log_content[:500] + "..." if len(log_content) > 500 else log_content,
                        'results': results
                    }
                    st.session_state.analysis_history.insert(0, analysis_record)
                    st.session_state.current_analysis = results
                    
                    status_text.empty()
                    progress_bar.empty()
                    st.success("✅ Analiz tamamlandı!")
                    st.balloons()
                    
                except Exception as e:
                    st.error(f"❌ Analiz sırasında bir hata oluştu: {str(e)}")
                    st.exception(e)
    
    # Sonuçları göster
    if st.session_state.current_analysis:
        results = st.session_state.current_analysis
        st.markdown("---")
        
        # Status Kartı
        status = results['status']
        status_config = {
            'SUCCESS': {
                'class': 'status-success',
                'emoji': '✅',
                'title': 'Build Başarılı'
            },
            'FAILURE': {
                'class': 'status-failure',
                'emoji': '❌',
                'title': 'Build Başarısız'
            },
            'ABORTED': {
                'class': 'status-aborted',
                'emoji': '⚠️',
                'title': 'Build İptal Edildi'
            },
            'UNSTABLE': {
                'class': 'status-unstable',
                'emoji': '🟡',
                'title': 'Build Kararsız'
            },
            'UNKNOWN': {
                'class': 'status-unknown',
                'emoji': '❓',
                'title': 'Durum Belirlenemedi'
            }
        }
        
        config = status_config.get(status, status_config['UNKNOWN'])
        
        st.markdown(f"""
        <div class="status-card {config['class']}">
            <h2 style="margin: 0; font-size: 2rem;">{config['emoji']} {config['title']}</h2>
            <p style="margin: 0.5rem 0 0 0; font-size: 1.2rem;">Durum: <strong>{status}</strong></p>
            <p style="margin: 0.5rem 0 0 0;">AI Güven Skoru: <strong>{results['confidence']:.1%}</strong></p>
        </div>
        """, unsafe_allow_html=True)
        
        # Metrikler
        st.markdown("### 📊 Hızlı Özet")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Toplam Hata", results.get('total_errors', 0))
        
        with col2:
            st.metric("Hata Kategorisi", results.get('category', 'Bilinmiyor'))
        
        with col3:
            st.metric("Hata Türü Sayısı", results.get('error_type_count', 0))
        
        with col4:
            top_exc = results.get('top_exception', 'Yok')
            if len(top_exc) > 20:
                top_exc = top_exc[:17] + "..."
            st.metric("Ana Exception", top_exc)
        
        # Tab'lar
        tab1, tab2, tab3, tab4 = st.tabs(["📈 Detaylı Analiz", "🔍 Hata Detayları", "💡 Çözüm Önerileri", "📄 Ham Log"])
        
        with tab1:
            col_left, col_right = st.columns([2, 1])
            
            with col_left:
                st.subheader("📊 Hata Kategorileri")
                error_types = results.get('error_types', {})
                if error_types:
                    error_df = pd.DataFrame([
                        {'Kategori': k, 'Sayı': v}
                        for k, v in sorted(error_types.items(), key=lambda x: x[1], reverse=True) if v > 0
                    ])
                    if not error_df.empty:
                        st.bar_chart(error_df.set_index('Kategori'))
                        st.dataframe(error_df, use_container_width=True, hide_index=True)
                    else:
                        st.info("Tespit edilen hata kategorisi yok")
                else:
                    st.info("Hata bilgisi mevcut değil")
            
            with col_right:
                st.subheader("📋 Özet Bilgiler")
                summary_data = {
                    'Özellik': [
                        'Build Durumu',
                        'Ana Kategori',
                        'Toplam Hata',
                        'Hata Türü',
                        'Güven Skoru',
                        'Ana Exception'
                    ],
                    'Değer': [
                        status,
                        results.get('category', 'Bilinmiyor'),
                        results.get('total_errors', 0),
                        results.get('error_type_count', 0),
                        f"{results['confidence']:.1%}",
                        results.get('top_exception', 'Yok')[:30]
                    ]
                }
                st.dataframe(pd.DataFrame(summary_data), use_container_width=True, hide_index=True)
                
                # Features
                if 'features' in results:
                    st.subheader("🔧 Tespit Edilen Özellikler")
                    features = results['features']
                    feature_list = []
                    for key, value in features.items():
                        if value > 0 and key not in ['error_lines', 'total_error_patterns']:
                            feature_name = key.replace('_', ' ').title()
                            feature_list.append(f"{feature_name}: {value}")
                    
                    if feature_list:
                        for feat in feature_list[:10]:
                            st.write(f"• {feat}")
        
        with tab2:
            st.subheader("🔍 Detaylı Hata Analizi")
            
            if results.get('errors'):
                for i, error in enumerate(results['errors'], 1):
                    severity = error.get('severity', 'Orta')
                    severity_class = {
                        'Yüksek': 'error-card-high',
                        'Orta': 'error-card-medium',
                        'Düşük': 'error-card-low'
                    }.get(severity, 'error-card')
                    
                    with st.expander(
                        f"{'🔴' if severity == 'Yüksek' else '🟡' if severity == 'Orta' else '🟢'} "
                        f"Hata #{i}: {error.get('type', 'Bilinmeyen Hata')} ({error.get('count', 0)} adet)",
                        expanded=i==1
                    ):
                        col_a, col_b = st.columns([2, 1])
                        
                        with col_a:
                            st.markdown(f"**📌 Kategori:** {error.get('category', 'Bilinmiyor')}")
                            st.markdown(f"**⚡ Önem Seviyesi:** {severity}")
                            
                            if error.get('message'):
                                st.markdown("**💬 Hata Mesajı:**")
                                st.code(error['message'], language='text')
                            
                            if error.get('explanation'):
                                st.markdown("**📖 Detaylı Açıklama:**")
                                st.info(error['explanation'])
                        
                        with col_b:
                            st.metric("Görülme Sayısı", error.get('count', 0))
                            if error.get('location'):
                                st.markdown(f"**📍 Konum:** {error['location']}")
            else:
                st.success("✅ Tespit edilen hata yok!")
        
        with tab3:
            st.subheader("💡 Çözüm Önerileri ve Root Cause Analizi")
            
            if results.get('recommendations'):
                for i, rec in enumerate(results['recommendations'], 1):
                    st.markdown(f"""
                    <div class="metric-card">
                        <strong>Öneri #{i}:</strong><br>
                        {rec}
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("Bu log için özel çözüm önerisi bulunmuyor.")
        
        with tab4:
            st.subheader("📄 Ham Log İçeriği")
            if results.get('error_snippet'):
                st.code(results['error_snippet'], language='text')
            else:
                st.code(log_content[:5000] if log_content else "Log içeriği yok", language='text')

elif page == "📊 Geçmiş Loglar":
    st.markdown("""
    <div class="main-header">
        <h1>📊 Analiz Geçmişi</h1>
        <p>Daha önce analiz edilen logların listesi</p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.session_state.analysis_history:
        # Filtreleme
        col_filter1, col_filter2, col_filter3 = st.columns(3)
        
        with col_filter1:
            filter_status = st.selectbox(
                "Durum Filtresi",
                ["Tümü", "SUCCESS", "FAILURE", "UNSTABLE", "ABORTED"]
            )
        
        with col_filter2:
            filter_category = st.selectbox(
                "Kategori Filtresi",
                ["Tümü"] + list(set(a['category'] for a in st.session_state.analysis_history))
            )
        
        # Filtrele
        filtered_history = st.session_state.analysis_history
        if filter_status != "Tümü":
            filtered_history = [a for a in filtered_history if a['status'] == filter_status]
        if filter_category != "Tümü":
            filtered_history = [a for a in filtered_history if a['category'] == filter_category]
        
        st.markdown(f"**📋 Toplam {len(filtered_history)} analiz bulundu**")
        st.markdown("---")
        
        # Listele
        for idx, analysis in enumerate(filtered_history):
            timestamp = datetime.fromisoformat(analysis['timestamp'])
            status = analysis['status']
            category = analysis['category']
            
            status_colors = {
                'SUCCESS': '🟢',
                'FAILURE': '🔴',
                'UNSTABLE': '🟡',
                'ABORTED': '🟠'
            }
            
            with st.expander(f"{status_colors.get(status, '⚪')} {timestamp.strftime('%Y-%m-%d %H:%M:%S')} - {status} ({category})"):
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.write(f"**Durum:** {status} | **Kategori:** {category}")
                    st.write(f"**Toplam Hata:** {analysis['total_errors']} | **Güven:** {analysis['confidence']:.1%}")
                    st.write(f"**Log Önizleme:**")
                    st.code(analysis['log_preview'], language='text')
                
                with col2:
                    if st.button("📖 Detayları Gör", key=f"view_{idx}"):
                        st.session_state.current_analysis = analysis['results']
                        st.rerun()
                    
                    if st.button("🗑️ Sil", key=f"delete_{idx}"):
                        st.session_state.analysis_history.pop(st.session_state.analysis_history.index(analysis))
                        st.rerun()
    else:
        st.info("📭 Henüz analiz geçmişi yok. İlk analizinizi yapın!")
        
        # Örnek log göster
        with st.expander("💡 Örnek Log İle Test Edin"):
            sample_log = """Started by timer
Running as SYSTEM
Building in workspace /var/lib/jenkins/workspace/Test
[Pipeline] stage
[Pipeline] { (Build)
Building application...
[INFO] BUILD SUCCESS
[Pipeline] }
[Pipeline] // stage"""
            st.code(sample_log, language='text')
            if st.button("Bu Örneği Analiz Et"):
                with st.spinner("Analiz ediliyor..."):
                    results = analyzer.analyze_log(sample_log)
                    st.session_state.current_analysis = results
                    analysis_record = {
                        'timestamp': datetime.now().isoformat(),
                        'status': results['status'],
                        'category': results.get('category', 'Unknown'),
                        'total_errors': results.get('total_errors', 0),
                        'confidence': results['confidence'],
                        'log_preview': sample_log[:500] + "..." if len(sample_log) > 500 else sample_log,
                        'results': results
                    }
                    st.session_state.analysis_history.insert(0, analysis_record)
                st.success("✅ Analiz tamamlandı! 'Yeni Analiz' sekmesine geçin.")

elif page == "📈 İstatistikler":
    st.markdown("""
    <div class="main-header">
        <h1>📈 İstatistikler ve Analizler</h1>
        <p>Genel istatistikler ve trend analizleri</p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.session_state.analysis_history:
        # Genel İstatistikler
        df_history = pd.DataFrame(st.session_state.analysis_history)
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Toplam Analiz", len(df_history))
        
        with col2:
            success_rate = (df_history['status'] == 'SUCCESS').sum() / len(df_history) * 100
            st.metric("Başarı Oranı", f"{success_rate:.1f}%")
        
        with col3:
            avg_errors = df_history['total_errors'].mean()
            st.metric("Ortalama Hata", f"{avg_errors:.1f}")
        
        with col4:
            avg_confidence = df_history['confidence'].mean() * 100
            st.metric("Ortalama Güven", f"{avg_confidence:.1f}%")
        
        st.markdown("---")
        
        # Kategori Dağılımı
        st.subheader("📊 Kategori Dağılımı")
        category_counts = df_history['category'].value_counts()
        st.bar_chart(category_counts)
        
        # Durum Dağılımı
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            st.subheader("📈 Durum Dağılımı")
            status_counts = df_history['status'].value_counts()
            st.bar_chart(status_counts)
        
        with col_chart2:
            st.subheader("📋 Son 10 Analiz")
            recent = df_history.head(10)[['status', 'category', 'total_errors', 'confidence']]
            st.dataframe(recent, use_container_width=True, hide_index=True)
    else:
        st.info("📭 İstatistik görüntülemek için önce analiz yapın!")

elif page == "🔗 Jenkins Bağlantı":
    st.markdown("""
    <div class="main-header">
        <h1>🔗 Jenkins Bağlantı</h1>
        <p>Jenkins sunucunuza bağlanın ve logları otomatik çekin</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Bağlantı formu
    with st.form("jenkins_connection_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            jenkins_url = st.text_input(
                "Jenkins URL",
                value=st.session_state.jenkins_url or "",
                placeholder="https://jenkins.example.com",
                help="Jenkins sunucu URL'i"
            )
        
        with col2:
            connection_type = st.radio(
                "Bağlantı Tipi",
                ["API Token", "Username/Password"],
                help="API Token önerilir (daha güvenli)"
            )
        
        if connection_type == "API Token":
            col3, col4 = st.columns(2)
            with col3:
                username = st.text_input("Kullanıcı Adı", placeholder="jenkins_user")
            with col4:
                api_token = st.text_input("API Token", type="password", placeholder="11a1a1a1a1a1a1a1a1a1a1a1a1a1")
        else:
            col3, col4 = st.columns(2)
            with col3:
                username = st.text_input("Kullanıcı Adı", placeholder="jenkins_user")
            with col4:
                password = st.text_input("Şifre", type="password")
                api_token = None
        
        connect_btn = st.form_submit_button("🔗 Bağlan", type="primary", use_container_width=True)
        
        if connect_btn:
            if not jenkins_url:
                st.error("Lutfen Jenkins URL'i girin!")
            elif connection_type == "API Token" and (not username or not api_token):
                st.error("Lutfen kullanici adi ve API token girin!")
            elif connection_type == "Username/Password" and (not username or not password):
                st.error("Lutfen kullanici adi ve sifre girin!")
            else:
                with st.spinner("Jenkins sunucusuna baglaniyor..."):
                    try:
                        if connection_type == "API Token":
                            client = JenkinsClient(jenkins_url, username, api_token)
                        else:
                            client = JenkinsClient(jenkins_url, username, password)
                        
                        # Bağlantıyı test et
                        test_result = client.test_connection()
                        
                        if test_result['success']:
                            st.session_state.jenkins_client = client
                            st.session_state.jenkins_url = jenkins_url
                            st.session_state.jenkins_connected = True
                            st.success(f"✅ Baglanti basarili! Jenkins versiyonu: {test_result.get('jenkins_version', 'Unknown')}")
                            st.rerun()
                        else:
                            st.error(f"❌ Baglanti hatasi: {test_result.get('message', 'Bilinmeyen hata')}")
                    except Exception as e:
                        st.error(f"❌ Hata: {str(e)}")
    
    # Bağlantı durumu
    if st.session_state.jenkins_connected and st.session_state.jenkins_client:
        st.info(f"✅ Jenkins sunucusuna bagli: {st.session_state.jenkins_url}")
        if st.button("🔌 Baglantiyi Kes"):
            st.session_state.jenkins_client = None
            st.session_state.jenkins_url = None
            st.session_state.jenkins_connected = False
            st.rerun()

elif page == "📋 Job Listesi":
    st.markdown("""
    <div class="main-header">
        <h1>📋 Job Listesi</h1>
        <p>Jenkins job'larını görüntüleyin ve logları analiz edin</p>
    </div>
    """, unsafe_allow_html=True)
    
    if not st.session_state.jenkins_connected or not st.session_state.jenkins_client:
        st.warning("⚠️ Lutfen once Jenkins sunucusuna baglanin!")
        st.info("Jenkins Baglanti sayfasindan baglanti yapabilirsiniz.")
    else:
        client = st.session_state.jenkins_client
        
        # Job listesi
        with st.spinner("Job listesi yukleniyor..."):
            jobs = client.get_jobs()
        
        if jobs:
            st.success(f"✅ {len(jobs)} job bulundu")
            
            # Filtreleme
            col1, col2 = st.columns(2)
            with col1:
                search_term = st.text_input("🔍 Job Ara", placeholder="Job adi ile filtrele...")
            with col2:
                status_filter = st.selectbox("Durum Filtresi", ["Tumu", "Basarisiz", "Basarili", "Kararsiz"])
            
            # Filtrele
            filtered_jobs = jobs
            if search_term:
                filtered_jobs = [j for j in filtered_jobs if search_term.lower() in j['name'].lower()]
            if status_filter == "Basarisiz":
                filtered_jobs = [j for j in filtered_jobs if j['status'] in ['red', 'red_anime']]
            elif status_filter == "Basarili":
                filtered_jobs = [j for j in filtered_jobs if j['status'] in ['blue', 'blue_anime']]
            elif status_filter == "Kararsiz":
                filtered_jobs = [j for j in filtered_jobs if j['status'] in ['yellow', 'yellow_anime']]
            
            st.write(f"**Gosterilen:** {len(filtered_jobs)} job")
            
            # Job listesi
            for job in filtered_jobs:
                with st.expander(f"{job['name']} - {job['status']}"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.write(f"**Durum:** {job['status']}")
                    with col2:
                        st.write(f"**Saglik Skoru:** {job['health_score']}")
                    with col3:
                        if st.button(f"📊 Build'leri Gor", key=f"builds_{job['name']}"):
                            st.session_state.selected_job = job['name']
                            st.rerun()
                    
                    # Build listesi
                    if st.session_state.get('selected_job') == job['name']:
                        with st.spinner("Build listesi yukleniyor..."):
                            builds = client.get_builds(job['name'], limit=20)
                        
                        if builds:
                            st.write(f"**Son {len(builds)} build:**")
                            for build in builds:
                                col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
                                with col1:
                                    st.write(f"Build #{build['number']}")
                                with col2:
                                    st.write(f"Durum: {build['result']}")
                                with col3:
                                    st.write(f"Tarih: {build['date']}")
                                with col4:
                                    if st.button("📥 Log Cek", key=f"log_{job['name']}_{build['number']}"):
                                        with st.spinner(f"Build #{build['number']} log'u cekiliyor..."):
                                            log_content = client.get_build_log(job['name'], build['number'])
                                            if log_content:
                                                # Analiz et
                                                results = analyzer.analyze_log(log_content)
                                                
                                                # Sonuçları göster
                                                st.success(f"✅ Analiz tamamlandi! Durum: {results['status']}, Kategori: {results.get('category', 'Unknown')}")
                                                
                                                # Session state'e kaydet
                                                analysis_record = {
                                                    'timestamp': datetime.now().isoformat(),
                                                    'job_name': job['name'],
                                                    'build_number': build['number'],
                                                    'status': results['status'],
                                                    'category': results.get('category', 'Unknown'),
                                                    'confidence': results['confidence'],
                                                    'results': results
                                                }
                                                st.session_state.analysis_history.insert(0, analysis_record)
                                                
                                                # Detayları göster
                                                st.json(results)
                                            else:
                                                st.error("Log cekilemedi!")
        else:
            st.warning("Job bulunamadi!")

elif page == "⚡ Batch Analiz":
    st.markdown("""
    <div class="main-header">
        <h1>⚡ Batch Analiz</h1>
        <p>Çoklu build loglarını toplu olarak analiz edin</p>
    </div>
    """, unsafe_allow_html=True)
    
    if not st.session_state.jenkins_connected or not st.session_state.jenkins_client:
        st.warning("⚠️ Lutfen once Jenkins sunucusuna baglanin!")
    else:
        client = st.session_state.jenkins_client
        
        col1, col2 = st.columns(2)
        with col1:
            job_name = st.selectbox(
                "Job Secin",
                options=[j['name'] for j in client.get_jobs()] if client else [],
                help="Analiz edilecek job'u secin"
            )
        
        with col2:
            build_count = st.number_input(
                "Analiz Edilecek Build Sayisi",
                min_value=1,
                max_value=50,
                value=10,
                help="Son N build'i analiz edecek"
            )
        
        if st.button("🚀 Batch Analiz Baslat", type="primary", use_container_width=True):
            if job_name:
                with st.spinner("Build listesi yukleniyor..."):
                    builds = client.get_builds(job_name, limit=build_count)
                
                if builds:
                    st.write(f"**{len(builds)} build bulundu. Analiz basliyor...**")
                    
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    results_list = []
                    
                    for i, build in enumerate(builds):
                        status_text.text(f"Analiz ediliyor: Build #{build['number']} ({i+1}/{len(builds)})")
                        progress_bar.progress((i + 1) / len(builds))
                        
                        try:
                            log_content = client.get_build_log(job_name, build['number'])
                            if log_content:
                                results = analyzer.analyze_log(log_content)
                                results_list.append({
                                    'build_number': build['number'],
                                    'build_date': build['date'],
                                    'build_result': build['result'],
                                    'status': results['status'],
                                    'category': results.get('category', 'Unknown'),
                                    'confidence': results['confidence'],
                                    'total_errors': results.get('total_errors', 0)
                                })
                        except Exception as e:
                            st.warning(f"Build #{build['number']} analiz edilemedi: {e}")
                    
                    if results_list:
                        df_batch = pd.DataFrame(results_list)
                        st.session_state.batch_results = df_batch
                        
                        # Sonuçları göster
                        st.success(f"✅ {len(results_list)} build analiz edildi!")
                        
                        # Özet istatistikler
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("Toplam Build", len(df_batch))
                        with col2:
                            failure_count = len(df_batch[df_batch['status'] == 'FAILURE'])
                            st.metric("Basarisiz", failure_count, f"{failure_count/len(df_batch)*100:.1f}%")
                        with col3:
                            avg_confidence = df_batch['confidence'].mean()
                            st.metric("Ortalama Guven", f"{avg_confidence:.1%}")
                        with col4:
                            total_errors = df_batch['total_errors'].sum()
                            st.metric("Toplam Hata", total_errors)
                        
                        # Detaylı sonuçlar
                        st.subheader("📊 Detayli Sonuclar")
                        st.dataframe(df_batch, use_container_width=True, hide_index=True)
                        
                        # Grafikler
                        col1, col2 = st.columns(2)
                        with col1:
                            st.subheader("Status Dagilimi")
                            status_counts = df_batch['status'].value_counts()
                            st.bar_chart(status_counts)
                        
                        with col2:
                            st.subheader("Kategori Dagilimi")
                            category_counts = df_batch['category'].value_counts()
                            st.bar_chart(category_counts)
                        
                        # Export
                        st.subheader("📥 Export")
                        csv = df_batch.to_csv(index=False).encode('utf-8-sig')
                        st.download_button("CSV Indir", csv, f"batch_analiz_{job_name}_{datetime.now().strftime('%Y%m%d')}.csv", "text/csv")
                    else:
                        st.error("Hicbir build analiz edilemedi!")
                else:
                    st.warning("Build bulunamadi!")
            else:
                st.error("Lutfen bir job secin!")

elif page == "📉 Trend Analizi":
    st.markdown("""
    <div class="main-header">
        <h1>📉 Trend Analizi</h1>
        <p>Zaman içindeki trendleri ve değişimleri analiz edin</p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.session_state.analysis_history:
        df_history = pd.DataFrame(st.session_state.analysis_history)
        
        # Tarih sütunu ekle
        if 'timestamp' in df_history.columns:
            df_history['date'] = pd.to_datetime(df_history['timestamp']).dt.date
        
        # Filtreleme
        col1, col2 = st.columns(2)
        with col1:
            date_range = st.date_input(
                "Tarih Araligi",
                value=(df_history['date'].min() if 'date' in df_history.columns else None, 
                       df_history['date'].max() if 'date' in df_history.columns else None),
                help="Analiz edilecek tarih araligini secin"
            )
        
        with col2:
            category_filter = st.multiselect(
                "Kategori Filtresi",
                options=df_history['category'].unique() if 'category' in df_history.columns else [],
                help="Sadece secili kategorileri goster"
            )
        
        # Filtrele
        filtered_df = df_history.copy()
        if 'date' in filtered_df.columns and date_range:
            if isinstance(date_range, tuple) and len(date_range) == 2:
                filtered_df = filtered_df[
                    (filtered_df['date'] >= date_range[0]) & 
                    (filtered_df['date'] <= date_range[1])
                ]
        if category_filter:
            filtered_df = filtered_df[filtered_df['category'].isin(category_filter)]
        
        if len(filtered_df) > 0:
            # Zaman serisi grafikleri
            st.subheader("📈 Zaman Serisi Analizi")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Status trendi
                if 'date' in filtered_df.columns:
                    status_trend = filtered_df.groupby(['date', 'status']).size().unstack(fill_value=0)
                    st.line_chart(status_trend)
                    st.caption("Status Trendi (Gunluk)")
            
            with col2:
                # Güven skoru trendi
                if 'date' in filtered_df.columns and 'confidence' in filtered_df.columns:
                    confidence_trend = filtered_df.groupby('date')['confidence'].mean()
                    st.line_chart(confidence_trend)
                    st.caption("Ortalama Guven Skoru Trendi")
            
            # Kategori trendi
            st.subheader("📊 Kategori Trendi")
            if 'date' in filtered_df.columns:
                category_trend = filtered_df.groupby(['date', 'category']).size().unstack(fill_value=0)
                st.area_chart(category_trend)
            
            # İstatistikler
            st.subheader("📈 Trend Istatistikleri")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if 'date' in filtered_df.columns:
                    daily_avg = filtered_df.groupby('date').size().mean()
                    st.metric("Gunluk Ortalama Analiz", f"{daily_avg:.1f}")
            
            with col2:
                if 'confidence' in filtered_df.columns:
                    confidence_change = filtered_df['confidence'].iloc[-1] - filtered_df['confidence'].iloc[0] if len(filtered_df) > 1 else 0
                    st.metric("Guven Skoru Degisimi", f"{confidence_change:+.2%}")
            
            with col3:
                failure_rate = (filtered_df['status'] == 'FAILURE').sum() / len(filtered_df) * 100
                st.metric("Basarisizlik Orani", f"{failure_rate:.1f}%")
        else:
            st.info("Secilen filtreler icin veri bulunamadi!")
    else:
        st.info("📭 Trend analizi icin once analiz yapin!")

elif page == "📈 Dashboard":
    st.markdown("""
    <div class="main-header">
        <h1>📈 Dashboard</h1>
        <p>Analiz istatistikleri ve görselleştirmeler</p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.session_state.analysis_history:
        df_history = pd.DataFrame(st.session_state.analysis_history)
        
        # Metrikler
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Toplam Analiz", len(df_history))
        with col2:
            success_count = len(df_history[df_history['status'] == 'SUCCESS'])
            st.metric("Basarili", success_count, f"{success_count/len(df_history)*100:.1f}%")
        with col3:
            failure_count = len(df_history[df_history['status'] == 'FAILURE'])
            st.metric("Basarisiz", failure_count, f"{failure_count/len(df_history)*100:.1f}%")
        with col4:
            avg_confidence = df_history['confidence'].mean() if 'confidence' in df_history.columns else 0
            st.metric("Ortalama Guven", f"{avg_confidence:.1%}")
        
        # Grafikler
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Status Dagilimi")
            status_counts = df_history['status'].value_counts()
            st.bar_chart(status_counts)
        
        with col2:
            st.subheader("Kategori Dagilimi")
            if 'category' in df_history.columns:
                category_counts = df_history['category'].value_counts().head(10)
                st.bar_chart(category_counts)
        
        # Export
        st.subheader("📥 Export")
        col1, col2, col3 = st.columns(3)
        with col1:
            csv = df_history.to_csv(index=False).encode('utf-8-sig')
            st.download_button("CSV Indir", csv, "analiz_sonuclari.csv", "text/csv")
        with col2:
            json_str = df_history.to_json(orient='records', indent=2)
            st.download_button("JSON Indir", json_str.encode('utf-8'), "analiz_sonuclari.json", "application/json")
    else:
        st.info("📭 Dashboard goruntulemek icin once analiz yapin!")

elif page == "ℹ️ Hakkında":
    st.markdown("""
    <div class="main-header">
        <h1>ℹ️ Hakkında</h1>
        <p>Jenkins Log Analiz AI Sistemi</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    ### 🤖 Sistem Özellikleri
    
    **AI/ML Tabanlı Analiz:**
    - ✅ TF-IDF Vektörizasyonu (5000 özellik)
    - ✅ RandomForest Classifier (Status ve Kategori tahmini)
    - ✅ Rule-based Pattern Matching
    - ✅ Hybrid Analiz Yöntemi
    
    **Desteklenen Kategoriler:**
    - 📊 19 farklı hata kategorisi
    - 🔍 Detaylı root cause analizi
    - 💡 Çözüm önerileri
    - 📈 İstatistiksel analiz
    
    **Özellikler:**
    - 🚀 Hızlı analiz
    - 📊 Görsel dashboard
    - 📝 Geçmiş log kayıtları
    - 🎯 Yüksek doğruluk oranı
    
    ### 📚 Teknik Detaylar
    
    Bu sistem, Jenkins build loglarını analiz etmek için geliştirilmiştir:
    - **Dataset:** 26,651 örnek üzerinde eğitilmiş
    - **Model:** RandomForest (100 estimators)
    - **Vektörizasyon:** TF-IDF (1-2 n-gram)
    - **Doğruluk:** Status %100, Kategori %100 (test setinde)
    
    ### 🛠️ Geliştirici
    
    TF-IDF ve Machine Learning tabanlı log analiz sistemi.
    """)
