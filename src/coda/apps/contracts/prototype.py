"""Throwaway data shaping for contract-list prototype D.

The list route renders full-row cards when ``?variant=D`` is present. This
module builds the display rows for that prototype; delete it with the
prototype template once the design is folded into the real list.
"""

import datetime
from collections.abc import Iterable
from typing import Any

from django.db.models import Count

from coda.apps.contracts.models import Contract as ContractModel
from coda.apps.prototype import PROTOTYPE_VARIANT
from coda.domain.contract import Contract

PROTOTYPE_LIST_TEMPLATE = "contracts/prototype/contract_list_d.html"


def build_prototype_context(entities: Iterable[Contract]) -> dict[str, Any]:
    return {
        "variant": PROTOTYPE_VARIANT,
        "variant_list_template": PROTOTYPE_LIST_TEMPLATE,
        "prototype_rows": _build_rows(list(entities)),
    }


def _build_rows(entities: list[Contract]) -> list[dict[str, Any]]:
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

    rows: list[dict[str, Any]] = []
    for entity in entities:
        model = models.get(int(entity.id)) if entity.id is not None else None
        if model is None:
            continue

        period = entity.period
        start = None if period.start == datetime.date.min else period.start
        end = None if period.end == datetime.date.max else period.end
        links = sorted(model.links.all(), key=lambda link: (link.type.name, link.value))

        rows.append(
            {
                "entity": entity,
                "period_label": _period_label(start, end),
                "billing_label": (
                    "Consolidated" if entity.uses_consolidated_billing() else "Individual"
                ),
                "publisher_count": int(getattr(model, "publisher_count", 0)),
                "journal_count": int(getattr(model, "journal_count", 0)),
                "links": links,
            }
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
