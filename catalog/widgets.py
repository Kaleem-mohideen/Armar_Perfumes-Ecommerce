from django import forms


class IconPickerWidget(forms.RadioSelect):
    """Visual grid of the illustrated note icons for the admin."""

    template_name = "catalog/widgets/icon_picker.html"


class ColorInput(forms.TextInput):
    input_type = "color"
