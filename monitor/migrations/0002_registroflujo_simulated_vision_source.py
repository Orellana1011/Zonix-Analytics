from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("monitor", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="registroflujo",
            name="origen",
            field=models.CharField(
                choices=[
                    ("MANUAL", "Registro Manual"),
                    ("VISION_ANONIMA", "Visión por movimiento (cámara; sin imágenes guardadas)"),
                    ("VISION_SIMULADA", "Visión simulada (sin cámara)"),
                ],
                default="MANUAL",
                max_length=20,
            ),
        ),
    ]
