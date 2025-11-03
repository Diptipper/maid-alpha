# maid-alpha
A prototype for jarvis-like AI system

Still figuring out the UX and make things feel natural.

## Features
I plan to make it a passive AI system where you only need to talk with it naturally.
The AI has 3 states
- Idle: Waiting for [one-shot] or [session] starting commands
- One-shot: Waiting for prompts or [stop_and_send] or [clear] or [cancel]
- Session: Similar to One-shot but the conversation continues until the user send a blank prompt or [cancel]

The specific words for each command can be found in static/commands.json

## Todo
- Add an improve version of voice recognition
- Custom voices
- Custom personality

## Installation

### Prerequisites
- eSpeak NG (required for TTS)
	- Official guide: https://github.com/espeak-ng/espeak-ng/blob/master/docs/guide.md#installation
	- Verify:
		```bash
		espeak-ng --version
		```

### Providers (Ollama or OpenAI)
- You need an LLM provider configured:
  - Recommended: Ollama (local). Ensure Ollama is installed and running, and that your model (default `my_maid`) exists.
  - Optional: OpenAI. Provide an API key in `project.key` or via `OPENAI_API_KEY`.
- Note: The current app uses the local model for core dialog. OpenAI is used only when enabled for certain knowledge steps. Without Ollama running, the app may not start even if you provide an OpenAI key.

Web capabilities
- If you want web lookups while using Ollama, you must have at least one of the following:
	- An OpenAI API key (set `OPENAI_API_KEY` or put it in `project.key`) and enable it when needed, or
	- A SearXNG instance running (default expected at `http://localhost:8080`; override with `SEARXNG_URL`).
- Otherwise, “knowledge” answers may be missing or unreliable because no web provider is available.

Ollama model setup
- Linux/macOS (bash):
	```bash
	# Ensure ollama service is running first
	ollama serve &

	# Build the persona model from the Modelfile in models/my_maid
	ollama create my_maid -f models/my_maid
	```
- Windows (PowerShell):
	```pwsh
	# Ensure Ollama Desktop / service is running
	# Use the provided script or run the command manually
	.\models\my_maid_rebuild.bat
	# or
	ollama create my_maid -f models\my_maid
	```

### Recommended: Python virtual environment
```bash
# From the project root
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Run
```bash
python3 app.py
```

#### Notes
- If audio playback fails, ensure your system has a working default output device and that `libsndfile`/`portaudio` are installed (see above).

### Optional (OpenAI)
- If you plan to use OpenAI for web search or more detailed results, create an API key and either place it in `project.key` or export `OPENAI_API_KEY` in your shell before running.
	- Example (bash): `export OPENAI_API_KEY=sk-...`
	- Example (PowerShell): `$env:OPENAI_API_KEY = "sk-..."`

### OpenAI‑compatible endpoints (self‑hosted)

- The app also supports OpenAI‑compatible endpoints (self‑hosted solutions or proxies) to replace OpenAI calls. To use one, set the base URL and your API key before running.
- Environment variables the app reads:
	- `OPENAI_BASE_URL` — the base URL for the OpenAI‑compatible API (for example: `http://localhost:8080/v1`).
	- `OPENAI_API_KEY` — the API key/token to authenticate to that endpoint.
	- `ALLOW_GPT` — set to `true` to enable using the OpenAI path for knowledge queries and fallbacks.

Example (bash):
```bash
export OPENAI_BASE_URL="http://localhost:8080/v1"
export OPENAI_API_KEY="<your_key>"
export ALLOW_GPT=true
python3 app.py
```

Example (PowerShell):
```pwsh
$env:OPENAI_BASE_URL = "http://localhost:8080/v1"
$env:OPENAI_API_KEY = "<your_key>"
$env:ALLOW_GPT = "true"
python .\app.py
```

- Notes:
	- The app constructs an OpenAI client using these values; any OpenAI‑compatible API that follows the same REST surface should work.
	- If you use a self‑hosted OpenAI‑compatible service in combination with Ollama for local dialog, the app will use the compatible endpoint only for knowledge/head‑maid calls when enabled.

### Windows (PowerShell)

Recommended: Python virtual environment
```pwsh
# From the project root
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

Run
```pwsh
python .\app.py
```
