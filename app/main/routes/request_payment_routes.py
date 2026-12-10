import hashlib
import uuid
from datetime import UTC, datetime

import requests
from flask import current_app, redirect, session, url_for

from app.lib.api import JSONAPIError, ResourceForbidden, ResourceNotFound
from app.lib.check_for_fields_required_by_gov_uk_pay import (
    check_for_fields_required_by_gov_uk_pay,
)
from app.lib.content import load_content
from app.lib.db.db_handler import (
    add_service_record_request,
    delete_service_record_request,
    hash_check,
    transform_form_data_to_record,
)
from app.lib.db.models import ServiceRecordRequest
from app.lib.decorators.state_machine_decorator import with_state_machine
from app.lib.gov_uk_pay import (
    FAILED_PAYMENT_STATUSES,
    SUCCESSFUL_PAYMENT_STATUSES,
    UNFINISHED_PAYMENT_STATUSES,
    GOVUKPayAPIClient,
    create_payment,
)
from app.lib.price_calculations import calculate_amount_based_on_form_data
from app.main import bp


@bp.route("/return-from-gov-uk-pay/")
@with_state_machine
def return_from_gov_uk_pay(state_machine):
    state_machine.continue_on_return_from_gov_uk_redirect()
    return redirect(url_for(state_machine.route_for_current_state))


@bp.route("/send-to-gov-uk-pay/")
def send_to_gov_uk_pay():
    """Initiate payment process for service record request."""
    form_data = session.get("form_data")

    if form_data is None:
        current_app.logger.warning(
            "Missing form_data in session when sending to GOV.UK Pay; "
            "redirecting to start-again page."
        )
        return redirect(url_for("main.sorry_you_will_have_to_start_again"))

    if not check_for_fields_required_by_gov_uk_pay(form_data, current_app):
        return redirect(url_for("main.sorry_you_will_have_to_start_again"))

    transformed_data = transform_form_data_to_record(form_data)

    try:
        return _create_new_payment_or_redirect(transformed_data)

    except (JSONAPIError, ResourceForbidden, ResourceNotFound, ValueError) as e:
        current_app.logger.error(f"Unexpected error in payment creation: {e}")
        return redirect(url_for("main.payment_link_creation_failed"))


def _create_new_payment_or_redirect(form_data: dict):
    record_hash = _hash_form_data(form_data)
    if (existing_record := hash_check(record_hash)) and (
        redirect_response := _handle_existing_payment(existing_record)
    ):
        return redirect_response

    payment_url = _create_new_payment(form_data, record_hash)
    return redirect(payment_url)


def _hash_form_data(form_data: dict) -> str:
    """Generate hash for form data to detect duplicates."""
    return hashlib.sha256(str(form_data).encode()).hexdigest()


def _create_new_payment(form_data: dict, record_hash: str) -> str:
    """Create new payment and return payment URL."""
    content = load_content()
    unique_id = str(uuid.uuid4())

    try:
        amount = calculate_amount_based_on_form_data(form_data)
    except (requests.RequestException, ValueError) as e:
        current_app.logger.error(f"Error calculating amount: {e}")
        return url_for("main.payment_link_creation_failed")

    if amount <= 0:
        current_app.logger.error("Amount calculation returned non-positive value")
        return url_for("main.payment_link_creation_failed")

    reference = _generate_reference()

    response = create_payment(
        amount=amount,
        description=content["app"]["title"],
        reference=reference,
        email=form_data.get("requester_email"),
        return_url=url_for(
            "main.handle_gov_uk_pay_response",
            payment_type="service_record",
            id=unique_id,
            _external=True,
            _scheme=current_app.config["GOV_UK_PAY_RETURN_URL_SCHEME"],
        ),
    )

    if not response:
        current_app.logger.error("GOV.UK Pay failed to respond/create payment")
        return url_for("main.payment_link_creation_failed")

    payment_url = response.get("_links", {}).get("next_url", {}).get("href")
    payment_id = response.get("payment_id")

    if not payment_url or not payment_id:
        current_app.logger.error("Invalid payment response from GOV.UK Pay")
        return url_for("main.payment_link_creation_failed")

    record = _store_payment_record(form_data, record_hash, unique_id, payment_id)

    if not record:
        current_app.logger.error("Failed to store payment record in database")
        return url_for("main.payment_link_creation_failed")

    return payment_url


def _generate_reference() -> str:
    """
    Generate a unique payment reference using date prefix and UUID.
    Format: TNA<date><uuid>
    Example: TNA20260725a1b2c3d4e5f67890abcdef12345678
    """
    date_stamp = datetime.now(UTC).strftime("%Y%m%d")
    unique_id = uuid.uuid4().hex

    return f"TNA{date_stamp}{unique_id}"


def _store_payment_record(
    form_data: dict, record_hash: str, unique_id: str, payment_id: str
) -> ServiceRecordRequest | None:
    """Store payment record in database with transaction safety."""

    data = {
        **form_data,
        "record_hash": record_hash,
        "id": unique_id,
        "gov_uk_payment_id": payment_id,
        "created_at": datetime.now(UTC),
    }

    record = add_service_record_request(data)

    if record is None:
        raise ValueError("Failed to store payment record in database")

    current_app.logger.info(
        f"Created payment record: {unique_id} with payment ID: {payment_id}"
    )

    return record


def _handle_existing_payment(existing_record):
    """Handle redirection for existing payment records."""
    payment_id = existing_record.gov_uk_payment_id
    client = GOVUKPayAPIClient()
    client.get_payment(payment_id)

    if not client.data:
        current_app.logger.warning(
            f"Could not retrieve payment data for existing record: {existing_record.id}"
        )
        delete_service_record_request(existing_record)
        return None

    payment_status = client.get_payment_status()

    if payment_status in SUCCESSFUL_PAYMENT_STATUSES:
        return redirect(url_for("main.request_submitted", id=existing_record.id))
    elif payment_status in UNFINISHED_PAYMENT_STATUSES:
        return redirect(
            f"https://card.payments.service.gov.uk/card_details/{payment_id}"
        )
    elif payment_status in FAILED_PAYMENT_STATUSES:
        current_app.logger.info(f"Cleaning up failed payment: {payment_id}")
        delete_service_record_request(existing_record)

    return None
