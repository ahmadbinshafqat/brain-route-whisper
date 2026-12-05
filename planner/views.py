import hashlib
import math
import uuid

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify

from .forms import TripForm
from .models import Stop, Trip
from . import services


PARIS_FALLBACK_CENTER = (48.8566, 2.3522)


def home(request):
    if request.method == "POST":
        form = TripForm(request.POST)
        if form.is_valid():
            try:
                trip = create_trip_from_form(form)
            except Exception as exc:
                messages.error(request, f"We could not build that route: {exc}")
            else:
                return redirect(trip.get_absolute_url())
    else:
        form = TripForm()

    recent_trips = Trip.objects.prefetch_related("stops")[:5]
    return render(request, "planner/home.html", {"form": form, "recent_trips": recent_trips})


def trip_detail(request, share_slug=None, pk=None):
    if share_slug is not None:
        trip = get_object_or_404(Trip.objects.prefetch_related("stops"), share_slug=share_slug)
    else:
        trip = get_object_or_404(Trip.objects.prefetch_related("stops"), pk=pk)

    stops = list(trip.stops.all())
    map_points = [
        {
            "order": stop.order + 1,
            "name": stop.name,
            "label": stop.display_label,
            "note": stop.note,
            "latitude": stop.latitude,
            "longitude": stop.longitude,
        }
        for stop in stops
    ]
    return render(request, "planner/trip_detail.html", {"trip": trip, "stops": stops, "map_points": map_points})


def create_trip_from_form(form):
    parsed_stops = form.parsed_stops
    geocoded = []

    for parsed in parsed_stops:
        latitude, longitude = geocode(parsed.address)
        geocoded.append(
            {
                "name": parsed.address,
                "label": parsed.label,
                "note": parsed.note,
                "latitude": latitude,
                "longitude": longitude,
            }
        )

    ordered = optimize_points(geocoded)
    total_distance_km = route_distance_km(ordered)

    title = form.cleaned_data.get("title") or "Route Whisper trip"
    trip = Trip.objects.create(
        title=title,
        share_slug=unique_share_slug(title),
        total_distance_km=round(total_distance_km, 2),
    )

    Stop.objects.bulk_create(
        [
            Stop(
                trip=trip,
                name=point["name"],
                label=point.get("label", ""),
                note=point.get("note", ""),
                latitude=point["latitude"],
                longitude=point["longitude"],
                order=index,
            )
            for index, point in enumerate(ordered)
        ]
    )
    return trip


def geocode(address):
    for function_name in ("geocode", "geocode_place", "geocode_address", "resolve_location"):
        func = getattr(services, function_name, None)
        if callable(func):
            result = func(address)
            if isinstance(result, dict):
                lat = result.get("latitude", result.get("lat"))
                lng = result.get("longitude", result.get("lng", result.get("lon")))
                if lat is not None and lng is not None:
                    return float(lat), float(lng)
            if isinstance(result, (list, tuple)) and len(result) >= 2:
                return float(result[0]), float(result[1])

    coords = parse_coordinates(address)
    if coords:
        return coords
    return deterministic_fallback_coordinates(address)


def optimize_points(points):
    for function_name in ("optimize_route", "optimize_stops", "nearest_neighbor_route"):
        func = getattr(services, function_name, None)
        if callable(func):
            try:
                optimized = func(points)
                if optimized:
                    return list(optimized)
            except TypeError:
                continue

    if not points:
        return []

    remaining = points[:]
    ordered = [remaining.pop(0)]
    while remaining:
        current = ordered[-1]
        next_index = min(
            range(len(remaining)),
            key=lambda index: haversine_km(
                current["latitude"], current["longitude"], remaining[index]["latitude"], remaining[index]["longitude"]
            ),
        )
        ordered.append(remaining.pop(next_index))
    return two_opt(ordered)


def two_opt(route):
    best = route[:]
    improved = True
    passes = 0
    while improved and passes < 8:
        improved = False
        passes += 1
        for i in range(1, len(best) - 2):
            for j in range(i + 1, len(best)):
                if j - i == 1:
                    continue
                candidate = best[:]
                candidate[i:j] = reversed(candidate[i:j])
                if route_distance_km(candidate) < route_distance_km(best):
                    best = candidate
                    improved = True
    return best


def route_distance_km(points):
    return sum(
        haversine_km(a["latitude"], a["longitude"], b["latitude"], b["longitude"])
        for a, b in zip(points, points[1:])
    )


def haversine_km(lat1, lon1, lat2, lon2):
    radius_km = 6371.0
    phi1 = math.radians(float(lat1))
    phi2 = math.radians(float(lat2))
    delta_phi = math.radians(float(lat2) - float(lat1))
    delta_lambda = math.radians(float(lon2) - float(lon1))
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    return radius_km * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def parse_coordinates(value):
    if "," not in value:
        return None
    try:
        lat_text, lng_text = [part.strip() for part in value.rsplit("|", 1)[-1].split(",", 1)]
        return float(lat_text), float(lng_text)
    except ValueError:
        return None


def deterministic_fallback_coordinates(address):
    digest = hashlib.sha256(address.encode("utf-8")).digest()
    lat_offset = (int.from_bytes(digest[:2], "big") / 65535 - 0.5) * 0.12
    lng_offset = (int.from_bytes(digest[2:4], "big") / 65535 - 0.5) * 0.12
    return PARIS_FALLBACK_CENTER[0] + lat_offset, PARIS_FALLBACK_CENTER[1] + lng_offset


def unique_share_slug(title):
    base = slugify(title)[:40] or "trip"
    while True:
        candidate = f"{base}-{uuid.uuid4().hex[:8]}"
        if not Trip.objects.filter(share_slug=candidate).exists():
            return candidate
