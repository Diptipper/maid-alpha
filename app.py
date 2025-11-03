from os import system as cmd
from ollama import chat, generate
from TTS.api import TTS
from pathlib import Path
from openai import OpenAI
import contextlib
import threading
import keyboard
import time
import sounddevice as sd
import soundfile as sf
import tempfile
import os
import re
import requests
from datetime import datetime

cmd("cls")

allowed_gpt = os.getenv("ALLOW_GPT", "false").lower() in ("1", "true", "yes")

# === AI configuration ===
model_name = os.getenv("MAID_MODEL", "my_maid")  # based on "dolphin-mixtral:8x7b"
user_name = "Diptip"
ai_name = "Alaska"
persona_assignment = [
	{
		'role': 'assistant',
		'content': f'My name is now {ai_name}.'
					+ f'It is recently given by my master {user_name}.'
					+ f' I am now speaking to {user_name}.'
	}
]

# === Endpoints / providers ===
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
os.environ["OLLAMA_HOST"] = OLLAMA_HOST
SEARXNG_URL = os.getenv("SEARXNG_URL", "http://localhost:8080")
# choose 'searxng' for local web search or 'openai' to ask the head maid
SEARCH_PROVIDER = os.getenv("SEARCH_PROVIDER", "searxng").lower()
# choose how to decide if a search is needed: 'heuristic' (default, tends to be better) or 'llm'
SEARCH_GATE = os.getenv("SEARCH_GATE", "heuristic").lower()

def main():
	global exit_flag, reroll_flag
	messages = []
	
	cmd("cls")

	while True:
		if exit_flag :
			user_input = "Goodbye."
		elif reroll_flag :
			user_input = messages[-1]["content"]
			messages = messages[:-1] # remove this entry to avoid duplicate appending
			reroll_flag = False
		else :
			user_input = input('>> ')

		if user_input == "":
			print("\033[F", end="")
			continue

		if user_input.lower() in ['exit', 'bye']:
			exit_flag = True
			continue

		if user_input.lower() in ['clear', 'reset']:
			messages = []
			cmd("cls")
			with open(log_path,"a") as file:
				file.write(f"[reset]\n\n")
			continue

		if user_input.lower() in ['reroll']:
			messages = messages[:-1]
			reroll_flag = True
			with open(log_path,"a") as file:
				file.write(f"[reroll]\n\n")
			continue

		# Reprint everything
		messages.append({'role': 'user', 'content': user_input})
		if not exit_flag :
			cmd("cls")
			for entry in messages :
				if entry['role'] == 'user' :
					print(">> "+entry['content']+"\n")
				elif entry['role'] == 'assistant' :
					print("🩵: "+entry['content']+"\n")

		new_convo_entry = []
		if not exit_flag :
			if search_engine_check(user_input):
				if SEARCH_PROVIDER == 'searxng' or not allowed_gpt:
					print("\n🩵: *Asking the head maid*")
					search_notes = searxng_query(user_input)
					if search_notes:
						new_convo_entry = [
							{'role': 'assistant', 'content': f'(thinking to myself: I searched the web and found the following:\n{search_notes}\nI have to relay this to master next...)'},
							{'role': 'user', 'content': 'Tell me what you found from the web.'},
						]
						with open(log_path,"a") as file:
							file.write(f"searxng:\n{search_notes}\n\n")
					elif allowed_gpt:
						print("\n🩵: *Asking the head maid*")
						openai_resp = client.chat.completions.create(
							model=gpt_model,
							messages=[{"role": "user", "content": user_input}]
						)
						gpt_answer = openai_resp.choices[0].message.content
						new_convo_entry = [
							{'role': 'assistant', 'content': f'(thinking to myself: I asked the head maid, Reina onee-sama, and she told me the following answer:\n{gpt_answer}\nI have to relay this to master next...)'},
							{'role': 'user', 'content': 'Tell me what the head maid says.'},
						]
						with open(log_path,"a") as file:
							file.write(f"gpt: {gpt_answer}\n\n")

		response_content = ""

		# Response streaming
		for ichunk, chunk in enumerate(chat(
			model=model_name,
			messages=(persona_assignment + messages + new_convo_entry),
			stream=True
		)):
			if ichunk == 0:
				print("🩵: ", end='', flush=True)
			if chunk.message:
				response_chunk = chunk.message.content
				print(response_chunk, end='', flush=True)
				response_content += response_chunk
		print()
		print()

		if exit_flag :
			print()
			break

		
		messages.append({'role': 'assistant', 'content': response_content})

		with open(log_path,"a") as file:
			file.write(f"user: {user_input}\n\n")
			file.write(f"assistant: {response_content}\n\n")

		# Replace name pronunciation tweaks
		response_content = response_content.replace("Onee", "onee")
		response_content = response_content.replace("onee", "o-nay")
		response_content = response_content.replace("diptip", "Diptip")
		response_content = response_content.replace("Diptip", "Dip-tip")
		response_content = response_content.replace("* ", ".* ")
		response_content = response_content.replace("*", "")
		while response_content.count("  ")>0:
			response_content = response_content.replace("  ", " ")
		while response_content.count("..")>0:
			response_content = response_content.replace("..", ".")

		speak_text_async(response_content)


