# Feature flags

Feature flags let us merge changes without releasing them immediately. Flags are
environment variables, disabled by default, rather than user-facing settings.

## Configuration

Define flags in the `Features` class in `config.py`. For example:

```python
class Features:
    ENABLE_FEATURE_13: bool = strtobool(os.getenv("ENABLE_FEATURE_13", "False"))
```

`Production` inherits from `Features`; `Staging`, `Develop` and `Test` inherit
from `Production`. Flags default to `False` when the variable is absent, except
that `ENABLE_FEATURE_13` defaults to `True` in Staging. An explicit environment
value overrides that default.

Use the existing `strtobool` helper to convert environment strings to booleans.
It accepts values such as `True` and `False`, case-insensitively, and raises
`ValueError` for unrecognised values. An invalid flag prevents configuration
from loading rather than silently selecting a behaviour.

Application code reads the parsed boolean through Flask configuration:

```python
current_app.config["ENABLE_FEATURE_13"]
```

For journey changes, keep the flag check in a named
[state-machine condition](state-machine.md), alongside the other routing rules.
Do not read environment strings directly in route handlers or treat the string
`"False"` as a boolean: a non-empty string is truthy in Python.

Flags are evaluated when `config.py` loads. They are not live runtime switches:
the application must restart with the new environment to pick up a change.
Deployments stay on the existing behaviour unless the flag is explicitly enabled
in that deployment's environment or the environment-specific config defaults it
on.

## Enabling a flag locally

Docker Compose already loads the ignored `.env` file into the app container.
Set the flag there:

```dotenv
ENABLE_FEATURE_13=True
```

Recreate the app container so it receives the updated environment:

```sh
docker compose up -d --no-deps --force-recreate --wait app
```

Editing `.env` alone, or restarting the existing container without recreating
it, does not update the container's environment. Keep `.env.example` disabled
by default; local opt-in belongs in `.env`, not in committed configuration.

## Feature 13

The British Army Commissioned Officer journey introduced by Feature 13 is now
the default: users go to "We may hold this record" after the commissioned-officer
form, and the order-type page no longer shows the transfer and waiting guidance.
`ENABLE_FEATURE_13` no longer changes this behaviour.

## Testing

Feature 13 is now the default behaviour, covered by the normal unit and
Playwright suites; its flag no longer changes the journey or page content.
