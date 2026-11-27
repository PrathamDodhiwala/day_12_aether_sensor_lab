# AETHER — Sensor Intelligence Lab

Day 12 of the 60-Day End-of-Year Project Marathon.

A Streamlit application for analysing environmental and equipment sensor readings. Features a built-in seven-day synthetic dataset, a distinctive nature-inspired control-room interface, interactive timelines, channel comparison, rolling-median/MAD anomaly screening, an event journal, and CSV exports.

## Run on Windows (Python 3.10)

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip --timeout 600 --retries 10
python -m pip install -r requirements.txt --no-cache-dir --timeout 600 --retries 10
streamlit run app.py
```

If PowerShell blocks activation, first run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

## CSV format

Required: `timestamp` and at least one of `temperature`, `humidity`, `air_quality`, `vibration`.

Example:

```csv
timestamp,temperature,humidity,air_quality,vibration
2026-11-12 10:00:00,25.3,60,48,1.3
2026-11-12 10:05:00,25.6,59,51,1.4
```

At least five timestamped records are required. Demo data is available without upload.

## Method and limitations

A rolling median is used as the baseline. Absolute deviations are compared against a threshold derived from the rolling median absolute deviation (MAD). This is a rule-based statistical screen, not a trained ML model or verified fault detector. The method can miss sustained changes, and its performance depends on sampling cadence, window size, and noise. The sample readings are synthetic. The application does not ingest live sensor feeds.
