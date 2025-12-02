# 🏄 SurfMate – Agentic Surf Reporter

An AI-powered web application that analyzes surf conditions at any beach in the world. SurfMate uses a multi-agent workflow to locate beaches, fetch real-time marine data, generate visual forecasts, and provide expert-level surf analysis.

## Features

- **🌍 Global Beach Locator** – Enter any beach name and get precise coordinates
- **🌊 Real-Time Marine Data** – Fetches wave height, wave period, and other ocean metrics
- **📈 Visual Forecasts** – Beautiful animated charts showing hourly swell predictions
- **🤖 AI-Powered Analysis** – GPT-4 generates expert surf reports with actionable insights
- **⚡ Fast & Lightweight** – Uses free Open-Meteo APIs (no expensive weather subscriptions)
- **🎨 Responsive Web UI** – Built with Gradio for instant, zero-setup deployment

## Architecture

SurfMate uses **LangGraph** to orchestrate a multi-agent workflow:

```
User Input (Beach Name)
    ↓
┌─────────────────────────────────────┐
│  1. Locator Agent (📍)              │ → Geocode location via Open-Meteo
├─────────────────────────────────────┤
│  2. Weather Agent (🌊)              │ → Fetch marine conditions
├─────────────────────────────────────┤
│  3. Plot Agent (📈)                 │ → Generate swell chart
├─────────────────────────────────────┤
│  4. Analyst Agent (🧠)              │ → LLM writes expert report
└─────────────────────────────────────┘
    ↓
Output (Chart + Report)
```

Each agent is a node in the state graph, passing structured data between stages.

## Quick Start

### Prerequisites
- **Python 3.10+**
- **UV** (recommended) or `pip`
- **OpenAI API Key** (for GPT-4 analysis)

### Installation

1. **Clone the repository**
   ```bash
   cd surfmate
   ```

2. **Set up your API key**
   
   Create a `.env` file in the project root:
   ```env
   OPENAI_API_KEY=sk-...your-api-key-here...
   ```
   
   Or export it in your shell:
   ```bash
   export OPENAI_API_KEY="sk-..."
   ```

3. **Install dependencies**
   
   Using UV:
   ```bash
   uv sync
   ```
   
   Or with pip:
   ```bash
   pip install -r requirements.txt
   ```

### Running the App

Start the Gradio web interface:

```bash
uv run main.py
```

Or with Python:
```bash
python3 main.py
```

The app will launch at `http://localhost:7860` (or another available port if 7860 is in use).

## Usage

1. **Enter a Beach Name** – Type the name of any beach (e.g., "Bondi Beach", "Pipeline Hawaii", "Maldives")
2. **Click "Get Surf Report"** – The agents spring into action:
   - Locates the beach coordinates
   - Fetches marine forecast data
   - Generates a swell chart
   - Writes an expert analysis
3. **View Results** – Left panel shows the hourly swell chart; right panel displays the detailed AI report

## Project Structure

```
surfmate/
├── main.py                # Main application code (agents, workflow, UI)
├── pyproject.toml         # Project metadata and dependencies
├── requirements.txt       # pip-compatible dependencies (if needed)
├── .env                   # Environment variables (API keys) — NOT in git
├── .gitignore             # Exclude .env and cache files
└── README.md              # This file
```

## Dependencies

- **langchain-openai** – LLM integration
- **langgraph** – Multi-agent state graph orchestration
- **gradio** – Web UI framework
- **pandas** – Data handling
- **matplotlib** – Chart generation
- **Pillow** – Image processing
- **requests** – HTTP client for APIs

See `pyproject.toml` for exact versions.

## How It Works

### Agent Workflow

1. **Locator Agent** (`geo_agent`)
   - Takes beach name as input
   - Calls Open-Meteo Geocoding API to get latitude/longitude
   - Returns coordinates to the state

2. **Weather Agent** (`weather_agent`)
   - Uses coordinates from locator
   - Calls Open-Meteo Marine API for hourly forecasts
   - Stores wave height, wave period, and timestamp data