def speak_text_async(text):
	monitor_thread = threading.Thread(target=speak_text, args=(text,))
	monitor_thread.start()
	monitor_thread.join()

def speak_text(text):
    global stop_speech
    stop_speech = False

    if not text.strip():
        return

    # Clean up text
    text = re.sub(r'[^\x00-\x7F]+', '', text)
    text = text.replace("  ", " ").strip()

    # Split text by newline instead of sentence endings
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    chunks = lines

    # Synthesize and play each chunk
    for chunk in chunks:
        if stop_speech:
            break

        # Save audio to temp file
        os.makedirs("audio_files", exist_ok=True)
        with tempfile.NamedTemporaryFile(dir="audio_files", delete=False, suffix=".wav") as fp:
            tmp_path = fp.name

        with open(os.devnull, 'w', encoding='utf-8') as devnull:
            with contextlib.redirect_stdout(devnull), contextlib.redirect_stderr(devnull):
                tts.tts_to_file(text=chunk, file_path=tmp_path)

        # Load and play
        data, samplerate = sf.read(tmp_path)
        def playback():
            sd.play(data, samplerate)
            sd.wait()
        thread = threading.Thread(target=playback)
        thread.start()

        # Monitor enter key to interrupt
        while thread.is_alive():
            if keyboard.is_pressed('enter'):
                stop_speech = True
                sd.stop()
                break
            time.sleep(0.01)

        # Clean up
        os.remove(tmp_path)


def search_engine_check_llm(user_input):
	for attempt in range(10) :
		# If the user_input requires searching, call the local model to decide (legacy behavior)
		query = (
			f"You are a helper AI who reads the prompt and will decide if we need to use the head maid (who is very smart) to answer or not. "
			f"Note that the main AI who you are helping is REALLY stupid and cannot answer knowledgable things very well. So you need to pass it to the head maid if necessary, or master Diptip will be angry if the main AI gives incorrect information. "
			f"This in cludes things like general knowledge and information about specific things like location or person. Don't trust the main AI. Trust the head maid. "
			f"But if it's just a casual conversation without requesting for serious information, we do not use the head maid so we can save time. "
			f"But of course, if the user said that we should ask the head maid, then the answer is yes. Here is the user input:\n{user_input}\n"
			f"----------------------------\nNow answer if we need the head maid or not; a one-word yes or no. \nYour answer:"
		)
		response = generate(model=model_name, prompt=query)["response"]

		with open(log_path,"a") as file:
			file.write(f"    inner: {response}\n")

		while response and response[0] == " ":
			response = response[1:]
		is_no  = response[:2].lower()=="no"
		is_yes = response[:3].lower()=="yes"
		if is_no or is_yes :
			return is_yes

	return False


