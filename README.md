# Atlas Platform

Incident intelligence and reliability engineering sandbox. Synthetic data only. No cloud credentials or paid APIs are required.

## Local or Codespaces quickstart

Use Python 3.12. Run `python -m atlas` and open port 8000 (keep the forwarded port private). In another terminal run `python -m unittest discover -s tests -v`. See `/health`, `/incidents` and `/docs` on the running service.

For containers: `docker compose up --build`. Stop the application and Codespace when finished. Do not enable paid usage.