3. **Plot Agent** (`plot_agent`)
   - Receives marine data
   - Calls `create_surf_plot()` to generate a visual chart
   - Returns PIL Image for display

4. **Analyst Agent** (`analyst_agent`)
   - Extracts key metrics (max wave height, location)
   - Prompts GPT-4 with structured context
   - LLM generates an expert surf report with:
     - Beach description and ideal conditions
     - Analysis of current forecast
     - Surf suitability recommendation
     - Rating out of 10

### State Management

All agents share a single `AgentState` dictionary:
```python
class AgentState(TypedDict):
    location_name: str
    latitude: float
    longitude: float
    marine_data: dict
    surf_report: str
    beach_description: str
    plot_path: str
    plot_image: object
    visual_band_html: str
```

Each agent updates the state with its outputs, enabling seamless data flow.

## Configuration

### LLM Model
Currently set to `gpt-4o` with `temperature=0.7` in `main.py`:
```python
llm = ChatOpenAI(model="gpt-4o", temperature=0.7)
```

To use a different model, edit the `model` parameter (e.g., `gpt-3.5-turbo` for cost savings).

### Forecast Duration
The app fetches a 1-day forecast. To extend this, modify the `forecast_days` parameter in `get_marine_weather()`:
```python
params = {
    ...
    "forecast_days": 7  # Change from 1 to 7 for weekly forecast
}
```

## Environment Variables

- **`OPENAI_API_KEY`** (required) – Your OpenAI API key
- All other variables are loaded from `.env` if present

## API Rate Limits & Costs

- **Open-Meteo (Geocoding & Marine)** – Free, generous rate limits
- **OpenAI (GPT-4 Analysis)** – Paid per token; ~$0.01–0.05 per report depending on usage

## Troubleshooting

### "Location not found"
- The beach name wasn't recognized by Open-Meteo's geocoding API
- Try a more specific location (e.g., "Bondi Beach, Sydney" instead of just "Bondi")
- Or try a major town/city name first to test the pipeline

### API Key errors
- Ensure `OPENAI_API_KEY` is set in `.env` or environment
- Check that your API key is valid and has quota remaining

### No chart appears
- Ensure the marine API returned data (check terminal logs)
- Verify that `matplotlib` is installed correctly

### Connection issues
- Check internet connectivity
- Verify that Open-Meteo and OpenAI APIs are accessible from your network

## Development & Customization

### Adding New Agents
1. Define a new agent function that takes `state: AgentState` and returns a dict update
2. Add it as a node: `workflow.add_node("my_agent", my_agent_function)`
3. Wire it in the graph: `workflow.add_edge("previous_agent", "my_agent")`

### Changing the UI
Edit the Gradio code at the bottom of `main.py`:
```python
with gr.Blocks() as demo:
    # Customize layouts, labels, examples, etc.
```

### Extending the Report
Modify the LLM prompt in `analyst_agent()` to request additional insights:
```python
prompt = f"""
    You are an expert surf reporter.
    Location: {loc}
    Forecast Data: Max Wave Height: {max_wave}m
    
    1. ... existing prompts ...
    5. ALSO provide: [your new request]
"""
```

## Future Enhancements

- **Historical Data** – Compare forecasts to past conditions
- **Wave Model Variety** – Integrate multiple forecasting sources
- **Tide Information** – Include tide charts in the report
- **Wind Analysis** – Add wind speed and direction to the plot
- **Multi-Beach Comparison** – Compare conditions across nearby breaks
- **Notifications** – Alert users when conditions meet specific criteria

## License

This project is open source. Feel free to fork, modify, and deploy for personal or commercial use.

## Support

For issues, questions, or suggestions:
1. Check the [Troubleshooting](#troubleshooting) section
2. Review the [Architecture](#architecture) to understand the workflow
3. Open an issue or contact the maintainers

---

**Built with ❤️ for surfers who code.**

Happy waves! 🏄‍♂️🌊
