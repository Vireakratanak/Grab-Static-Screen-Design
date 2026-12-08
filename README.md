# Grab Plans

A mobile-first, Grab-inspired service and ride-planning app built with Python's standard library.

## Run

Use Python 3.10 or newer:

```powershell
python app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Scheduled plans are stored locally in `grab_plans.db`. Stop the server with `Ctrl+C`.

## Test

```powershell
python -m unittest discover -s tests
```

The app uses only the Python standard library and does not connect to a real Grab account, payment service, or ride provider.
