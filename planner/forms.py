from dataclasses import dataclass

from django import forms


MIN_STOPS = 5
MAX_STOPS = 20


@dataclass
class ParsedStop:
    address: str
    label: str = ""
    note: str = ""


class TripForm(forms.Form):
    title = forms.CharField(
        max_length=160,
        required=False,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Saturday museum walk",
                "class": "form-control",
            }
        ),
    )
    stops_text = forms.CharField(
        label="Stops",
        help_text="Enter one stop per line. Optional: Label | Address | Note, or Label @ Address # Note.",
        widget=forms.Textarea(
            attrs={
                "rows": 12,
                "placeholder": "Meeting point | Eiffel Tower | Meet by the south entrance\nLouvre Museum # Use the pyramid entrance\nNotre-Dame Cathedral\nLuxembourg Gardens\nArc de Triomphe",
                "class": "form-control stop-input",
            }
        ),
    )

    def clean_stops_text(self):
        raw_text = self.cleaned_data["stops_text"]
        parsed_stops = []

        for line in raw_text.splitlines():
            parsed = self.parse_stop_line(line)
            if parsed:
                parsed_stops.append(parsed)

        if len(parsed_stops) < MIN_STOPS:
            raise forms.ValidationError(f"Please enter at least {MIN_STOPS} stops.")
        if len(parsed_stops) > MAX_STOPS:
            raise forms.ValidationError(f"Please enter no more than {MAX_STOPS} stops.")

        self.parsed_stops = parsed_stops
        return raw_text

    @staticmethod
    def parse_stop_line(line):
        text = line.strip()
        if not text:
            return None

        label = ""
        note = ""
        address = text

        if "|" in text:
            parts = [part.strip() for part in text.split("|")]
            parts = [part for part in parts if part]
            if len(parts) >= 3:
                label, address = parts[0], parts[1]
                note = " | ".join(parts[2:])
            elif len(parts) == 2:
                first, second = parts
                if _looks_like_note(second):
                    address, note = first, second
                else:
                    label, address = first, second
            elif len(parts) == 1:
                address = parts[0]
        else:
            if "#" in text:
                text, note = [part.strip() for part in text.split("#", 1)]
            if " @ " in text:
                label, address = [part.strip() for part in text.split(" @ ", 1)]
            else:
                address = text.strip()

        if not address:
            raise forms.ValidationError("Each stop needs an address or place name.")

        return ParsedStop(address=address[:255], label=label[:120], note=note[:280])


def _looks_like_note(value):
    lower = value.lower()
    note_markers = ("meet", "use ", "enter", "entrance", "door", "gate", "call", "pickup", "delivery", "leave", "ask", "bring")
    return any(marker in lower for marker in note_markers) or len(value) > 80
