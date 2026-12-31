from flask_wtf import FlaskForm
from tna_frontend_jinja.wtforms import (
    TnaRadiosWidget,
    TnaSubmitWidget,
)
from wtforms import (
    RadioField,
    SubmitField,
)
from wtforms.fields.choices import SelectChoice
from wtforms.validators import InputRequired

from app.lib.content import get_field_content, load_content


class IsServicePersonAlive(FlaskForm):
    content = load_content()

    is_service_person_alive = RadioField(
        get_field_content(content, "is_service_person_alive", "legend"),
        choices=[
            SelectChoice("yes", "Yes"),
            SelectChoice("no", "No"),
            SelectChoice("unknown", "I do not know "),
        ],
        validators=[
            InputRequired(
                message=get_field_content(
                    content, "is_service_person_alive", "messages"
                )["required"]
            )
        ],
        widget=TnaRadiosWidget(),
    )

    submit = SubmitField("Continue", widget=TnaSubmitWidget())
