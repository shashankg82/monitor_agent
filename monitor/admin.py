from django.contrib import admin
from .models import TranscriptChunk

@admin.register(TranscriptChunk)
class TranscriptChunkAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'segment_start_time',
        'segment_end_time',
        'summary',
        'created_at',
    )
    ordering = ('-segment_start_time',)


