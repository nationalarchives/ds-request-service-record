from flask_wtf import FlaskForm
from tna_frontend_jinja.wtforms import (
    TnaRadiosWidget,
    TnaSubmitWidget,
    TnaTextInputWidget,
)
from wtforms import (
    HiddenField,
    RadioField,
    StringField,
    SubmitField,
)
from wtforms.fields.choices import SelectChoice
from wtforms.validators import InputRequired, Length

from app.constants import FIELD_LENGTH_LIMITS
from app.lib.content import get_field_content, load_content
from app.main.forms.validation_helpers.text_field_conditionally_required import (
    text_field_required_unless_radio_has_specific_selection,
)


class HaveYouPreviouslyMadeARequest(FlaskForm):
    content = load_content()

    service_branch = HiddenField()

    were_they_a_commissioned_officer = HiddenField()

    have_you_previously_made_a_request = RadioField(
        get_field_content(content, "have_you_previously_made_a_request", "label"),
        choices=[
            SelectChoice(
                "yes_mod",
                get_field_content(
                    content, "have_you_previously_made_a_request", "options"
                )["yes_mod"],
            ),
            SelectChoice(
                "yes_tna",
                get_field_content(
                    content, "have_you_previously_made_a_request", "options"
                )["yes_tna"],
            ),
            SelectChoice(
                "no",
                get_field_content(
                    content, "have_you_previously_made_a_request", "options"
                )["no"],
            ),
        ],
        validators=[
            InputRequired(
                message=get_field_content(
                    content, "have_you_previously_made_a_request", "messages"
                )["required"]
            )
        ],
        widget=TnaRadiosWidget(),
    )

    case_reference_number = StringField(
        get_field_content(content, "case_reference_number", "label"),
        description=get_field_content(content, "case_reference_number", "hint_text"),
        widget=TnaTextInputWidget(),
        validators=[
            text_field_required_unless_radio_has_specific_selection(
                radio_field_name="have_you_previously_made_a_request",
                permissible_selection="no",
                message=get_field_content(content, "case_reference_number", "messages")[
                    "required"
                ],
            ),
            Length(
                max=FIELD_LENGTH_LIMITS["m"],
                message=get_field_content(content, "case_reference_number", "messages")[
                    "too_long"
                ],
            ),
        ],
    )

    submit = SubmitField(
        get_field_content(
            content, "have_you_previously_made_a_request", "call_to_action"
        ),
        widget=TnaSubmitWidget(),
    )
