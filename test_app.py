import os
import py_compile
import pytest
from app import get_aqi_category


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


def test_accessibility_attributes():
    with open("app.py", "r", encoding="utf-8") as f:
        content = f.read()
    assert "help=" in content, "Missing accessibility help attributes"
    assert "st.caption" in content, "Missing descriptive captions"
  
