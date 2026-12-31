from flask_wtf import FlaskForm
from tna_frontend_jinja.wtforms import TnaRadiosWidget, TnaSubmitWidget
from wtforms import HiddenField, RadioField, SubmitField
from wtforms.fields.choices import SelectChoice
from wtforms.validators import InputRequired

from app.lib.content import get_field_content, load_content


class WereTheyACommissionedOfficer(FlaskForm):
    content = load_content()

    service_branch = HiddenField("Service Branch")

    were_they_a_commissioned_officer = RadioField(
        get_field_content(content, "were_they_a_commissioned_officer", "legend"),
        choices=[
            SelectChoice("yes", "Yes"),
            SelectChoice("no", "No"),
            SelectChoice("unknown", "I do not know"),
        ],
        validators=[
            InputRequired(
                message=get_field_content(
                    content, "were_they_a_commissioned_officer", "messages"
                )["required"]
            )
        ],
        widget=TnaRadiosWidget(),
    )

    submit = SubmitField("Continue", widget=TnaSubmitWidget())
