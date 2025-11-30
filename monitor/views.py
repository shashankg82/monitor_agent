from django.shortcuts import render

import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone

from .models import TranscriptChunk
from .services import (
    start_ffmpeg,
    stop_ffmpeg,
    start_processing_worker,
    stop_processing_worker,
)
from .config import DEFAULT_STREAM_URL


@csrf_exempt
@require_http_methods(["POST"])
def api_start(request):
    """
    Start monitoring:
    - Start FFmpeg (audio chunk generator)
    - Start processing worker (STT + summary + DB)
    Optional: accept a custom stream_url in JSON body.
    """
    stream_url = DEFAULT_STREAM_URL

    try:
        if request.body:
            data = json.loads(request.body.decode("utf-8"))
            if "stream_url" in data and data["stream_url"]:
                stream_url = data["stream_url"]
    except Exception:
        # If body is not valid JSON, just ignore and use default URL
        pass

    start_ffmpeg(stream_url=stream_url)
    start_processing_worker()

    return JsonResponse(
        {
            "status": "monitoring_started",
            "stream_url": stream_url,
        }
    )

@csrf_exempt
@require_http_methods(["POST"])
def api_stop(request):
    """
    Stop monitoring:
    - Stop FFmpeg
    - Stop processing worker
    """
    stop_ffmpeg()
    stop_processing_worker()

    return JsonResponse({"status": "monitoring_stopped"})

@require_http_methods(["GET"])
def api_chunks(request):
    """
    Return recent transcript chunks as JSON for the frontend.
    Optional query params:
      - limit: number of records (default 50)
    """
    try:
        limit = int(request.GET.get("limit", "50"))
    except ValueError:
        limit = 50

    # Order by start time (latest first)
    chunks = (
        TranscriptChunk.objects
        .order_by("-segment_start_time")[:limit]
    )

    data = []
    for chunk in chunks:
        data.append(
            {
                "id": chunk.id,
                "segment_start_time": chunk.segment_start_time.isoformat(),
                "segment_end_time": chunk.segment_end_time.isoformat(),
                "created_at": chunk.created_at.isoformat(),
                "transcript": chunk.transcript,
                "summary": chunk.summary,
                "audio_file_path": chunk.audio_file_path,
                "session_id": chunk.session_id,
            }
        )

    # Return in reverse order so oldest appears first in UI
    data.reverse()

    return JsonResponse({"chunks": data})


def monitor_dashboard(request):
    """
    Render the main Monitor Agent dashboard page.
    """
    return render(request, "monitor/dashboard.html")