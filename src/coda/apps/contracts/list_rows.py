"""Display rows for the contract list cards."""

import datetime
from collections.abc import Iterable

from django.db.models import Count
from django.urls import reverse

from coda.apps.contracts.models import Contract as ContractModel
from coda.apps.row_cards import RowCard, row_property
from coda.domain.contract import Contract

LIST_ROW_TEMPLATE = "contracts/partials/list_row.html"


def build_rows(entities: Iterable[Contract]) -> list[RowCard]:
    entities = list(entities)
    ids = [int(entity.id) for entity in entities if entity.id is not None]
    models = {
        contract.pk: contract
        for contract in ContractModel.objects.filter(pk__in=ids)
        .annotate(
            publisher_count=Count("publishers", distinct=True),
            journal_count=Count("journals", distinct=True),
        )
        .prefetch_related("links__type")
    }

    rows: list[RowCard] = []
    for entity in entities:
        model = models.get(int(entity.id)) if entity.id is not None else None
        period = entity.period
        start = None if period.start == datetime.date.min else period.start
        end = None if period.end == datetime.date.max else period.end
        links = (
            sorted(model.links.all(), key=lambda link: (link.type.name, link.value))
            if model is not None
            else []
        )
        publisher_count = int(getattr(model, "publisher_count", 0))
        journal_count = int(getattr(model, "journal_count", 0))

        rows.append(
            RowCard(
                entity=entity,
                title=entity.name,
                url=reverse("contracts:detail", kwargs={"pk": entity.id}),
                badges_template=f"{LIST_ROW_TEMPLATE}#badges",
                actions_template=f"{LIST_ROW_TEMPLATE}#actions",
                properties=(
                    row_property("Period", _period_label(start, end)),
                    row_property(
                        "Billing",
                        "Consolidated" if entity.uses_consolidated_billing() else "Individual",
                    ),
                    row_property(
                        "Scope", f"{publisher_count} publishers · {journal_count} journals"
                    ),
                ),
                identifiers=links,
                identifiers_title="Identifiers",
            )
        )

    return rows


def _date_label(value: datetime.date | None) -> str:
    return value.strftime("%b %Y") if value else ""


def _period_label(start: datetime.date | None, end: datetime.date | None) -> str:
    if start is None and end is None:
        return "Unbounded"
    if start is None:
        return f"Until {_date_label(end)}"
    if end is None:
        return f"From {_date_label(start)}"
    return f"{_date_label(start)} – {_date_label(end)}"
