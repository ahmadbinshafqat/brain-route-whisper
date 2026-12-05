from django.db import models
from django.urls import reverse


class Trip(models.Model):
    title = models.CharField(max_length=160, default="Untitled trip")
    share_slug = models.SlugField(max_length=64, unique=True, blank=True)
    total_distance_km = models.FloatField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        if self.share_slug:
            return reverse("planner:trip_detail", kwargs={"share_slug": self.share_slug})
        return reverse("planner:trip_detail", kwargs={"pk": self.pk})


class Stop(models.Model):
    trip = models.ForeignKey(Trip, related_name="stops", on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    label = models.CharField(max_length=120, blank=True)
    note = models.CharField(max_length=280, blank=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        if self.label:
            return f"{self.label} ({self.name})"
        return self.name

    @property
    def display_label(self):
        return self.label or self.name

    @property
    def has_context(self):
        return bool(self.label or self.note)
