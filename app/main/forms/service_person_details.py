from flask_wtf import FlaskForm
from tna_frontend_jinja.wtforms import (
    TnaDateField,
    TnaRadiosWidget,
    TnaSubmitWidget,
    TnaTextareaWidget,
    TnaTextInputWidget,
)
from tna_frontend_jinja.wtforms import validators as tna_frontend_validators
from wtforms import (
    RadioField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.fields.choices import SelectChoice
from wtforms.validators import InputRequired, Length, Optional

from app.constants import FIELD_LENGTH_LIMITS
from app.lib.content import get_field_content, load_content


class ServicePersonDetails(FlaskForm):
    content = load_content()

    forenames = StringField(
        get_field_content(content, "forenames", "label"),
        widget=TnaTextInputWidget(),
        validators=[
            InputRequired(
                message=get_field_content(content, "forenames", "messages")["required"]
            ),
            Length(
                max=FIELD_LENGTH_LIMITS["l"],
                message=get_field_content(content, "forenames", "messages")["too_long"],
            ),
        ],
    )

    last_name = StringField(
        get_field_content(content, "last_name", "label"),
        widget=TnaTextInputWidget(),
        validators=[
            InputRequired(
                message=get_field_content(content, "last_name", "messages")["required"]
            ),
            Length(
                max=FIELD_LENGTH_LIMITS["l"],
                message=get_field_content(content, "last_name", "messages")["too_long"],
            ),
        ],
    )

    other_last_names = StringField(
        get_field_content(content, "other_last_names", "label"),
        widget=TnaTextInputWidget(),
        validators=[
            Length(
                max=FIELD_LENGTH_LIMITS["l"],
                message=get_field_content(content, "other_last_names", "messages")[
                    "too_long"
                ],
            ),
        ],
    )

    place_of_birth = StringField(
        get_field_content(content, "place_of_birth", "label"),
        widget=TnaTextInputWidget(),
        validators=[
            Length(
                max=FIELD_LENGTH_LIMITS["l"],
                message=get_field_content(content, "place_of_birth", "messages")[
                    "too_long"
                ],
            ),
        ],
    )

    date_of_death = TnaDateField(
        get_field_content(content, "date_of_death", "label"),
        description=get_field_content(content, "date_of_death", "description"),
        validators=[
            Optional(),
            tna_frontend_validators.PastDate(
                message=get_field_content(content, "date_of_death", "messages")[
                    "past_date"
                ],
                include_now=True,
            ),
        ],
    )

    died_in_service = RadioField(
        get_field_content(content, "died_in_service", "label"),
        choices=[
            SelectChoice("yes", "Yes"),
            SelectChoice("no", "No"),
            SelectChoice("dont_know", "I do not know"),
        ],
        validators=[],
        widget=TnaRadiosWidget(),
        validate_choice=False,
    )

    service_number = StringField(
        get_field_content(content, "service_number", "label"),
        widget=TnaTextInputWidget(),
        validators=[
            Length(
                max=FIELD_LENGTH_LIMITS["m"],
                message=get_field_content(content, "service_number", "messages")[
                    "too_long"
                ],
            ),
        ],
    )

    regiment = TextAreaField(
        get_field_content(content, "regiment", "label"),
        widget=TnaTextInputWidget(),
        validators=[
            Length(
                max=FIELD_LENGTH_LIMITS["regiment_limit"],
                message=get_field_content(content, "regiment", "messages")["too_long"],
            ),
        ],
    )

    additional_information = TextAreaField(
        get_field_content(content, "additional_information", "label"),
        description=get_field_content(content, "additional_information", "description"),
        validators=[
            Length(
                max=FIELD_LENGTH_LIMITS["dynamics_limit"],
                message=get_field_content(
                    content, "additional_information", "messages"
                )["too_long"],
            ),
        ],
        widget=TnaTextareaWidget(),
    )

    submit = SubmitField("Continue", widget=TnaSubmitWidget())
