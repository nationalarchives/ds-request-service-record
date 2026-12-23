import os
import runpy
from unittest.mock import MagicMock, patch
from uuid import UUID

import pytest
from flask import session

from app import create_app
from app.main.routes.dynamics_payment_routes import gov_uk_pay_redirect
from app.main.routes.request_payment_routes import _create_new_payment
from app.main.routes.shared_payment_routes import handle_gov_uk_pay_response


class DummyPayment:
    def __init__(self):
        self.id = "TEST-ID"
        self.status = "N"
        self.payee_email = "john.doe@nationalarchives.gov.uk"
        self.gov_uk_payment_id = "GOV-UK-PAY-ID"
        self.first_name = ""
        self.last_name = ""
        self.case_number = "CAS-123"
        self.net_amount = 0
        self.delivery_amount = 0
        self.total_amount = 7500
        self.details = ""
        self.reference = "PAY-0125-33-12345"


@pytest.fixture(scope="module")
def app():
    app = create_app("config.Test")
    # We need to disable CSRF protection for those tests that POST to routes which use form.validate_on_submit()
    app.config["WTF_CSRF_ENABLED"] = False
    return app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture(
    params=[
        ("localhost", "Develop", "http", "localhost:65517"),
        ("test", "Test", "https", "test.tna.gov.uk"),
    ],
    ids=["localhost", "test"],
)
def return_url_scheme_environment(request, app):
    """Fixture to set up the environment and return URL scheme, host tuple for testing."""

    environment, config_class, expected_scheme, host = request.param

    with patch.dict(os.environ):
        os.environ["ENVIRONMENT_NAME"] = environment
        if environment == "localhost":
            # localhost should use the HTTP scheme for the return URL
            os.environ["GOV_UK_PAY_RETURN_URL_SCHEME"] = "http"
        else:
            # delete the environment variable to simulate default config behavior
            os.environ.pop("GOV_UK_PAY_RETURN_URL_SCHEME", None)

        config_file_with_path = "/app/config.py"
        # re-execute config.py so its class attributes read this fixture's patched
        # environment instead of values cached when the module was first imported.
        config = runpy.run_path(config_file_with_path)[config_class]

        with patch.dict(
            app.config,
            {
                "ENVIRONMENT_NAME": config.ENVIRONMENT_NAME,
                "GOV_UK_PAY_RETURN_URL_SCHEME": config.GOV_UK_PAY_RETURN_URL_SCHEME,
            },
        ):
            # verify that the configuration was loaded using the expected environment
            assert config.ENVIRONMENT_NAME == environment
            assert config.GOV_UK_PAY_RETURN_URL_SCHEME == expected_scheme

            yield expected_scheme, host


@patch("app.main.routes.dynamics_payment_routes.db")
@patch("app.main.routes.dynamics_payment_routes.send_email")
@patch("app.main.routes.dynamics_payment_routes.add_dynamics_payment")
def test_payment_creation_endpoint(
    mock_add_payment, mock_send_email, mock_db, client, app
):
    # Mock the payment creation to avoid real DB usage
    mock_add_payment.return_value = DummyPayment()
    mock_db.session.commit.return_value = None
    # Mock the query to check for existing payment - should return None for new payment
    mock_db.session.query.return_value.filter_by.return_value.first.return_value = None
    mock_send_email.return_value = True

    rv = client.post(
        f"{app.config.get('SERVICE_URL_PREFIX')}/create-payment/",
        json={
            "case_number": "CAS123",
            "net_amount": 75.00,
            "delivery_amount": 36.66,
            "reference": "PAY-0125-33-123",
            "payee_email": "john.doe@gmail.com",
            "first_name": "John",
            "last_name": "Doe",
            "details": "Order of 100x A4 pages",
        },
    )
    print(rv.data)
    assert rv.status_code == 201
    data = rv.get_json()
    assert "message" in data
    assert "TEST-ID" in data["message"]


