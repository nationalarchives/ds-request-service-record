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

from app.constants import ServiceBranches
from app.lib.content import get_field_content, load_content


class ServiceBranch(FlaskForm):
    content = load_content()

    service_branch = RadioField(
        get_field_content(content, "service_branch", "legend"),
        choices=[
            SelectChoice(name, member.value)
            for name, member in ServiceBranches.__members__.items()
        ],
        validators=[
            InputRequired(
                message=get_field_content(content, "service_branch", "messages")[
                    "required"
                ]
            )
        ],
        widget=TnaRadiosWidget(),
    )

    submit = SubmitField("Continue", widget=TnaSubmitWidget())
