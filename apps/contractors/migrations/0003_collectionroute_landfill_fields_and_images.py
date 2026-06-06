import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('geography', '0001_initial'),
        ('waste_data', '0001_initial'),
        ('contractors', '0002_contractor_approval_status_contractor_review_notes_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='collectionroute',
            name='disposal_site',
            field=models.ForeignKey(
                blank=True,
                help_text='Landfill or disposal destination for this route',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='collection_routes',
                to='geography.disposalsite',
            ),
        ),
        migrations.AddField(
            model_name='collectionroute',
            name='estimated_tonnes_collected',
            field=models.DecimalField(
                blank=True,
                decimal_places=3,
                help_text='Estimated tonnes collected per run on this route',
                max_digits=12,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name='collectionroute',
            name='waste_type',
            field=models.ForeignKey(
                blank=True,
                help_text='Primary waste type collected on this route',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='collection_routes',
                to='waste_data.wastetype',
            ),
        ),
        migrations.AlterField(
            model_name='collectionroute',
            name='contractor',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='routes',
                to='contractors.contractor',
            ),
        ),
        migrations.CreateModel(
            name='CollectionRouteImage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('image', models.ImageField(upload_to='collection-routes/%Y/%m/')),
                ('caption', models.CharField(blank=True, max_length=255)),
                ('route', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='images', to='contractors.collectionroute')),
                ('uploaded_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
    ]