@patch("app.main.routes.dynamics_payment_routes.get_dynamics_payment")
def test_make_payment_page_renders(mock_get_payment, client, app):
    dummy = DummyPayment()
    dummy.case_number = "CAS123"
    dummy.reference = "PAY-0125-33-12345"
    dummy.net_amount = 7500
    dummy.delivery_amount = 3665
    dummy.total_amount = 11165
    dummy.first_name = "John"
    dummy.last_name = "Doe"
    dummy.details = "Order of 100x A4 pages"
    mock_get_payment.return_value = dummy

    rv = client.get(f"{app.config.get('SERVICE_URL_PREFIX')}/payment/TEST-ID/")
    assert rv.status_code == 200
    assert dummy.case_number in rv.text


@patch("app.main.routes.shared_payment_routes._fetch_payment_by_type")
def test_handle_gov_uk_pay_response_invalid_payment_type(mock_fetch, client, app):
    """Test that 400 is returned for invalid payment type."""
    with client.session_transaction() as sess:
        sess["entered_through_index_page"] = True

    rv = client.get(
        f"{app.config.get('SERVICE_URL_PREFIX')}/handle-gov-uk-pay-response/invalid_type/123/"
    )
    assert rv.status_code == 400
    mock_fetch.assert_not_called()


@patch("app.main.routes.shared_payment_routes._fetch_payment_by_type")
def test_handle_gov_uk_pay_response_payment_not_found(mock_fetch, client, app):
    """Test that 404 is returned when payment record is not found."""
    with client.session_transaction() as sess:
        sess["entered_through_index_page"] = True

    mock_fetch.return_value = None

    rv = client.get(
        f"{app.config.get('SERVICE_URL_PREFIX')}/handle-gov-uk-pay-response/dynamics/123/"
    )
    assert rv.status_code == 404
    mock_fetch.assert_called_once_with("dynamics", "123")


@patch("app.main.routes.shared_payment_routes._get_gov_uk_payment_data")
@patch("app.main.routes.shared_payment_routes._fetch_payment_by_type")
def test_handle_gov_uk_pay_response_gov_uk_pay_api_failure(
    mock_fetch, mock_get_payment_data, client, app
):
    """Test that 502 is returned when GOV.UK Pay API fails to return data."""
    with client.session_transaction() as sess:
        sess["entered_through_index_page"] = True

    dummy_payment = DummyPayment()
    mock_fetch.return_value = dummy_payment

    # Mock client with no data (API failure)
    mock_client = MagicMock()
    mock_client.data = None
    mock_get_payment_data.return_value = mock_client

    rv = client.get(
        f"{app.config.get('SERVICE_URL_PREFIX')}/handle-gov-uk-pay-response/service_record/123/"
    )
    assert rv.status_code == 502
    mock_fetch.assert_called_once_with("service_record", "123")
    mock_get_payment_data.assert_called_once_with("GOV-UK-PAY-ID")


@patch("app.main.routes.shared_payment_routes._process_service_record_payment")
@patch("app.main.routes.shared_payment_routes._get_gov_uk_payment_data")
@patch("app.main.routes.shared_payment_routes._fetch_payment_by_type")
def test_handle_gov_uk_pay_response_successful_payment_clears_session(
    mock_fetch,
    mock_get_payment_data,
    mock_process_service_record_payment,
    app,
):
    dummy_payment = DummyPayment()
    mock_fetch.return_value = dummy_payment

    mock_client = MagicMock()
    mock_client.data = {"provider_id": "prov-123"}
    mock_client.is_payment_successful.return_value = True
    mock_get_payment_data.return_value = mock_client

    with app.test_request_context(
        f"{app.config.get('SERVICE_URL_PREFIX')}/handle-gov-uk-pay-response/service_record/{dummy_payment.id}/"
    ):
        session["entered_through_index_page"] = True
        session["test_key"] = "keep-if-not-cleared"
        rv = handle_gov_uk_pay_response("service_record", dummy_payment.id)

        assert "test_key" not in session
        assert "entered_through_index_page" not in session

    assert rv.status_code == 302
    assert "/request-submitted/TEST-ID" in rv.location
    mock_fetch.assert_called_once_with("service_record", "TEST-ID")
    mock_get_payment_data.assert_called_once_with("GOV-UK-PAY-ID")
    mock_process_service_record_payment.assert_called_once_with(
        dummy_payment, mock_client, "GOV-UK-PAY-ID"
    )


