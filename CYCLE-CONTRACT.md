# Cycle 5: Polish & Integration — Contract

## Scope Statement

Harden error handling across all tools, add `fastmcp.json` configuration for easy client integration, and validate the full server end-to-end. This cycle is about making the server production-ready and easy to install/configure.

**Excludes:** New tools or features — this is polish and integration only.

## Deliverables

- `fastmcp.json` configuration file for MCP client integration
- Consistent error handling across all tools
- End-to-end validation that the server starts and lists all 5 tools
- Final lint and test pass

## Acceptance Criteria

### Configuration
1. A `fastmcp.json` file exists in the project root.
2. The config specifies the correct server entry point.
3. The config includes environment variable mapping for `OPENWEATHER_API_KEY`.

### Error Handling Consistency
4. All tools return `ValueError` for invalid input (empty city, out-of-range params).
5. All tools return `RuntimeError` for API errors with the HTTP status code and message.
6. Missing API key raises `ValueError` with actionable message across all tools.

### End-to-End Validation
7. The server starts without errors via `uv run fastmcp run`.
8. The server lists all 5 tools: geocode, reverse_geocode, get_current_weather, get_forecast, get_air_quality.
9. Each tool has a non-empty description.

### Code Quality
10. `uv run ruff check src/ tests/` produces no errors.
11. `uv run pytest` passes with all tests green (73+).
12. No unused imports or variables across the codebase.

### Documentation
13. `.env.example` is up to date.
14. The `pyproject.toml` description is accurate.

## Out of Scope

- New tools or endpoints
- UI or web interface
- Deployment configuration beyond fastmcp.json
