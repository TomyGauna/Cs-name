from rest_framework import serializers
from .models import Position, Callout, Vote


class CalloutSerializer(serializers.ModelSerializer):
    votes = serializers.SerializerMethodField()
    user_voted = serializers.SerializerMethodField()

    class Meta:
        model = Callout
        fields = ["id", "name", "votes", "user_voted", "created_at"]

    def get_votes(self, obj):
        return obj.votes.count()

    def get_user_voted(self, obj):
        fingerprint = self.context.get("fingerprint")
        if not fingerprint:
            return False
        return obj.votes.filter(fingerprint=fingerprint).exists()


class PositionSerializer(serializers.ModelSerializer):
    callouts = serializers.SerializerMethodField()
    top_callout = serializers.SerializerMethodField()

    class Meta:
        model = Position
        fields = ["id", "map_name", "x", "y", "zoom_x", "zoom_y", "zoom_scale", "callouts", "top_callout"]

    def get_callouts(self, obj):
        # Order by vote count descending
        callouts = sorted(obj.callouts.all(), key=lambda c: c.votes.count(), reverse=True)
        return CalloutSerializer(callouts, many=True, context=self.context).data

    def get_top_callout(self, obj):
        callouts = obj.callouts.all()
        if not callouts:
            return None
        top = max(callouts, key=lambda c: c.votes.count())
        return {"id": top.id, "name": top.name, "votes": top.votes.count()}
