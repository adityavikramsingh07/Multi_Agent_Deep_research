"""Three agents that search the web, check what they found and write a report with sources."""

import logging
import os
import warnings

# CrewAI sends usage data to its makers unless this is set before it is imported.
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

# Notes about token counts and saved states that do not matter here.
logging.getLogger("crewai.llms").setLevel(logging.ERROR)
warnings.filterwarnings("ignore", message="A function callback cannot be saved")
