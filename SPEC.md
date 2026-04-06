# OpenWeather MCP Server — Product Specification

## Product Overview

An MCP (Model Context Protocol) server that exposes OpenWeather API data as tools for AI assistants. Built with FastMCP and Python 3.12+, it provides current weather, 5-day forecasts, air quality data, and geocoding — all accessible through any MCP-compatible client (Claude Desktop, Claude Code, etc.). The server is the bridge between natural language weather questions and structured OpenWeather API responses.

## Tech Stack

- **Language:** Python 3.12+
- **MCP Framework:** FastMCP
- **HTTP Client:** httpx (async)
- **Configuration:** python-dotenv for `.env` loading
- **Package Manager:** uv
- **Testing:** pytest + pytest-asyncio
- **Linting:** ruff

## Features

### 1. Geocoding Tool

The foundation tool that converts city names to coordinates. Most OpenWeather endpoints need lat/lon, so this tool is used internally by other tools and exposed directly for users who want coordinate lookups.

- As a user, I want to look up a city by name and get its latitude/longitude.
- As a user, I want to search with "city, state, country" for disambiguation (e.g., "Portland, OR, US" vs "Portland, ME, US").
- As a user, I want reverse geocoding — give coordinates, get the place name back.
- As a user, I want to see multiple results when a city name is ambiguous so I can pick the right one.

### 2. Current Weather Tool

The core tool — get current weather conditions for any location. Returns temperature, humidity, wind, pressure, and a human-readable description. Supports metric, imperial, and standard units as a per-request parameter.

- As a user, I want to get current weather by city name without needing to know coordinates.
- As a user, I want to choose between metric, imperial, or standard units per request.
- As a user, I want temperature, feels-like, humidity, wind speed/direction, pressure, and visibility in the response.
- As a user, I want a plain-language weather description (e.g., "scattered clouds") alongside the raw data.
- As a user, I want sunrise and sunset times included in the response.

### 3. 5-Day Forecast Tool

Multi-day forecast in 3-hour intervals. Users can request a specific number of days (1–5) and get structured forecast data back. Useful for trip planning, event weather checks, and "what's the weather this week" questions.

- As a user, I want to get a forecast for 1–5 days ahead for any city.
- As a user, I want the forecast grouped by day for readability, not just a raw list of 3-hour blocks.
- As a user, I want to see daily high/low temperatures, precipitation probability, and conditions.
- As a user, I want unit selection (metric/imperial/standard) consistent with the current weather tool.
- As a user, I want wind and humidity included in forecast entries.

### 4. Air Quality Tool

Air pollution data for any location. Returns the Air Quality Index (1–5 scale) plus individual pollutant concentrations. Requires lat/lon internally, so it chains through geocoding when given a city name.

- As a user, I want to check air quality by city name.
- As a user, I want the AQI value mapped to a human-readable label (Good, Fair, Moderate, Poor, Very Poor).
- As a user, I want individual pollutant levels (PM2.5, PM10, O3, NO2, SO2, CO).
- As a user, I want the response to clearly indicate whether air quality is safe for outdoor activities.

### 5. Error Handling & Input Validation

Robust handling of bad inputs, API failures, and rate limits. Users get clear, actionable error messages — not raw stack traces or cryptic API responses.

- As a user, I want a clear error when I provide a city that doesn't exist.
- As a user, I want a clear error when the API key is missing or invalid.
- As a user, I want graceful handling if OpenWeather's API is down or rate-limited.
- As a user, I want validation errors that tell me exactly what parameter was wrong and what's expected.

### 6. Server Configuration & Environment

Clean configuration via `.env` file for the API key, with sensible defaults for everything else. The server should be easy to install, configure, and run with minimal setup steps.

- As a user, I want to put my API key in a `.env` file and have the server pick it up automatically.
- As a user, I want to install and run the server with `uv` in two commands.
- As a user, I want a `fastmcp.json` configuration file for easy integration with MCP clients.
- As a user, I want clear documentation on how to add this server to Claude Desktop or Claude Code.

## AI Integration Opportunities

1. **Natural language location parsing** — Use an LLM to extract structured location data from ambiguous queries like "weather near my mom's house in Denver" before passing to the geocoding tool.
2. **Weather summary generation** — Instead of returning raw JSON, have the LLM compose a natural language weather briefing from the structured data (this happens naturally when the tools are used via an MCP client like Claude).
3. **Proactive alerts** — An LLM could chain the forecast and air quality tools to generate proactive advisories: "Tomorrow's AQI in Portland is forecast at 4 (Poor) — consider indoor workouts."
4. **Multi-city comparison** — An LLM can call the weather tool multiple times and synthesize a comparison ("Is it warmer in Austin or Miami right now?").

## Cycle Breakdown

| Cycle | Scope |
|-------|-------|
| **1 — Foundation** | Project scaffolding (uv, pyproject.toml, FastMCP server skeleton), .env config, geocoding tool with tests |
| **2 — Current Weather** | Current weather tool with unit selection, response formatting, and tests |
| **3 — Forecast** | 5-day forecast tool with day grouping, unit selection, and tests |
| **4 — Air Quality** | Air quality tool with AQI labels, pollutant breakdown, and tests |
| **5 — Polish & Integration** | Error handling hardening, input validation, fastmcp.json config, end-to-end validation |

## Design Direction

This is a backend/API project — there is no UI. The "design" is the tool interface: clean parameter names, consistent response shapes, and helpful descriptions that MCP clients surface to users. Every tool should return structured data that an LLM can easily interpret and summarize. Error messages should be human-readable sentences, not error codes. The developer experience (install, configure, run) should feel like three commands maximum.
