import os
import requests
import pandas as pd
import streamlit as st
from google import genai

# Page Configuration
st.set_page_config(
    page_title="Urban Air Quality Assistant",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Accessibility: Semantic HTML & Skip-to-Content / Screen-Reader Landmarks
st.markdown(
    """
    <style>
    .sr-only {
        position: absolute;
        width: 1px;
        height: 1px;
        padding: 0;
        margin: -1px;
        overflow: hidden;
        clip: rect(0, 0, 0, 0);
        border: 0;
    }
    </style>
    <div role="banner" aria-label="Urban Air Quality Assistant Header"></div>
    """,
    unsafe_allow_html=True
)

# Header & Description
st.title("🌍 Urban Air Quality Assistant")
st.caption("Real-time urban air pollution tracking, 24-hour forecast, and AI-powered health insights.")

# Sidebar Settings with Accessible Labels & Help Text
with st.sidebar:
    st.header("Configuration & Accessibility")
    api_key = os.environ.get("GEMINI_API_KEY") or st.text_input(
        "Google Gemini API Key",
        type="password",
        placeholder="Paste your GEMINI_API_KEY here",
        help="Optional: Enter your Google Gemini API key to unlock personalized AI health advisories."
    )
    user_group = st.selectbox(
        "Health Sensitivity Profile",
        options=["General Public", "Children & Elderly", "Asthma / Respiratory Condition", "Outdoor Athletes"],
        index=0,
        help="Select your profile to tailor air quality precautions for your specific health needs."
    )
    st.caption("All pollutant metrics follow official US EPA Air Quality Index (AQI) thresholds.")

client = genai.Client(api_key=api_key) if api_key else None


# Helper: Geocode City Name using Open-Meteo Geocoding API
@st.cache_data(ttl=3600, show_spinner=False)
def get_coordinates(city_name: str):
    """Fetches latitude, longitude, and resolved name for a given city."""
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


# Helper: Fetch Air Quality Data from Open-Meteo
@st.cache_data(ttl=900, show_spinner=False)
def get_air_quality(lat: float, lon: float):
    """Fetches current and 24-hour hourly air quality metrics."""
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


# Helper: Categorize US AQI Value
def get_aqi_category(aqi_val):
    """Returns human-readable air quality category based on US AQI standards."""
    if aqi_val is None:
        return "Unknown"
    if aqi_val <= 50:
        return "Good"
    elif aqi_val <= 100:
        return "Moderate"
    elif aqi_val <= 150:
        return "Unhealthy for Sensitive Groups"
    elif aqi_val <= 200:
        return "Unhealthy"
    elif aqi_val <= 300:
        return "Very Unhealthy"
    else:
        return "Hazardous"


# Helper: Rule-based Fallback Advice (Works even without API Key)
def get_fallback_advice(aqi_val, profile: str = "General Public") -> str:
    """Provides accessible, non-color-dependent health guidance when AI key is absent."""
    category = get_aqi_category(aqi_val)
    if category == "Good":
        return f"[{category}] Air quality is satisfactory for {profile}. Normal outdoor activities are safe."
    elif category == "Moderate":
        return f"[{category}] Acceptable air quality. {profile} with high sensitivity should limit prolonged outdoor exertion."
    elif category in ("Unhealthy for Sensitive Groups", "Unhealthy"):
        return f"[{category}] Reduce prolonged or heavy outdoor exertion. Keep windows closed and wear an N95 mask outdoors."
    elif category in ("Very Unhealthy", "Hazardous"):
        return f"[{category}] Health alert: Avoid all outdoor physical activity. Use indoor air filtration if available."
    return "Air quality status unavailable. Check local advisories."


# Main Search Form (Keyboard-accessible via Enter key & Submit button)
st.subheader("Location Air Quality Lookup")
with st.form(key="aqi_search_form"):
    city_input = st.text_input(
        "City Name",
        value="New Delhi",
        placeholder="e.g., New Delhi, Mumbai, Bengaluru, London",
        help="Enter a city name and press Enter or click Check Air Quality."
    )
    submitted = st.form_submit_button(
        "Check Air Quality",
        type="primary",
        help="Fetch live pollutant levels, 24-hour forecast, and health recommendations."
    )

if submitted:
    if not city_input.strip():
        st.warning("Please enter a valid city name before searching.")
    else:
        with st.spinner(f"Fetching live air quality data for {city_input.strip()}..."):
            lat, lon, resolved_name = get_coordinates(city_input)
            if lat is None or lon is None:
                st.error("City not found. Please verify the spelling and try again.")
            else:
                aq_data = get_air_quality(lat, lon)
                if not aq_data or "current" not in aq_data:
                    st.error("Unable to retrieve air quality metrics right now. Please try again later.")
                else:
                    current = aq_data["current"]
                    aqi = current.get("us_aqi")
                    category = get_aqi_category(aqi)

                    st.success(f"Air Quality Report for **{resolved_name}** — Status: **{category}**")
                    st.caption(f"Coordinates: {lat:.2f}°N, {lon:.2f}°E | Profile: {user_group}")

                    # Key Metrics Display with Text Labels (Accessible beyond color cues)
                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("US AQI", f"{aqi}", delta=category, help="Overall US EPA Air Quality Index")
                    col2.metric("PM 2.5", f"{current.get('pm2_5', 'N/A')} µg/m³", help="Fine particulate matter (<2.5 µm)")
                    col3.metric("PM 10", f"{current.get('pm10', 'N/A')} µg/m³", help="Coarse particulate matter (<10 µm)")
                    col4.metric("Ozone (O₃)", f"{current.get('ozone', 'N/A')} µg/m³", help="Ground-level ozone concentration")

                    # Secondary Pollutants Breakdown
                    with st.expander("View Additional Pollutants (NO₂ & CO)", expanded=False):
                        st.write(f"- **Nitrogen Dioxide (NO₂):** {current.get('nitrogen_dioxide', 'N/A')} µg/m³")
                        st.write(f"- **Carbon Monoxide (CO):** {current.get('carbon_monoxide', 'N/A')} µg/m³")
                        st.caption("Detailed gas pollutant readings from Open-Meteo Atmospheric Monitoring.")

                    # 24-Hour Forecast Chart + Screen-Reader Accessible Data Table
                    if "hourly" in aq_data and "time" in aq_data["hourly"]:
                        st.subheader("24-Hour AQI Forecast")
                        df = pd.DataFrame({
                            "Time": pd.to_datetime(aq_data["hourly"]["time"]),
                            "US AQI": aq_data["hourly"]["us_aqi"],
                            "PM 2.5 (µg/m³)": aq_data["hourly"]["pm2_5"],
                            "PM 10 (µg/m³)": aq_data["hourly"]["pm10"],
                        }).set_index("Time")

                        st.line_chart(df[["US AQI"]])
                        st.caption("Visual chart showing hourly US AQI trends over the next 24 hours.")

                        # Accessible tabular alternative for screen readers
                        with st.expander("View Accessible Data Table (24-Hour Hourly Values)", expanded=False):
                            st.dataframe(df, use_container_width=True)
                            st.caption("Tabular representation of hourly air quality metrics for assistive technologies.")

                    # AI Health Recommendations + Guaranteed Fallback
                    st.subheader("Health & Safety Guidance")
                    if client:
                        try:
                            prompt = (
                                f"The current air quality in {resolved_name} has a US AQI of {aqi} ({category}), "
                                f"PM2.5 is {current.get('pm2_5')} µg/m³, and PM10 is {current.get('pm10')} µg/m³. "
                                f"Target audience: {user_group}. "
                                "Provide 3 concise, actionable health precautions."
                            )
                            response = client.models.generate_content(
                                model="gemini-2.5-flash",
                                contents=prompt
                            )
                            st.info(response.text)
                        except Exception:
                            st.info(get_fallback_advice(aqi, user_group))
                    else:
                        st.info(get_fallback_advice(aqi, user_group))
                        
