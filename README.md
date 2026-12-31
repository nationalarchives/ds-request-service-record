# TNA Python Flask Application

## Quickstart

```sh
# Build and start the container
docker compose up -d

# Create an empty buckets
./test/create-buckets.sh
```

### Add the static assets

During the first time install, your `app/static/assets` directory will be empty.

As you mount the project directory to the `/app` volume, the static assets from TNA Frontend installed inside the container will be "overwritten" by your empty directory.

To add back in the static assets, run:

```sh
docker compose exec app cp -r /app/node_modules/@nationalarchives/frontend/nationalarchives/assets /app/app/static
```

### Run tests

```sh
docker compose exec app poetry run python -m pytest
```

### AWS credentials for local development

Docker Compose supplies S3 Ninja credentials through `S3_ACCESS_KEY_ID` and
`S3_SECRET_ACCESS_KEY`. These apply only to the client using `S3_ENDPOINT`;
they do not override credentials for SES or other AWS services locally.

SES uses Boto3's default credential chain. The host's `~/.aws` directory is
mounted into the app container, so set `AWS_PROFILE` in `.env` to select your
AWS CLI profile if needed. Refresh your login if that profile uses temporary
credentials. Do not set global `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, or
`AWS_SESSION_TOKEN` to S3 Ninja values: environment credentials take precedence
over profile credentials and so Boto3 will be passing these incorrect credentials
to AWS - resulting in errors.

### Format and lint code

```sh
docker compose exec app format
```

### Create the database schema

`create_database.py` creates database tables (if they do not already exist).

```sh
docker compose exec app poetry run python create_database.py
```

### Run WireMock server for local development

For local development, we use a mock server instead of connecting to external APIs.

The server will run on `http://localhost:65498` and is visible to your app on `http://mock-record-copying-service-api:8080/`.

To use the live API, set this in your `.env`:

```
RECORD_COPYING_SERVICE_API_URL=[live record copying service API URL]
```

## Environment variables

