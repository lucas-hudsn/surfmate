import os
import gradio as gr
import requests
import pandas as pd
import matplotlib.pyplot as plt
import io
from PIL import Image
from typing import TypedDict, List, Annotated
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

# Initialize LLM
llm = ChatOpenAI(model="gpt-4o", temperature=0.7)

# --- 1. Define the State ---
class AgentState(TypedDict):
    location_name: str
    latitude: float
    longitude: float
    marine_data: dict
    surf_report: str
    beach_description: str
    plot_path: str
    plot_image: object
    visual_band_html: str  # The "Nano Band" visual representation

# --- 2. Define Tools / Helper Functions ---

def get_coordinates(location: str):
    """Geolocator tool using Open-Meteo Geocoding API (Free)"""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": location, "count": 1, "language": "en", "format": "json"}
    response = requests.get(url, params=params).json()
    if not response.get("results"):
        return None, None
    result = response["results"][0]
    return result["latitude"], result["longitude"]

def get_marine_weather(lat, lon):
    """Fetches marine conditions from Open-Meteo"""
    url = "https://marine-api.open-meteo.com/v1/marine"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": ["wave_height", "wave_period"],
        "timezone": "auto",
        "forecast_days": 1
    }
    response = requests.get(url, params=params).json()
    return response

def create_surf_plot(data):
    """Generates a graphical swell and wind forecast"""
    hourly = data.get("hourly", {})
    if not hourly:
        return None
    
    times = pd.to_datetime(hourly["time"])
    wave_height = hourly["wave_height"]

    plt.figure(figsize=(10, 4))
    plt.style.use('dark_background')
    
    # Plot Wave Height
    ax1 = plt.gca()
    ax1.plot(times, wave_height, color='#00d4ff', linewidth=2, label='Wave Height (m)')
    ax1.fill_between(times, wave_height, color='#00d4ff', alpha=0.3)
    ax1.set_ylabel('Wave Height (m)', color='#00d4ff')
    ax1.tick_params(axis='y', labelcolor='#00d4ff')
    
    
    plt.title('Daily Surf Forecast')
    plt.grid(True, alpha=0.2)
    
    # Save to buffer
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight')
    buf.seek(0)
    img = Image.open(buf)
    plt.close()
    return img

# --- 3. Define Agents (Nodes) ---

def geo_agent(state: AgentState):
    print(f"📍 Locating {state['location_name']}...")
    lat, lon = get_coordinates(state['location_name'])
    if not lat:
        return {"error": "Location not found"}
    return {"latitude": lat, "longitude": lon}

def weather_agent(state: AgentState):
    print("🌊 Fetching marine data...")
    data = get_marine_weather(state['latitude'], state['longitude'])
    return {"marine_data": data}



def analyst_agent(state: AgentState):
    print("🧠 Analyzing conditions...")
    data = state['marine_data']
    loc = state['location_name']
    
    # Extract some summary stats for the LLM
    max_wave = max(data['hourly']['wave_height'])
    prompt = f"""
    You are an expert surf reporter.
    Location: {loc}
    Forecast Data: Max Wave Height: {max_wave}m
    
    1. Write a short, evocative description of this beach and its ideal conditions.
    2. Analyze the current data. Is it good for surfing?
    3. Provide a 'Daily Surf Report' summary.
    4. GIVE A SCORE out of 10.
    """
    
    response = llm.invoke([HumanMessage(content=prompt)])
    return {"surf_report": response.content}


def plot_agent(state: AgentState):
    """Generate a plot image from the marine data and attach it to state."""
    print("📈 Generating surf plot...")
    data = state.get('marine_data')
    if not data:
        return {"plot_image": None}

    img = create_surf_plot(data)
    return {"plot_image": img}

# --- 4. Build LangGraph ---

workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("locator", geo_agent)
workflow.add_node("weather", weather_agent)
workflow.add_node("analyst", analyst_agent)
workflow.add_node("plotter", plot_agent)

# Add Edges
workflow.set_entry_point("locator")
workflow.add_edge("locator", "weather")
workflow.add_edge("weather", "plotter")
workflow.add_edge("plotter", "analyst")
workflow.add_edge("analyst", END)

app_graph = workflow.compile()

# --- 5. Gradio Interface ---

def run_surf_agent(beach_name):
    inputs = {"location_name": beach_name}
    result = app_graph.invoke(inputs)
    # plot_agent returns a PIL image under 'plot_image'
    plot = result.get("plot_image")
    report = result.get("surf_report")
    return plot, report

with gr.Blocks() as demo:
    gr.Markdown("# 🏄 Agentic Surf Reporter")
    gr.Markdown("Enter a beach name. The AI agents will locate it, fetch marine data, analyze the surf, and generate a report.")
    
    with gr.Row():
        location_input = gr.Textbox(label="Beach Location", placeholder="e.g. Bondi Beach, Pipeline Hawaii")
        submit_btn = gr.Button("Get Surf Report", variant="primary")
    
    
    with gr.Row():
        with gr.Column(scale=1):
            surf_plot = gr.Image(label="Swell & Wind Forecast", type="pil")
        with gr.Column(scale=1):
            report_text = gr.Markdown(label="Daily Analysis")

    submit_btn.click(
        fn=run_surf_agent,
        inputs=[location_input],
        outputs=[surf_plot, report_text]
    )

if __name__ == "__main__":
    demo.launch()