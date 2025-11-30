from django.db import models

class TranscriptChunk(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)


    segment_start_time = models.DateTimeField()
    segment_end_time = models.DateTimeField()

    transcript = models.TextField()
    summary = models.CharField(max_length=255)

    # Optional: to group chunks under each run/session
    session_id = models.CharField(max_length=100, blank=True, null=True)

    # konsa path of the audio file that was procesed
    audio_file_path = models.CharField(max_length=500, blank=True, null=True)

    def __str__(self):
        return f"{self.segment_start_time} → {self.segment_end_time}"
