from datetime import date
from xml.sax.saxutils import escape

import requests
from flask import current_app

from app.lib.aws import send_email
from app.lib.boundary_years import BoundaryYears
from app.lib.date_of_birth import parse_date_of_birth
from app.lib.db.models import DynamicsPayment, ServiceRecordRequest

DYNAMICS_REQUEST_FIELD_MAP = [
    ("mandatory_forename", "requester_first_name"),
    ("mandatory_surname", "requester_last_name"),
    ("mandatory_email", "requester_email"),
    ("mandatory_address1", "requester_address1"),
    ("address2", "requester_address2"),
    ("mandatory_town", "requester_town_city"),
    ("county", "requester_county"),
    ("postcode", "requester_postcode"),
    ("mandatory_country", "requester_country"),
    ("mandatory_certificate_forename", "forenames"),
    ("mandatory_certificate_surname", "last_name"),
    ("mandatory_birth_date", "date_of_birth"),
    ("birth_place", "place_of_birth"),
    ("service_number", "service_number"),
    ("regiment", "regiment"),
    ("mandatory_upload_file_name", "proof_of_death"),
    ("enquiry", "additional_information"),
    (
        "mandatory_catalogue_reference",
        "catalogue_reference",
    ),
    ("certificate_othernames", "other_last_names"),
    ("date_of_death", "date_of_death"),
    ("mod_barcode_number", "mod_reference"),
    ("service_branch", "service_branch"),
    ("commissioned_officer", "were_they_a_commissioned_officer"),
    ("died_in_service", "died_in_service"),
    ("prior_contact_reference", "case_reference_number"),
    ("payment_date", "payment_date"),
    ("delivery_type", "delivery_type"),
    ("process_type", "processing_option"),
    ("payment_reference", "payment_reference"),
    ("amount_received", "amount_received"),
    ("provider_id", "provider_id"),
]


class DynamicsClosureStatus:
    FOIOP = "FOIOP"  # Open record - Over 115
    FOICD = "FOICD"  # Closed record - Proof of Death provided
    FOICDN = "FOICDN"  # Closed record - No Proof of Death provided


def send_request_to_dynamics(record: ServiceRecordRequest) -> bool:
    return send_email(
        to=current_app.config["DYNAMICS_INBOX"],
        subject=subject_status(record),
        body=generate_tagged_request(record),
    )


def is_open_record(dob: date) -> bool:
    """Return whether the birth year falls before the closed-record boundary."""
    return dob.year < BoundaryYears.first_birth_year_for_closed_records()


def proof_of_death_not_required(processing_option: str, dob: date) -> bool:
    # Open records never require proof of death.
    if is_open_record(dob):
        return True

    # For closed records:
    # - standard orders with a birth year before the boundary don't require proof of death.
    # - everything else requires proof of death.
    return (
        dob.year
        < BoundaryYears.first_birth_year_standard_orders_require_proof_of_death()
        and processing_option == "standard"
    )


def determine_dynamics_closure_status(
    date_of_birth: str, has_proof_of_death: bool, processing_option: str
) -> str:
    """Determine the Dynamics status from the DOB, processing option and proof of death.

    - Open records use FOIOP.
    - Closed records use FOICD when
        1. proof of death is unnecessary
        2. proof of death has been supplied
    - When required proof is required and missing use FOICDN.
    """
    dob = parse_date_of_birth(date_of_birth)
    if is_open_record(dob):
        return DynamicsClosureStatus.FOIOP

    if proof_of_death_not_required(processing_option, dob):
        # Dynamics uses FOICD even without an upload when proof is not required.
        return DynamicsClosureStatus.FOICD

    if has_proof_of_death:
        return DynamicsClosureStatus.FOICD
    else:
        return DynamicsClosureStatus.FOICDN


def has_proof_of_death(record: ServiceRecordRequest) -> bool:
    return bool(record.proof_of_death and record.proof_of_death != "EMPTY")


def subject_status(record: ServiceRecordRequest) -> str:
    closure_status = determine_dynamics_closure_status(
        date_of_birth=record.date_of_birth,
        has_proof_of_death=has_proof_of_death(record),
        processing_option=record.processing_option,
    )

    option = "1" if record.processing_option == "standard" else "2"
    return f"? FOI DIRECT MOD {closure_status}{option}"


def send_payment_to_mod_copying_app(payment: DynamicsPayment) -> bool:
    payload = {
        "CaseNumber": payment.case_number,
        "PayReference": payment.reference,
        "GovUkProviderId": payment.provider_id,
        "Amount": (payment.total_amount / 100),
        "Date": payment.payment_date.strftime("%Y-%m-%d %H:%M:%S"),
    }

    try:
        # catch both connection-level errors and HTTP response errors
        response = requests.post(
            current_app.config["MOD_COPYING_API_URL"],
            json=payload,
            headers={"Content-Type": "application/json"},
        )
        response.raise_for_status()
        return True
    except requests.RequestException as e:
        # log the exception and response body, if available
        current_app.logger.error(
            f"Error sending payment to MOD Copying app for payment {payment.id}: {e}:  {e.response.text if e.response is not None else 'No response'}"
        )
        return False


def _generate_tagged_data(mapping: list[tuple[str, str | None]], obj) -> str:
    chunks = []
    for tag, attr in mapping:
        # If mandatory_upload_file_name is missing, insert the placeholder text
        # Dynamics has this as a required field so we must provide something here
        if tag != "mandatory_upload_file_name":
            value = getattr(obj, attr) if attr else None
            if value:
                text = str(value)
                chunks.append(f"<{tag}>{escape(text)}</{tag}>")
        else:
            if (
                determine_dynamics_closure_status(
                    obj.date_of_birth, has_proof_of_death(obj), obj.processing_option
                )
                != DynamicsClosureStatus.FOIOP
            ):
                value = getattr(obj, attr) if attr else None
                if value:
                    text = str(value)
                    if text != "EMPTY":
                        chunks.append(f"<{tag}>{escape(text)}</{tag}>")
            else:
                chunks.append(f"<{tag}>Not applicable</{tag}>")
    return "\n".join(chunks)


def generate_tagged_request(record: ServiceRecordRequest) -> str:
    return _generate_tagged_data(DYNAMICS_REQUEST_FIELD_MAP, record)
