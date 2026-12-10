from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('core', '0011_sale_channel_simulated')]
    operations = [migrations.CreateModel(name='HistoricalImport', fields=[
        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
        ('batch_id', models.CharField(max_length=80, unique=True)),
        ('sha256', models.CharField(max_length=64, unique=True)),
        ('origin', models.CharField(max_length=12, choices=[('simulated','Sintético'),('recorded','Registrado')])),
        ('created_at', models.DateTimeField(auto_now_add=True)),
    ])]
