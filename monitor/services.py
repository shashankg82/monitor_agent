import subprocess
import threading
import os
import time
import datetime
from django.utils import timezone
from django.conf import settings
from .config import DEFAULT_STREAM_URL, CHUNKS_DIR, FFMPEG_BIN
from .models import TranscriptChunk
from faster_whisper import WhisperModel
import requests
from .config import OPENROUTER_API_KEY, OPENROUTER_MODEL, OPENROUTER_BASE_URL
import re


ffmpeg_process = None
processing_thread = None
processing_active = False
whisper_model = WhisperModel("tiny", device="cpu", compute_type="int8")


def build_ffmpeg_command(stream_url):
    output_pattern = os.path.join(
        CHUNKS_DIR,
        "chunk_%Y-%m-%d_%H-%M-%S.wav"
    )

    cmd = [
        FFMPEG_BIN,           
        "-fflags", "nobuffer",
        "-i", stream_url,     
        "-vn",                
        "-ac", "1",           
        "-ar", "16000",      
        "-f", "segment",
        "-segment_time", "60",
        "-reset_timestamps", "1",
        "-strftime", "1",
        output_pattern
    ]

    return cmd


def start_ffmpeg(stream_url=None):
    """
    Start FFmpeg in background to generate 60-second chunks.
    """
    global ffmpeg_process

    if ffmpeg_process is not None:
        print("FFmpeg already running.")
        return

    if stream_url is None:
        stream_url = DEFAULT_STREAM_URL

    cmd = build_ffmpeg_command(stream_url)

    print("Starting FFmpeg with command:")
    print(" ".join(cmd))

    
    ffmpeg_process = subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    print("FFmpeg started with PID:", ffmpeg_process.pid)



def stop_ffmpeg():
    """
    Stop the FFmpeg background process.
    """
    global ffmpeg_process

    if ffmpeg_process is not None:
        print("Stopping FFmpeg...")
        ffmpeg_process.terminate()
        try:
            ffmpeg_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            ffmpeg_process.kill()
        print("FFmpeg stopped.")
        ffmpeg_process = None
    else:
        print("FFmpeg not running.")


def transcribe_audio(audio_path: str) -> str:
   
    segments, info = whisper_model.transcribe(audio_path)

    text = " ".join([seg.text for seg in segments])
    return text.strip()




# def summarize_transcript(transcript: str) -> str:
#     if not HF_API_TOKEN:
#         print("⚠️ HF_API_TOKEN missing — using fallback summary.")
#         return "Summary unavailable"

#     url = f"https://api-inference.huggingface.co/models/{HF_MODEL}"
#     headers = {"Authorization": f"Bearer {HF_API_TOKEN}"}

#     prompt = (
#         "Summarize the following transcript in at most 15 words. "
#         "Keep it concise, factual, and clear.\n\n"
#         f"Transcript:\n{transcript}\n\nSummary:"
#     )

#     payload = {
#         "inputs": prompt,
#         "parameters": {
#             "max_new_tokens": 40,     
#             "temperature": 0.3,       
#         }
#     }

#     try:
#         response = requests.post(url, headers=headers, json=payload, timeout=20)
#         response_json = response.json()

#         # HuggingFace response formats vary — handle both formats
#         if isinstance(response_json, list):
#             # Some HF models return: [{"generated_text": "..."}]
#             if "generated_text" in response_json[0]:
#                 text = response_json[0]["generated_text"]
#                 return text.split("Summary:")[-1].strip()

#         if "generated_text" in response_json:
#             # Some return: {"generated_text": "..."}
#             text = response_json["generated_text"]
#             return text.split("Summary:")[-1].strip()

#         # If model gives unexpected output
#         return "Summary unavailable"

#     except Exception as e:
#         print("LLM summary error:", str(e))
#         return "Summary unavailable"

SUMMARY_TAG_RE = re.compile(
    r"(<s>|</s>|\[/?INST\]|<\|im_start\|>|<\|im_end\|>)",
    re.IGNORECASE,
)

def clean_summary(text: str) -> str:
    """
    Remove Mistral-style template tokens and extra quotes/whitespace.
    """
    if not text:
        return ""

    # Strip known template tokens
    text = SUMMARY_TAG_RE.sub("", text)

    # Remove surrounding quotes if present
    text = text.strip()
    if len(text) > 1 and text[0] in "\"'" and text[-1] == text[0]:
        text = text[1:-1].strip()

    return text.strip()

from .config import OPENROUTER_API_KEY, OPENROUTER_MODEL, OPENROUTER_BASE_URL

