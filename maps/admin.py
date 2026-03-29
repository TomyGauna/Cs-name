from django.contrib import admin
from .models import Position, Callout, Vote


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = ["id", "map_name", "x", "y"]
    list_filter = ["map_name"]
    search_fields = ["id"]


@admin.register(Callout)
class CalloutAdmin(admin.ModelAdmin):
    list_display = ["id", "position", "name", "vote_count", "created_at"]
    list_filter = ["position__map_name"]
    search_fields = ["name", "position__id"]

    def vote_count(self, obj):
        return obj.votes.count()
    vote_count.short_description = "Votos"


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ["id", "callout", "fingerprint_short", "created_at"]
    list_filter = ["callout__position__map_name"]

    def fingerprint_short(self, obj):
        return obj.fingerprint[:12] + "…"
    fingerprint_short.short_description = "Fingerprint"