@patch("app.main.routes.shared_payment_routes._process_service_record_payment")
@patch("app.main.routes.shared_payment_routes._get_gov_uk_payment_data")
@patch("app.main.routes.shared_payment_routes._fetch_payment_by_type")
def test_handle_gov_uk_pay_response_unsuccessful_payment_does_not_clear_session(
    mock_fetch,
    mock_get_payment_data,
    mock_process_service_record_payment,
    app,
):
    dummy_payment = DummyPayment()
    mock_fetch.return_value = dummy_payment

    mock_client = MagicMock()
    mock_client.data = {"provider_id": "prov-123"}
    mock_client.is_payment_successful.return_value = False
    mock_get_payment_data.return_value = mock_client

    with app.test_request_context(
        f"{app.config.get('SERVICE_URL_PREFIX')}/handle-gov-uk-pay-response/service_record/{dummy_payment.id}/"
    ):
        session["entered_through_index_page"] = True
        session["test_key"] = "should-remain"
        rv = handle_gov_uk_pay_response("service_record", dummy_payment.id)

        assert session.get("test_key") == "should-remain"

    assert rv.status_code == 302
    assert "/payment-incomplete/" in rv.location
    mock_fetch.assert_called_once_with("service_record", "TEST-ID")
    mock_get_payment_data.assert_called_once_with("GOV-UK-PAY-ID")
    mock_process_service_record_payment.assert_not_called()


def test_your_order_summary_redirects_to_start_when_form_data_missing(client, app):
    """Test that your order summary redirects to service start page when form data is missing from session."""
    with client.session_transaction() as sess:
        sess["entered_through_index_page"] = True

    rv = client.get(f"{app.config.get('SERVICE_URL_PREFIX')}/your-order-summary/")

    assert rv.status_code == 302
    assert rv.location.endswith(f"{app.config.get('SERVICE_URL_PREFIX')}/")


def test_your_order_summary_renders_when_form_data_present(client, app):
    """Test that "Your order summary" renders when form data is present in the session."""
    with client.session_transaction() as sess:
        sess["entered_through_index_page"] = True
        sess["form_data"] = {
            "processing_option": "standard",
            "does_not_have_email": False,
        }

    rv = client.get(f"{app.config.get('SERVICE_URL_PREFIX')}/your-order-summary/")

    assert rv.status_code == 200
    assert "Your order summary" in rv.text


def test_payment_incomplete_continue_redirects_to_order_summary_when_form_data_present(
    client, app
):
    """Test that payment incomplete redirects to order summary when it is requested."""
    with client.session_transaction() as sess:
        sess["entered_through_index_page"] = True
        sess["form_data"] = {
            "processing_option": "standard",
            "does_not_have_email": False,
        }

    rv = client.post(
        f"{app.config.get('SERVICE_URL_PREFIX')}/payment-incomplete/",
        data={"submit": "1"},
    )

    assert rv.status_code == 302
    assert rv.location.endswith(
        f"{app.config.get('SERVICE_URL_PREFIX')}/your-order-summary/"
    )


def test_payment_incomplete_continue_redirects_to_order_summary_when_form_data_missing(
    client, app
):
    """
    Test that payment incomplete ultimately redirects to order summary even when form data is missing.
    Note: in actuality, this redirect is via the guarded "Your order summary" route (hence the `follow_redirects`)
    """
    with client.session_transaction() as sess:
        sess["entered_through_index_page"] = True

    rv = client.post(
        f"{app.config.get('SERVICE_URL_PREFIX')}/payment-incomplete/",
        data={"submit": "1"},
        follow_redirects=True,
    )

    assert rv.status_code == 200
    assert app.config.get("SERVICE_URL_PREFIX") in rv.request.path