def summarize_transcript(transcript: str) -> str:
    """
    Use OpenRouter + a Mistral model to generate a <= 15 word summary.
    """

    if not OPENROUTER_API_KEY:
        return "OpenRouter API key missing (no LLM call made)."

    url = f"{OPENROUTER_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000/",
        "X-Title": "Monitor Agent Prototype",
    }

    messages = [
        {
            "role": "system",
            "content": (
                "You are summarizing 1-minute segments of a continuous live TV news stream. "
                "Each input is a 1-minute transcript. "
                "Always return exactly one plain-English sentence, at most 15 words, "
                "with no bullet points, no tags, no markdown, no special tokens."
            ),
        },
        {
            "role": "user",
            "content": (
                "Here is a 1-minute transcript from a live news broadcast. "
                "Summarize it in at most 15 words, focusing on the main topic:\n\n"
                f"{transcript}"
            ),
        },
    ]

    payload = {
        "model": OPENROUTER_MODEL,
        "messages": messages,
        "max_tokens": 40,
        "temperature": 0.3,
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=40)

        print("\n=== OpenRouter RAW RESPONSE ===")
        print("STATUS:", resp.status_code)
        print(resp.text[:400])
        print("==============================\n")

        data = resp.json()

        if resp.status_code != 200:
            return f"OpenRouter error: {data.get('error', data)}"

        choices = data.get("choices") or []
        if not choices:
            return "OpenRouter: no choices"

        message = choices[0].get("message") or {}
        content = (message.get("content") or "").strip()

        # NEW: clean junk tokens / quotes
        content = clean_summary(content)

        return content or "OpenRouter: empty content"

    except Exception as e:
        print("OpenRouter LLM ERROR:", repr(e))
        return f"OpenRouter error: {repr(e)[:120]}"



    


def parse_start_time_from_filename(filename: str) -> timezone.datetime:
    """
    Extract start time from a filename like:
    'chunk_2025-11-30_08-14-00.wav'
    """
    name = os.path.basename(filename)
    if name.startswith("chunk_"):
        name = name[len("chunk_"):]
    if name.endswith(".wav"):
        name = name[:-len(".wav")]

   
    naive_dt = datetime.datetime.strptime(name, "%Y-%m-%d_%H-%M-%S")

    return timezone.make_aware(naive_dt, timezone.get_current_timezone())


    

def process_new_chunks_loop():
    global processing_active

    print("Chunk processing worker started.")

    processed_paths = set(
        TranscriptChunk.objects.values_list("audio_file_path", flat=True)
    )

    # Get last start time from DB if exists, to keep continuity across restarts
    last_chunk = (
        TranscriptChunk.objects.order_by("-segment_start_time").first()
    )
    last_start_time = last_chunk.segment_start_time if last_chunk else None

    while processing_active:
        try:
            # Process files in chronological order by filename
            for fname in sorted(os.listdir(CHUNKS_DIR)):
                if not fname.endswith(".wav"):
                    continue

                full_path = os.path.join(CHUNKS_DIR, fname)

                if full_path in processed_paths:
                    continue

                print(f"Processing new chunk: {full_path}")

                parsed_start = parse_start_time_from_filename(fname)

                # ✅ NEW LOGIC:
                # 1st chunk: use the parsed start time from filename
                # Next chunks: always +60s after previous start (no overlap)
                if last_start_time is None:
                    start_time = parsed_start
                else:
                    start_time = last_start_time + datetime.timedelta(seconds=60)

                end_time = start_time + datetime.timedelta(seconds=60)
                last_start_time = start_time

                # STT + summary
                transcript = transcribe_audio(full_path)
                summary = summarize_transcript(transcript)

                chunk = TranscriptChunk.objects.create(
                    segment_start_time=start_time,
                    segment_end_time=end_time,
                    transcript=transcript,
                    summary=summary,
                    audio_file_path=full_path,
                )

                processed_paths.add(full_path)
                print(f"Saved TranscriptChunk id={chunk.id}")

        except Exception as e:
            print("Error in processing loop:", e)

        time.sleep(5)

    print("Chunk processing worker stopped.")



def start_processing_worker():
    global processing_thread, processing_active

    if processing_thread is not None and processing_thread.is_alive():
        print("Processing worker already running.")
        return

    processing_active = True
    processing_thread = threading.Thread(
        target=process_new_chunks_loop,
        daemon=True
    )
    processing_thread.start()
    print("Processing worker started.")


def stop_processing_worker():

    global processing_thread, processing_active

    if processing_thread is None:
        print("Processing worker not running.")
        return

    print("Stopping processing worker...")
    processing_active = False

