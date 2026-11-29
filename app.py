import os
import requests
import pandas as pd
import streamlit as st
from google import genai

# Page Configuration
st.set_page_config(
    page_title="Urban Air Quality Assistant",
    page_icon="🌍",
    layout="wide"
)

# Header & Description
st.title("🌍 Urban Air Quality Assistant")
st.caption(
    "Real-time urban air pollution tracking, 24-hour trend forecasting, and AI-powered personalized health guidance."
)

# Secure Gemini Client Initialization
api_key = os.environ.get("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
client = genai.Client(api_key=api_key) if api_key else None


# Helper: Geocode City Name using Open-Meteo Geocoding API
@st.cache_data(ttl=3600, show_spinner=False)
def get_coordinates(city_name: str):
    """Fetches latitude, longitude, and resolved location name for a given city."""
    if not city_name or not city_name.strip():
        return None, None, None
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city_name.strip(), "count": 1, "language": "en", "format": "json"}
    try:
        res = requests.get(url, params=params, timeout=10)
        res.raise_for_status()
        results = res.json().get("results")
        if results:
            loc = results[0]
            resolved = f"{loc.get('name')}, {loc.get('country', '')}".strip(", ")
            return loc["latitude"], loc["longitude"], resolved
    except requests.RequestException:
        return None, None, None
    return None, None, None


# Helper: Fetch Air Quality Data from Open-Meteo Air Quality API
@st.cache_data(ttl=900, show_spinner=False)
def get_air_quality(lat: float, lon: float):
    """Fetches current and 24-hour hourly air pollutant levels."""
    url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "us_aqi,pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,ozone",
        "hourly": "us_aqi,pm2_5,pm10",
        "forecast_days": 1,
    }
    try:
        res = requests.get(url, params=params, timeout=10)
        res.raise_for_status()
        return res.json()
    except requests.RequestException:
        return None


def get_aqi_category(aqi_val):
    """Returns human-readable air quality category based on US AQI."""
    if aqi_val is None:
        return "Unknown"
    if aqi_val <= 50:
        return "Good"
    if aqi_val <= 
    