@patch("app.main.routes.request_payment_routes._store_payment_record")
@patch("app.lib.gov_uk_pay.requests.post")
@patch("app.main.routes.request_payment_routes.calculate_amount_based_on_form_data")
@patch("app.main.routes.request_payment_routes.load_content")
@patch("app.main.routes.request_payment_routes.uuid.uuid4")
def test_service_record_payment_return_url(
    mock_uuid,
    mock_content,
    mock_amount,
    mock_create_payment_post,
    mock_store_payment_record,
    app,
    return_url_scheme_environment,
):
    """Test that the service record payment return URL uses the configured scheme rather than the incoming request scheme."""

    return_url_scheme, host = return_url_scheme_environment
    payment_id = UUID("12345678-1234-5678-1234-567812345678")
    mock_uuid.return_value = payment_id
    mock_content.return_value = {"app": {"title": "Service record"}}
    mock_amount.return_value = 7500

    # create a mock response for the create payment post request
    mock_create_payment_response = MagicMock()
    mock_create_payment_response.status_code = 201
    mock_create_payment_response.text = ""

    # Use a fixed expected URL to independently verify that the return URL
    # uses the configured scheme rather than the incoming request scheme
    mock_create_payment_response.json.return_value = {
        "payment_id": "abc123",
        "_links": {"next_url": {"href": "https://pay"}},
    }
    # ensure that calling raise_for_status does not raise an exception.
    mock_create_payment_response.raise_for_status.return_value = None

    # patch the post request for payment api to return the mock response
    mock_create_payment_post.return_value = mock_create_payment_response

    # Keep the request scheme opposite to the configured scheme to verify the
    # return URL uses config, not the incoming request
    incoming_scheme = "https" if return_url_scheme == "http" else "http"
    with app.test_request_context("/", base_url=f"{incoming_scheme}://{host}"):
        assert _create_new_payment({"requester_email": "test@example.com"}, "hash") == (
            "https://pay"
        )

    mock_create_payment_post.assert_called_once()
    assert mock_create_payment_post.call_args.kwargs["json"]["return_url"] == (
        f"{return_url_scheme}://{host}/request-a-military-service-record/"
        f"handle-gov-uk-pay-response/service_record/{payment_id}/"
    )
    mock_store_payment_record.assert_called_once()


@patch("app.main.routes.dynamics_payment_routes.add_gov_uk_dynamics_payment")
@patch("app.lib.gov_uk_pay.requests.post")
@patch("app.main.routes.dynamics_payment_routes.get_dynamics_payment")
@patch("app.main.routes.dynamics_payment_routes.uuid.uuid4")
def test_dynamics_payment_return_url(
    mock_uuid,
    mock_get_dynamics_payment,
    mock_create_payment_post,
    mock_store_payment_record,
    app,
    return_url_scheme_environment,
):
    """Test that the dynamics payment return URL uses the configured scheme rather than the incoming request scheme."""

    return_url_scheme, host = return_url_scheme_environment
    payment_id = UUID("12345678-1234-5678-1234-567812345678")
    mock_uuid.return_value = payment_id

    # patch to return a dummy payment object for the get_dynamics_payment call
    mock_get_dynamics_payment.return_value = DummyPayment()

    # create a mock response for the create payment post request
    mock_create_payment_response = MagicMock()
    mock_create_payment_response.status_code = 201
    mock_create_payment_response.text = ""

    # Use a fixed expected URL to independently verify that the return URL
    # uses the configured scheme rather than the incoming request scheme
    mock_create_payment_response.json.return_value = {
        "payment_id": "abc123",
        "_links": {"next_url": {"href": "https://pay"}},
    }
    # ensure that calling raise_for_status does not raise an exception.
    mock_create_payment_response.raise_for_status.return_value = None

    # patch the post request for payment api to return the mock response
    mock_create_payment_post.return_value = mock_create_payment_response

    # Keep the request scheme opposite to the configured scheme to verify the
    # return URL uses config, not the incoming request
    incoming_scheme = "https" if return_url_scheme == "http" else "http"
    with app.test_request_context("/", base_url=f"{incoming_scheme}://{host}"):
        response = gov_uk_pay_redirect("TEST-ID")

    assert response.status_code == 302
    assert response.location == "https://pay"
    mock_create_payment_post.assert_called_once()
    assert mock_create_payment_post.call_args.kwargs["json"]["return_url"] == (
        f"{return_url_scheme}://{host}/request-a-military-service-record/"
        f"handle-gov-uk-pay-response/dynamics/{payment_id}/"
    )
    mock_store_payment_record.assert_called_once()
