"""Applied-filter rows for the CSV export detail page."""

from django.http import QueryDict

from coda.apps.contracts.models import Contract
from coda.apps.exports.services.fundingrequest_csv.filters import FILTER_DISPLAY_ORDER
from coda.apps.fundingrequests.filters import concept_names, names_by_pk
from coda.apps.fundingrequests.forms import FundingRequestListFilterForm
from coda.apps.fundingrequests.models import FundingOrganization, Label
from coda.apps.institutions.models import Institution
from coda.apps.invoices.models import FundingSource
from coda.apps.journals.models import Journal
from coda.apps.publishers.models import Publisher

_FILTER_ROW_LABELS: dict[str, str] = {
    "start_date": "Start Date",
    "end_date": "End Date",
    "decimal_separator": "Money decimal separator (Excel)",
    "publication_type_concept": "Publication type concept",
}
_FILTER_ROW_ORDER: dict[str, int] = {key: index for index, key in enumerate(FILTER_DISPLAY_ORDER)}


def _filter_row_label(key: str) -> str:
    """Use the filter form's title when the form has one."""
    if key in _FILTER_ROW_LABELS:
        return _FILTER_ROW_LABELS[key]
    field = FundingRequestListFilterForm.base_fields.get(key)
    if field is not None and field.label:
        return str(field.label)
    return key.replace("_", " ").capitalize()


def applied_filter_rows(filters: QueryDict) -> list[tuple[str, str]]:
    """Return one titled key/value row for each stored filter."""
    label_names = names_by_pk(Label, filters.getlist("labels") + filters.getlist("exclude_labels"))
    contract_names = names_by_pk(Contract, filters.getlist("contract_name"))
    concept_labels = concept_names(
        filters.getlist("subject_area") + filters.getlist("publication_type_concept")
    )
    value_names = {
        "labels": label_names,
        "exclude_labels": label_names,
        "contract_name": contract_names,
        "subject_area": concept_labels,
        "publication_type_concept": concept_labels,
        "institution": names_by_pk(Institution, filters.getlist("institution")),
        "journal": names_by_pk(Journal, filters.getlist("journal")),
        "publisher": names_by_pk(Publisher, filters.getlist("publisher")),
        "funder": names_by_pk(FundingOrganization, filters.getlist("funder")),
        "funding_source": names_by_pk(FundingSource, filters.getlist("funding_source")),
    }
    ordered_items = sorted(
        filters.lists(),
        key=lambda item: (
            _FILTER_ROW_ORDER.get(item[0], len(_FILTER_ROW_ORDER)),
            item[0],
        ),
    )
    rows: list[tuple[str, str]] = []
    for key, values in ordered_items:
        if names := value_names.get(key):
            values = [names.get(value, value) for value in values]
        rows.append((_filter_row_label(key), ", ".join(values)))
    return rows
