from pathlib import Path

from django import forms
from PIL import Image

from .models import Test


class CoverField(forms.ImageField):
    formats = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}

    def to_python(self, data):
        if not data:
            return None
        if data.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Размер обложки превышает 5 МБ.")
        upload = super().to_python(data)
        expected = self.formats.get(Path(upload.name).suffix.lower())
        if not expected or upload.image.format != expected:
            raise forms.ValidationError("Проверьте формат и расширение обложки.")
        if upload.image.width * upload.image.height > 16_000_000:
            raise forms.ValidationError("Обложка превышает 16 мегапикселей.")
        try:
            with Image.open(upload) as image:
                image.load()
        except (OSError, ValueError) as error:
            raise forms.ValidationError("Изображение повреждено.") from error
        finally:
            upload.seek(0)
        return upload


class QuizForm(forms.ModelForm):
    class Meta:
        model = Test
        fields = ("title", "description", "cover")
        field_classes = {"cover": CoverField}
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "cover": forms.ClearableFileInput(attrs={
                "class": "form-control", "accept": "image/jpeg,image/png,image/webp",
            }),
        }
