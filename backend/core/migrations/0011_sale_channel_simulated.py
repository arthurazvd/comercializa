from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0010_product_description')]
    operations = [
        migrations.AddField(model_name='sale', name='channel', field=models.CharField(max_length=12, choices=[('unspecified', 'Não informado'), ('varejo', 'Varejo'), ('atacado', 'Atacado')], default='unspecified')),
        migrations.AddField(model_name='sale', name='is_simulated', field=models.BooleanField(default=False)),
    ]
