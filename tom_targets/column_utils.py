from django.conf import settings
from django.contrib.auth import get_user_model
from guardian.conf import settings as guardian_settings

from tom_targets.base_models import GLOBAL_TARGET_FIELDS, NON_SIDEREAL_FIELDS, SIDEREAL_FIELDS
from tom_targets.models import Target

# SPECIAL_COLUMNS are not part of the target model but have to be appended to the list of target
# columns when generating column options
SPECIAL_COLUMNS = ('observations', 'saved_data')
EXCLUDED_COLUMNS = {'id', 'permissions', 'type'}
SIDEREAL_DEFAULT_COLUMNS = ["name", "observations", "saved_data", "ra", "dec"]
NONSIDEREAL_DEFAULT_COLUMNS = [
    "name", "observations", "saved_data", "eccentricity", "semimajor_axis", "inclination"
]
TARGET_TYPE_FIELDS = {
    Target.SIDEREAL: SIDEREAL_FIELDS,
    Target.NON_SIDEREAL: NON_SIDEREAL_FIELDS,
}


def get_target_preferences(user=None):
    if user and user.is_authenticated:
        return getattr(user, 'preferences', None)

    anonymous_user = get_user_model().objects.filter(
        username=guardian_settings.ANONYMOUS_USER_NAME
    ).first()
    return getattr(anonymous_user, 'preferences', None)


def target_columns(target_type=None):
    fields = [
        field.name for field in Target._meta.fields
        if field.name not in EXCLUDED_COLUMNS
    ]
    if target_type is None:
        return fields

    allowed_fields = set(TARGET_TYPE_FIELDS.get(target_type, GLOBAL_TARGET_FIELDS))
    return [field for field in fields if field in allowed_fields]


def default_target_columns(target_type=None):
    """Return the default columns for a target type.

    The legacy ``TARGET_LIST_COLUMNS`` setting is still supported for compatibility.
    """
    target_type = target_type or getattr(settings, 'TARGET_TYPE', 'SIDEREAL')

    if hasattr(settings, 'TARGET_LIST_COLUMNS'):
        return settings.TARGET_LIST_COLUMNS

    if target_type == Target.NON_SIDEREAL:
        return getattr(settings, 'NONSIDEREAL_DEFAULT_COLUMNS', NONSIDEREAL_DEFAULT_COLUMNS)
    return getattr(settings, 'SIDEREAL_DEFAULT_COLUMNS', SIDEREAL_DEFAULT_COLUMNS)


def get_target_list_columns(user=None, target_type=None):
    target_type = target_type or getattr(settings, 'TARGET_TYPE', 'SIDEREAL')
    preferences = get_target_preferences(user)
    stored_columns = preferences.target_list_columns if preferences else None

    if stored_columns:
        columns = stored_columns.get(target_type, default_target_columns(target_type))
    else:
        columns = default_target_columns(target_type)

    valid_columns = set(target_columns(target_type)) | set(SPECIAL_COLUMNS)
    columns = [column for column in columns if column in valid_columns]
    return ['name', *[column for column in columns if column != 'name']]


def target_column_options(target_type=None):
    """Return a list of available target column options, including special columns.

    Used to populate the target column selection options in the target list view.
    """
    fields = {field.name: field.verbose_name for field in Target._meta.fields}
    available_columns = [*target_columns(target_type), *SPECIAL_COLUMNS]
    return [
        (column, fields.get(column, column.replace('_', ' ').title()))
        for column in available_columns
        if column != 'name'
    ]


def split_column_options(options):
    """Split options into two ordered columns, filling the first column first."""
    midpoint = (len(options) + 1) // 2
    return [options[:midpoint], options[midpoint:]]


def target_column_option_columns(target_type=None):
    """Return target column options arranged for top-to-bottom, two-column display."""
    return split_column_options(target_column_options(target_type))
