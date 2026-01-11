"""
UI Enhancement Components - Modern animasyonlar, toast notifications, vb.
"""

import streamlit as st
from datetime import datetime
import time

def show_toast(message: str, type: str = "success", duration: int = 3):
    """Toast notification göster"""
    icon_map = {
        "success": "✅",
        "error": "❌",
        "warning": "⚠️",
        "info": "ℹ️"
    }
    
    color_map = {
        "success": "#10b981",
        "error": "#ef4444",
        "warning": "#f59e0b",
        "info": "#3b82f6"
    }
    
    icon = icon_map.get(type, "ℹ️")
    color = color_map.get(type, "#3b82f6")
    
    st.markdown(f"""
    <div style="
        position: fixed;
        top: 20px;
        right: 20px;
        background: white;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        border-left: 4px solid {color};
        z-index: 9999;
        animation: slideIn 0.3s ease-out;
    ">
        <div style="display: flex; align-items: center; gap: 0.5rem;">
            <span style="font-size: 1.2rem;">{icon}</span>
            <span>{message}</span>
        </div>
    </div>
    <style>
        @keyframes slideIn {{
            from {{
                transform: translateX(400px);
                opacity: 0;
            }}
            to {{
                transform: translateX(0);
                opacity: 1;
            }}
        }}
    </style>
    """, unsafe_allow_html=True)

def create_metric_card(title: str, value: str, change: str = None, icon: str = "📊"):
    """Modern metric card oluştur"""
    change_color = "#10b981" if change and change.startswith("+") else "#ef4444" if change and change.startswith("-") else "#6b7280"
    
    return f"""
    <div style="
        background: linear-gradient(135deg, #ffffff 0%, #faf5ff 100%);
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(139, 92, 246, 0.1);
        border-left: 4px solid #8b5cf6;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
        margin-bottom: 1rem;
    " onmouseover="this.style.transform='translateY(-5px)'; this.style.boxShadow='0 6px 20px rgba(139, 92, 246, 0.2)'"
       onmouseout="this.style.transform='translateY(0)'; this.style.boxShadow='0 4px 15px rgba(139, 92, 246, 0.1)'">
        <div style="display: flex; align-items: center; justify-content: space-between;">
            <div>
                <div style="font-size: 0.9rem; color: #6b7280; margin-bottom: 0.5rem;">{title}</div>
                <div style="font-size: 2rem; font-weight: 700; color: #7c3aed; margin-bottom: 0.25rem;">{value}</div>
                {f'<div style="font-size: 0.85rem; color: {change_color};">{change}</div>' if change else ''}
            </div>
            <div style="font-size: 2.5rem; opacity: 0.3;">{icon}</div>
        </div>
    </div>
    """

def create_status_badge(status: str):
    """Status badge oluştur"""
    status_map = {
        "SUCCESS": ("✅", "#10b981", "Başarılı"),
        "FAILURE": ("❌", "#ef4444", "Başarısız"),
        "UNSTABLE": ("⚠️", "#f59e0b", "Kararsız"),
        "ABORTED": ("⏹️", "#f59e0b", "İptal Edildi"),
        "UNKNOWN": ("❓", "#6b7280", "Bilinmiyor")
    }
    
    icon, color, label = status_map.get(status, ("❓", "#6b7280", status))
    
    return f"""
    <span style="
        display: inline-block;
        padding: 0.4rem 0.8rem;
        border-radius: 20px;
        background: {color}15;
        color: {color};
        font-weight: 600;
        font-size: 0.85rem;
        border: 1px solid {color}40;
    ">
        {icon} {label}
    </span>
    """

def create_category_badge(category: str):
    """Category badge oluştur"""
    return f"""
    <span style="
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%);
        color: white;
        font-weight: 600;
        font-size: 0.85rem;
        margin: 0.2rem;
    ">
        {category}
    </span>
    """

def create_loading_spinner(message: str = "Yükleniyor..."):
    """Modern loading spinner"""
    return f"""
    <div style="
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 2rem;
    ">
        <div style="
            width: 50px;
            height: 50px;
            border: 4px solid #e5e7eb;
            border-top: 4px solid #8b5cf6;
            border-radius: 50%;
            animation: spin 1s linear infinite;
        "></div>
        <div style="margin-top: 1rem; color: #6b7280;">{message}</div>
    </div>
    <style>
        @keyframes spin {{
            0% {{ transform: rotate(0deg); }}
            100% {{ transform: rotate(360deg); }}
        }}
    </style>
    """

def create_progress_bar(current: int, total: int, label: str = ""):
    """Modern progress bar"""
    percentage = (current / total * 100) if total > 0 else 0
    
    return f"""
    <div style="margin: 1rem 0;">
        <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
            <span style="font-weight: 600; color: #374151;">{label}</span>
            <span style="color: #6b7280;">{current}/{total} ({percentage:.1f}%)</span>
        </div>
        <div style="
            width: 100%;
            height: 8px;
            background: #e5e7eb;
            border-radius: 4px;
            overflow: hidden;
        ">
            <div style="
                width: {percentage}%;
                height: 100%;
                background: linear-gradient(90deg, #8b5cf6 0%, #7c3aed 50%, #6d28d9 100%);
                transition: width 0.3s ease;
                border-radius: 4px;
            "></div>
        </div>
    </div>
    """

def create_glass_card(content: str, title: str = None):
    """Glassmorphism card"""
    return f"""
    <div style="
        background: rgba(255, 255, 255, 0.7);
        backdrop-filter: blur(10px);
        border-radius: 15px;
        padding: 1.5rem;
        box-shadow: 0 8px 32px rgba(139, 92, 246, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.3);
        margin-bottom: 1rem;
    ">
        {f'<h3 style="margin-top: 0; color: #6d28d9;">{title}</h3>' if title else ''}
        {content}
    </div>
    """