def search_engine_check(user_input):
	# Allow switching between the legacy LLM gate and deterministic heuristics via env var
	if SEARCH_GATE == 'llm':
		return search_engine_check_llm(user_input)

	# Fast, deterministic heuristics first (avoid accidental web/GPT calls on casual chat)
	text = re.sub(r"\s+", " ", user_input).strip().lower()

	# Explicit triggers to force a lookup
	force_yes_phrases = [
		"ask the head maid", "head maid", "search the web", "look it up",
		"use the web", "search online", "check online",
	]
	if any(p in text for p in force_yes_phrases):
		return True

	# Explicit casual/continuation phrases -> never search
	force_no_phrases = [
		"continue", "go on", "keep going", "carry on", "proceed",
		"thanks", "thank you", "you're doing great", "you are doing great",
		"great", "nice", "ok", "okay", "k", "lol", "haha", "yup", "yep",
	]
	if any(text.startswith(p) or p in text for p in force_no_phrases):
		return False

	# Basic knowledge indicators
	questionish = ("?" in user_input)
	interrogatives = ["who", "what", "when", "where", "why", "how", "which"]
	knowledge_terms = [
		"define", "explain", "summarize", "news", "latest", "price", "weather",
		"distance", "population", "install", "error", "stack trace", "stackoverflow",
		"github", "wikipedia", "release", "version", "download", "tutorial", "guide",
		"docs", "documentation", "cve", "vulnerability", "policy", "law", "regulation",
		"schedule", "holiday", "timezone", "time in ", "capital of", "nearest",
		"rank", "compare", " vs ",
	]
	if questionish or any(w in text for w in interrogatives) or any(k in text for k in knowledge_terms):
		return True

	# Default: no search
	return False


def searxng_query(query):
	"""Call SearXNG and return a short text block with top results."""
	try:
		resp = requests.get(
			f"{SEARXNG_URL}/search",
			params={"q": query, "format": "json"},
			timeout=10
		)
		resp.raise_for_status()
		payload = resp.json()
		results = []
		for item in payload.get("results", [])[:5]:
			title = (item.get("title") or "").strip()
			snippet = (item.get("content") or item.get("snippet") or "").strip()
			url = (item.get("url") or "").strip()
			snippet = re.sub(r"\s+", " ", snippet)
			results.append(f"- {title}\n  {snippet}\n  {url}")
		return "\n".join(results)
	except Exception as e:
		with open(log_path,"a") as file:
			file.write(f"searxng_error: {e}\n\n")
		return ""


stop_speech = False
exit_flag = False
reroll_flag = False

cmd("cls")
# preparation
print(f"{ai_name} is coming...")

app_dir = Path(__file__).parent
log_folder_path = app_dir / f"conversations"
if not os.path.exists(log_folder_path):
    os.makedirs(log_folder_path)

# create the conversation file
now    = datetime.now()
ts     = now.strftime("%y%m%d.%H%M%S.")+f"{now.microsecond//1000:03d}"
log_path = app_dir / f"conversations/convo.{ts}.log"

# startup the llm models
dummy_prompt = "What is 1+1?"
generate(model=model_name, prompt=dummy_prompt)
tts = TTS(model_name="tts_models/en/ljspeech/vits--neon", progress_bar=False)
if allowed_gpt :
	key_path = app_dir / "project.key"
	api_key = os.getenv("OPENAI_API_KEY") or (key_path.read_text().strip() if key_path.exists() else None)
	base_url = os.getenv("OPENAI_BASE_URL")
	if base_url:
		client = OpenAI(api_key=api_key, base_url=base_url)
	else:
		client = OpenAI(api_key=api_key)
	gpt_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


main()

