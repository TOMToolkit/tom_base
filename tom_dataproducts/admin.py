from django import forms
from django.contrib import admin

from tom_dataproducts.models import (
    AstrometryReducedDatum,
    DataProduct,
    DataProductGroup,
    PhotometryReducedDatum,
    ReducedDatum,
    SpectroscopyReducedDatum,
)


class MsDateTimeInput(forms.DateTimeInput):
    supports_microseconds = True


class ReducedDatumAdminForm(forms.ModelForm):
    timestamp = forms.DateTimeField(
        widget=MsDateTimeInput(format="%Y-%m-%d %H:%M:%S.%f")
    )


class ReducedDatumAdmin(admin.ModelAdmin):
    list_display = ("id", "target", "timestamp", "source_name", "telescope", "instrument", "reduction_version")
    search_fields = ("target__name", "source_name")
    form = ReducedDatumAdminForm


admin.site.register(DataProduct)
admin.site.register(DataProductGroup)
admin.site.register(ReducedDatum, ReducedDatumAdmin)
admin.site.register(PhotometryReducedDatum, ReducedDatumAdmin)
admin.site.register(SpectroscopyReducedDatum, ReducedDatumAdmin)
admin.site.register(AstrometryReducedDatum, ReducedDatumAdmin)
