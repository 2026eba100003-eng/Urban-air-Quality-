import os
import py_compile
from unittest.mock import patch, MagicMock
import pytest
from app import get_aqi_category, get_coordinates, get_air_quality, get_fallback_advice


def test_required_files_exist():
    assert os.path.exists("app.py"), "app.py is missing"
    assert os.path.exists("requirements.txt"), "requirements.txt is missing"


def test_app_syntax():
    py_compile.compile("app.py", doraise=True)


def test_no_hardcoded_api_keys():
    with open("app.py", "r", encoding="utf-8") as f:
        content = f.read()
    assert "AIza" not in content, "Hardcoded Google API key detected"


def test_aqi_categorization():
    assert get_aqi_category(35) == "Good"
    assert get_aqi_category(75) == "Moderate"
    assert get_aqi_category(125) == "Unhealthy for Sensitive Groups"
    assert get_aqi_category(175) == "Unhealthy"
    assert get_aqi_category(250) == "Very Unhealthy"
    assert get_aqi_category(350) == "Hazardous"
    assert get_aqi_category(None) == "Unknown"


def test_fallback_advice():
    advice_good = get_fallback_advice(30, "General Public")
    assert "Good" in advice_good
    advice_haz = get_fallback_advice(320, "Asthma / Respiratory Condition")
    assert "Hazardous" in advice_haz


@patch("app.requests.get")
def test_get_coordinates_mocked(mock_get):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "results": [{"name": "New Delhi", "country": "India", "latitude": 28.61, "longitude": 77.23}]
    }
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    lat, lon, name = get_coordinates("New Delhi")
    assert lat == 28.61
    assert lon == 77.23
    assert "New Delhi" in name


def test_get_coordinates_empty_input():
    lat, lon, name = get_coordinates("   ")
    assert lat is None and lon is None and name is None


@patch("app.requests.get")
def test_get_air_quality_mocked(mock_get):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "current": {"us_aqi": 142, "pm2_5": 55.4, "pm10": 98.1, "ozone": 40.0},
        "hourly": {"time": ["2026-11-30T00:00"], "us_aqi": [142], "pm2_5": [55.4], "pm10": [98.1]}
    }
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    data = get_air_quality(28.61, 77.23)
    assert data is not None
    assert data["current"]["us_aqi"] == 142


def test_accessibility_features():
    with open("app.py", "r", encoding="utf-8") as f:
        content = f.read()
    assert "help=" in content, "Missing accessibility help tooltips"
    assert "st.caption" in content, "Missing descriptive captions"
    assert "aria-label" in content, "Missing ARIA landmark attributes"
    assert "st.dataframe" in content, "Missing tabular screen-reader alternative for charts"
    
