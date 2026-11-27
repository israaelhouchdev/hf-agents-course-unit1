from smolagents import CodeAgent, LiteLLMModel, tool
import datetime
import requests
import pytz
import yaml
from tools.final_answer import FinalAnswerTool

from Gradio_UI import GradioUI

@tool
def get_current_weather(city: str) -> dict:
    """Gets the current weather (temperature, wind speed) for a city.
    Use this when the user asks about current weather or temperature somewhere.
    ALWAYS call this tool with the exact city name the user gave, even if it looks invalid:
    the tool itself reports if the city does not exist. Never replace it with another city.
    Returns a dict like {"city": "Tunis", "country": "Tunisia", "temperature_c": 13.6, "wind_kmh": 12.3},
    or {"error": "...", "hint": "..."} if something failed. Always check for the "error" key first.
    If there is an error, explain it to the user in your own words; never copy the hint to the user.
    Args:
        city: The city name in English, e.g. 'Tunis' or 'Paris'. Add the country if ambiguous, e.g. 'Paris, France'.
    """
    try:
        url = "https://geocoding-api.open-meteo.com/v1/search"
        params = {"name": city, "count": 1}
        response = requests.get(url, params=params, timeout=10)

        if response.status_code != 200:
            return {"error": f"Geocoding service returned status {response.status_code}.", "hint": "Tell the user weather data is currently unavailable."}
        data = response.json()
        if "results" not in data or len(data["results"]) == 0:
            return {
                "error": f"City '{city}' not found.",
                "hint": "Ask the user to check the spelling or add the country, e.g. 'Paris, France'.",
            }

        place = data["results"][0]
        latitude = place["latitude"]
        longitude = place["longitude"]

        weather_url = "https://api.open-meteo.com/v1/forecast"
        weather_params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,wind_speed_10m,weather_code",
        }
        weather_response = requests.get(weather_url, params=weather_params, timeout=10)

        if weather_response.status_code != 200:
            return {"error": f"Weather service returned status {weather_response.status_code}.", "hint": "Tell the user weather data is currently unavailable."}
        weather_data = weather_response.json()
        if "current" not in weather_data or "temperature_2m" not in weather_data["current"]:
            return {"error": f"No temperature data available for '{city}'.", "hint": "Tell the user no temperature data is available for this city."}

        current = weather_data["current"]
        return {
            "city": place.get("name", city),
            "country": place.get("country", "unknown"),
            "temperature_c": current["temperature_2m"],
            "wind_kmh": current.get("wind_speed_10m"),
        }

    except requests.exceptions.RequestException as e:
        return {"error": f"Could not reach the weather service ({type(e).__name__}).", "hint": "Tell the user weather data is currently unavailable."}

@tool
def get_current_time_in_timezone(timezone: str) -> str:
    """A tool that fetches the current local time in a specified timezone.
    Args:
        timezone: A string representing a valid timezone (e.g., 'America/New_York').
    """
    try:
        # Create timezone object
        tz = pytz.timezone(timezone)
        # Get current time in that timezone
        local_time = datetime.datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")
        return f"The current local time in {timezone} is: {local_time}"
    except Exception as e:
        return f"Error fetching time for timezone '{timezone}': {str(e)}"


final_answer = FinalAnswerTool()

model = LiteLLMModel(
    model_id="ollama_chat/qwen2.5-coder:7b",
    api_base="http://localhost:11434",
    num_ctx=8192,
)


with open("prompts.yaml", 'r') as stream:
    prompt_templates = yaml.safe_load(stream)
    
agent = CodeAgent(
    model=model,
    tools=[final_answer, get_current_time_in_timezone, get_current_weather], ## add your tools here (don't remove final answer)
    max_steps=6,
    verbosity_level=2,
    grammar=None,
    planning_interval=None,
    name=None,
    description=None,
    prompt_templates=prompt_templates
)


GradioUI(agent).launch()