"""Three agents that search the web, check what they found and write a report with sources."""

import os

# CrewAI sends usage data to its makers unless this is set before it is imported.
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