In addition to the [base Docker image variables](https://github.com/nationalarchives/docker/blob/main/docker/tna-python/README.md#environment-variables), this application has support for:

| Variable                          | Purpose                                                                                          | Default                                                   |
| --------------------------------- | ------------------------------------------------------------------------------------------------ | --------------------------------------------------------- |
| `CONFIG`                          | The configuration to use                                                                         | `config.Production`                                       |
| `DEBUG`                           | If true, allow debugging[^1]                                                                     | `False`                                                   |
| `PROXY_DEPTH`                     | The number of proxies to trust for `X-Forwarded-` headers[^2]                                    | `0`                                                       |
| `SENTRY_DSN`                      | The Sentry DSN (project code)                                                                    | _none_                                                    |
| `SENTRY_SAMPLE_RATE`              | How often to sample traces and profiles (0-1.0)                                                  | production: `0.1`, staging: `1`, develop: `0`             |
| `COOKIE_DOMAIN`                   | The domain to save cookie preferences against                                                    | `.nationalarchives.gov.uk`                                |
| `COOKIE_PREFERENCES_URL`          | The URL for changing cookie preferences                                                          | `/cookies/`                                               |
| `CSP_IMG_SRC`                     | A comma separated list of CSP rules for `img-src`                                                | `'self'`                                                  |
| `CSP_SCRIPT_SRC`                  | A comma separated list of CSP rules for `script-src`                                             | `'self'`                                                  |
| `CSP_STYLE_SRC`                   | A comma separated list of CSP rules for `style-src`                                              | `'self'`                                                  |
| `CSP_FONT_SRC`                    | A comma separated list of CSP rules for `font-src`                                               | `'self'`                                                  |
| `CSP_CONNECT_SRC`                 | A comma separated list of CSP rules for `connect-src`                                            | `'self'`                                                  |
| `CSP_MEDIA_SRC`                   | A comma separated list of CSP rules for `media-src`                                              | `'self'`                                                  |
| `CSP_WORKER_SRC`                  | A comma separated list of CSP rules for `worker-src`                                             | `'self'`                                                  |
| `CSP_FRAME_SRC`                   | A comma separated list of CSP rules for `frame-src`                                              | `'self'`                                                  |
| `CSP_REPORT_URI`                  | The URL to report CSP violations to                                                              | _none_                                                    |
| `FORCE_HTTPS`                     | Redirect requests to HTTPS as part of the CSP                                                    | `False`                                                   |
| `CACHE_TYPE`                      | https://flask-caching.readthedocs.io/en/latest/#configuring-flask-caching                        | _none_                                                    |
| `CACHE_DEFAULT_TIMEOUT`           | The number of seconds to cache pages for                                                         | production: `300`, staging: `60`, develop: `1`, test: `1` |
| `CACHE_DIR`                       | Directory for storing cached responses when using `FileSystemCache`                              | `/tmp`                                                    |
| `CACHE_REDIS_URL`                 | The connection string for Redis when using `CACHE_TYPE=RedisCache`                               | _none_                                                    |
| `WAGTAIL_API_URL`                 | Base URL of the Wagtail API used to retrieve global notifications                                | _none_                                                    |
| `WAGTAIL_API_KEY`                 | Optional API key for the Wagtail API                                                             | _none_                                                    |
| `WAGTAIL_API_CACHE_TIMEOUT`       | Number of seconds to cache Wagtail notifications                                                 | `900`                                                     |
| `GA4_ID`                          | The Google Analytics 4 ID                                                                        | _none_                                                    |
| `GOV_UK_PAY_API_KEY`              | GOV.UK Pay API key                                                                               | _none_ (required for payments)                            |
| `GOV_UK_PAY_API_URL`              | GOV.UK Pay create payment endpoint URL                                                           | _none_ (required for payments)                            |
| `GOV_UK_PAY_RETURN_URL_SCHEME`    | GOV.UK Pay return URL scheme                                                                     | production/staging/develop/test:`https`, localhost:`http` |
| `PERMANENT_SESSION_LIFETIME`      | Session duration in seconds                                                                      | `86400` (1 day)                                           |
| `SQLALCHEMY_DATABASE_URI`         | SQLAlchemy database connection string                                                            | _none_ (required)                                         |
| `SQLALCHEMY_TRACK_MODIFICATIONS`  | SQLAlchemy event system toggle                                                                   | `False`                                                   |
| `SESSION_COOKIE_SECURE`           | Whether cookies are marked secure (develop config override)                                      | `True`                                                    |
| `SESSION_REDIS_URL`               | Redis URL connection string for sessions                                                         | _none_                                                    |
| `AWS_DEFAULT_REGION`              | AWS region for clients (SES/S3)                                                                  | `eu-west-2`                                               |
| `S3_ENDPOINT`                     | Custom S3 endpoint (Docker Compose uses S3 Ninja)                                                | _none_                                                    |
| `S3_ACCESS_KEY_ID`                | Access key for `S3_ENDPOINT`; must be set with `S3_SECRET_ACCESS_KEY`                            | _none_                                                    |
| `S3_SECRET_ACCESS_KEY`            | Secret key for `S3_ENDPOINT`; leaves other AWS clients on the default credential chain           | _none_                                                    |
| `PROOF_OF_DEATH_BUCKET_NAME`      | S3 bucket location for uploaded proof-of-death files                                             | _none_ (required for file uploads)                        |
| `PROOF_OF_DEATH_HOLDING_PREFIX`   | S3 prefix used for holding proof-of-death files                                                  | `holding/`                                                |
| `PROOF_OF_DEATH_SUBMITTED_PREFIX` | S3 prefix used for submitted proof-of-death files                                                | `submitted/`                                              |
| `MAX_UPLOAD_ATTEMPTS`             | Number of retry attempts for S3 uploads                                                          | `3`                                                       |
| `EMAIL_FROM`                      | The address which SES will send emails from                                                      | _none_                                                    |
| `EMAIL_FROM_NAME`                 | The display name SES will use for outgoing emails                                                | _none_                                                    |
| `DYNAMICS_INBOX`                  | The address which SES will send Dynamics emails to                                               | _none_                                                    |
| `RECORD_COPYING_SERVICE_API_URL`  | Base URL of the Record Copying Service API (used for `GetCountry` and `GetDeliveryPrice`)        | production/staging/develop: _none_, test: mock URL        |
| `MOD_COPYING_API_URL`             | The URL of the MOD Record Copying Service API, which receives notification of the second payment | _none_                                                    |

[^1] [Debugging in Flask](https://flask.palletsprojects.com/en/2.3.x/debugging/)
[^2] [Tell Flask it is Behind a Proxy](https://flask.palletsprojects.com/en/stable/deploying/proxy_fix/)

Wagtail API failures are logged and retried after 30 seconds; pages remain
available without the notification while the API is unavailable.
