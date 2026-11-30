# Feature flags

Feature flags let us merge changes without releasing them immediately. Flags are
environment variables, disabled by default, rather than user-facing settings.

## Configuration

There are currently no feature flags. Define future flags in the `Features`
class in `config.py`. For example, using a hypothetical flag:

```python
class Features:
    ENABLE_EXAMPLE_FEATURE: bool = strtobool(
        os.getenv("ENABLE_EXAMPLE_FEATURE", "False")
    )
```

`Production` inherits from `Features`; `Staging`, `Develop` and `Test` inherit
from `Production`. Flags should default to `False` when the variable is absent.
An environment-specific configuration can override that default.

Use the existing `strtobool` helper to convert environment strings to booleans.
It accepts values such as `True` and `False`, case-insensitively, and raises
`ValueError` for unrecognised values. An invalid flag prevents configuration
from loading rather than silently selecting a behaviour.

Application code reads the parsed boolean through Flask configuration:

```python
current_app.config["ENABLE_EXAMPLE_FEATURE"]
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
ENABLE_EXAMPLE_FEATURE=True
```

Recreate the app container so it receives the updated environment:

```sh
docker compose up -d --no-deps --force-recreate --wait app
```

Editing `.env` alone, or restarting the existing container without recreating
it, does not update the container's environment. Keep `.env.example` disabled
by default; local opt-in belongs in `.env`, not in committed configuration.

## Testing

Test both values of a flag explicitly, independently of the local environment.
For browser tests, ensure the app is running with the intended flag value.
The app and the Playwright runner are separate processes: a runner environment
variable does not change the app's configuration.
