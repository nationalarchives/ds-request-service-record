# Session invalidation

SESSION_INVALIDATION_VERSION (an integer in config.py, not an environment variable) lets you safely clear user sessions when an app update makes old session data incompatible with the new version.

## How it works

On a user's next active request, the app compares their session version against the current config:

- No version: Sets it to the current version and keeps their data.
- Matching version: Leaves the session alone.
- Different version: Clears the session and updates to the current version (meaning users lose unsaved form progress and have to restart).

(Note: Healthchecks and static file requests do not trigger this check.)

## Using it in a release

1. Only use when necessary: Don't change the version for routine updates.
2. Update the config: Increment the integer in config.py.
3. Test thoroughly: Check how the app handles sessions with old versions, new versions, and no versions—paying close attention to payment returns and file uploads.

## Why not change the session cookie name?

Changing `SESSION_COOKIE_NAME` makes the app look for a completely different cookie, completely bypassing version checks and dropping existing sessions. Keep the cookie name stable.
