from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0004_member_dan_stamp'),
    ]

    operations = [
        migrations.AddField(
            model_name='saleitem',
            name='cost',
            field=models.BigIntegerField(null=True),
        ),
    ]
