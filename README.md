# Atlas Platform

Incident intelligence and reliability engineering sandbox. Synthetic data only. No cloud credentials or paid APIs are required.

## Quickstart

Use Python 3.12. Run `python -m atlas` and open port 8000 (keep forwarded ports private). In another terminal run `python -m unittest discover -s tests -v`. Explore `/health`, `/incidents` and `/docs`.

For containers: `docker compose up --build`. Stop the application and Codespace when finished. Do not enable paid usage.
