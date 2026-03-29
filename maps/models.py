from django.db import models


class Position(models.Model):
    id = models.CharField(max_length=100, primary_key=True)  # e.g. "dust2_long_a"
    map_name = models.CharField(max_length=50)               # e.g. "dust2"
    x = models.FloatField()
    y = models.FloatField()
    zoom_x = models.FloatField()
    zoom_y = models.FloatField()
    zoom_scale = models.FloatField(default=3.0)

    class Meta:
        ordering = ["map_name", "id"]

    def __str__(self):
        return self.id


class Callout(models.Model):
    position = models.ForeignKey(Position, on_delete=models.CASCADE, related_name="callouts")
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.position_id} → {self.name}"

    def vote_count(self):
        return self.votes.count()


class Vote(models.Model):
    callout = models.ForeignKey(Callout, on_delete=models.CASCADE, related_name="votes")
    fingerprint = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Un fingerprint solo puede votar una vez por callout
        unique_together = ("callout", "fingerprint")

    def __str__(self):
        return f"{self.fingerprint[:8]}… → callout #{self.callout_id}"
