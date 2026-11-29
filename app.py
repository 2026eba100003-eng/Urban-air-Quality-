import os
import requests
import pandas as pd
import streamlit as st
from google import generativeai

# Page Config
st.set_page_config(page_title="Urban Air Quality Assistant", page_icon="🌬️", layout="wide")
st.title("🌬️ Urban Air Quality Assistant")
st.caption("Real-time urban air pollution tracking and AI-powered health recommendations")

# Gemini Client Setup
api_key = os.environ.get("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
client = genai.Client(api_key=api_key) if api_key else None

# Helper: Geocode City Name using Open-Meteo Geocoding API
@st.cache_data(ttl=3600)
def get_coordinates(city_name: str):
    url = f"https://geocoding-api.open-meteo.com/v1/search?name={city_name}&count=1&language=en&format=json"
    res = requests.get(url, timeout=10).json()
    if "results" in res and len(res["results"]) > 0:
        loc = res["results"][0]
        return loc["latitude"], loc["longitude"], f"{loc['name']}, {loc.get('country', '')}"
    return None, None, None

# Helper: Fetch Air Quality Data from Open-Meteo
@st.cache_data(ttl=900)
def get_air_quality(lat: float, lon: float):
    url = (
        f"https://air-quality-api.open-meteo.com/v1/air-quality?"
        f"latitude={lat}&longitude={lon}"
        f"&current=us_aqi,pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,ozone"
        f"&hourly=us_aqi,pm2_5,pm10"
        f"&forecast_days=1"
    )
    return requests.get(url, timeout=10).json()

# Sidebar Inputs
with st.sidebar:
    st.header("Location & Profile")
    city = st.text_input("Enter City", value="New Delhi")
    sensitivity = st.selectbox(
        "Health Profile",
        ["General Adult", "Asthma / Respiratory Condition", "Child / Elderly", "Outdoor Athlete"]
    )
    if not api_key:
        st.warning("Add `GEMINI_API_KEY` in Streamlit Secrets to enable AI insights.")

# Main App Logic
if city:
    lat, lon, resolved_name = get_coordinates(city)
    if not lat:
        st.error("City not found. Try another major city name.")
    else:
        data = get_air_quality(lat, lon)
        curr = data.get("current", {})
        aqi = curr.get("us_aqi", 0)

        st.subheader(f"Current Air Quality in {resolved_name}")

        # Top Metrics Row
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("US AQI", f"{aqi}")
        col2.metric("PM2.5 (µg/m³)", f"{curr.get('pm2_5', 'N/A')}")
        col3.metric("PM10 (µg/m³)", f"{curr.get('pm10', 'N/A')}")
        col4.metric("Ozone O₃ (µg/m³)", f"{curr.get('ozone', 'N/A')}")

        # Hourly Trend Chart
        hourly = data.get("hourly", {})
        if hourly:
            df = pd.DataFrame({
                "Time": pd.to_datetime(hourly["time"]),
                "US AQI": hourly["us_aqi"],
                "PM2.5": hourly["pm2_5"]
            }).set_index("Time")
            st.subheader("24-Hour Air Quality Forecast")
            st.line_chart(df[["US AQI", "PM2.5"]])

        # Gemini AI Advisory & Assistant
        st.subheader("🤖 AI Health & Action Advisory")
        if client:
            prompt = (
                f"You are an Urban Air Quality Assistant. Location: {resolved_name}. "
                f"Current US AQI: {aqi}, PM2.5: {curr.get('pm2_5')} µg/m³, PM10: {curr.get('pm10')} µg/m³, "
                f"NO2: {curr.get('nitrogen_dioxide')} µg/m³, O3: {curr.get('ozone')} µg/m³. "
                f"User profile: {sensitivity}. "
                f"Provide 3 concise, actionable bullet points on outdoor safety, mask/purifier use, and best time to go outside today."
            )
            with st.spinner("Generating personalized health guidance..."):
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )
                st.markdown(response.text)

            # Interactive Follow-up Question
            user_q = st.text_input("Ask the assistant a follow-up question (e.g., 'Is it safe to jog at 6 PM?'):")
            if user_q:
                q_response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=f"Context: {prompt}\nUser question: {user_q}\nAnswer concisely:"
                )
                st.info(q_response.text)
        else:
            st.info("Configure your Gemini API key to generate personalized recommendations.")
