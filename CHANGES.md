# Changes: stop notes and address labels

Added a small trip-planning UX enhancement that lets users keep context with each stop.

## What changed

- Added `label` and `note` fields to `Stop` records.
- Added migration `planner/migrations/0003_stop_notes.py`.
- Updated trip input parsing to support optional labels and notes per line.
- Updated route creation so labels and notes are saved with optimized stops.
- Updated the home page with examples for the new input formats.
- Updated the trip detail page to display friendly labels, original addresses, and stop notes in the optimized route.
- Added CSS for label/note presentation.

## Supported input formats

Existing one-location-per-line input still works:

```text
Eiffel Tower
Louvre Museum
Notre-Dame Cathedral
```

New optional context formats:

```text
Meeting point @ Eiffel Tower # Meet by the south entrance
Main entrance | Louvre Museum | Use the pyramid entrance
Coffee stop | 40.7536,-73.9832 | Grab mobile order
```

Format rules:

- `Label | Address | Note`
- `Label | Address`
- `Address | Note`
- `Label @ Address # Note`
- `Address # Note`

## Integration

Run migrations after pulling this change:

```bash
python manage.py migrate
```

Then start the app as usual with the repo README instructions.