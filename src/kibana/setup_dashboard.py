"""Build and import Kibana saved objects for the Olist BI dashboard.

The script generates a real NDJSON export in kibana/exports/ and can import it
through the Kibana Saved Objects API. It never claims that a dashboard exists
until the import request succeeds.
"""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path
from typing import Any

import requests

from src.config.settings import settings
from src.utils.helpers import ensure_parent_dir
from src.utils.logger import get_logger

logger = get_logger(__name__)

DATA_VIEW_ID = "ecommerce-orders-data-view"
DASHBOARD_ID = "ecommerce-business-analytics"
SEARCH_SOURCE = json.dumps(
    {
        "query": {"language": "kuery", "query": ""},
        "filter": [],
        "indexRefName": "kibanaSavedObjectMeta.searchSourceJSON.index",
    }
)
DASHBOARD_SEARCH_SOURCE = json.dumps(
    {"query": {"query": "", "language": "kuery"}, "filter": []}
)


def _search_source(query: str = "") -> str:
    """Return a Kibana searchSourceJSON string with a data view reference."""
    return json.dumps(
        {
            "query": {"language": "kuery", "query": query},
            "filter": [],
            "indexRefName": "kibanaSavedObjectMeta.searchSourceJSON.index",
        }
    )


def _references() -> list[dict[str, str]]:
    """Reference the data view from a saved object."""
    return [{"name": "kibanaSavedObjectMeta.searchSourceJSON.index", "type": "index-pattern", "id": DATA_VIEW_ID}]


def data_view() -> dict[str, Any]:
    """Create the data view saved object."""
    return {
        "id": DATA_VIEW_ID,
        "type": "index-pattern",
        "attributes": {
            "title": settings.elasticsearch_index,
            "timeFieldName": "order_purchase_timestamp",
            "fieldFormats": "{}",
            "sourceFilters": "[]",
            "typeMeta": "{}",
            "runtimeFieldMap": "{}",
        },
        "references": [],
    }


def saved_search(object_id: str, title: str, query: str) -> dict[str, Any]:
    """Create a saved search saved object."""
    return {
        "id": object_id,
        "type": "search",
        "attributes": {
            "title": title,
            "description": f"Recherche sauvegardée : {title}",
            "kibanaSavedObjectMeta": {"searchSourceJSON": _search_source(query)},
        },
        "references": _references(),
    }


def _uid() -> str:
    """Return a UUID required by TSVB series and metric identifiers."""
    return str(uuid.uuid4())


def visualization(
    object_id: str,
    title: str,
    *,
    chart_type: str = "line",
    metric_type: str = "count",
    field: str | None = None,
    group_field: str | None = None,
    timeseries: bool = False,
    interval: str = "1M",
    extra_params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a TSVB visualization saved object.

    The parameter structure mirrors what the Kibana 8.13 TSVB editor generates:
    UUID identifiers, an ``index_pattern`` reference and an explicit time field.
    Without them the embeddable stays in the loading state forever.
    """
    metric: dict[str, Any] = {"id": _uid(), "type": metric_type, "label": title}
    if field:
        metric["field"] = field

    series_type = "metric" if chart_type == "metric" else chart_type
    if series_type not in {"metric", "line", "bar"}:
        series_type = "bar" if group_field else "line"
    series: dict[str, Any] = {
        "id": _uid(),
        "type": series_type,
        "mode": "series",
        "label": title,
        "data_label": "",
        "split_mode": "terms" if group_field else "everything",
        "metrics": [metric],
        "segments": [],
        "time_range_mode": "entire_time_range",
        "axis_position": "right",
        "chart_type": series_type,
        "color": "#68BC00",
        "fill": 0.5,
        "formatter": "default",
        "line_width": 1,
        "override_index_pattern": 0,
        "palette": {"name": "default", "type": "palette"},
        "point_size": 1,
        "separate_axis": 0,
        "series_drop_last_bucket": 0,
        "stacked": "none",
    }
    if group_field:
        # TSVB uses flat ``terms_*`` fields on the series to build the
        # Elasticsearch terms aggregation. The nested ``segments`` array is
        # kept for UI compatibility, but it is not what the backend reads.
        series["terms_field"] = group_field
        series["terms_size"] = 10
        series["terms_order_by"] = "_count"
        series["terms_direction"] = "desc"
        series["segments"] = [
            {
                "id": _uid(),
                "type": "terms",
                "field": group_field,
                "size": 10,
                "order": {"_count": "desc"},
                "label": group_field,
            }
        ]

    panel_type = (
        "metric"
        if chart_type == "metric"
        else "top_n"
        if group_field and not timeseries
        else "timeseries"
    )
    params: dict[str, Any] = {
        "type": panel_type,
        "id": _uid(),
        "index_pattern": {"id": DATA_VIEW_ID},
        "index_patterns": [DATA_VIEW_ID],
        "use_kibana_indexes": False,
        "time_field": "order_purchase_timestamp",
        "date_field": "order_purchase_timestamp",
        "interval": interval,
        "axis_formatter": "number",
        "axis_position": "left",
        "axis_scale": "normal",
        "show_grid": True,
        "show_legend": True,
        "max_lines_legend": 1,
        "tooltip_mode": "show_all",
        "truncate_legend": 1,
        "drop_last_bucket": 0,
        # TSVB only honours "Entire time range" when the flag is set both on
        # the panel and on the series. Without the panel-level flag Kibana
        # falls back to "Last value" and displays 0 for a historical dataset.
        "time_range_mode": "entire_time_range",
        "timeseries": timeseries,
        "series": [series],
    }
    if extra_params:
        params.update(extra_params)

    vis_state = {
        "title": title,
        "type": "metrics",
        "aggs": [],
        "params": params,
        "query": {"query": "", "language": "kuery"},
        "filters": [],
    }
    return {
        "id": object_id,
        "type": "visualization",
        "attributes": {
            "title": title,
            "description": f"Visualisation BI : {title}",
            "visState": json.dumps(vis_state),
            "uiStateJSON": "{}",
            "version": 1,
            "kibanaSavedObjectMeta": {"searchSourceJSON": SEARCH_SOURCE},
        },
        "references": _references(),
    }


def legacy_visualization(
    object_id: str,
    title: str,
    *,
    vis_type: str,
    segment_field: str,
    metric_type: str = "count",
    field: str | None = None,
    size: int = 10,
) -> dict[str, Any]:
    """Create a legacy Kibana visualization (pie or table).

    TSVB supports only metric/line/bar charts. Pie and table are legacy
    visualizations and are required to cover five distinct chart types.
    """
    metric_params: dict[str, Any] = {}
    if field:
        metric_params["field"] = field
    aggs: list[dict[str, Any]] = [
        {"id": "1", "enabled": True, "type": metric_type, "schema": "metric", "params": metric_params},
        {
            "id": "2",
            "enabled": True,
            "type": "terms",
            "schema": "segment" if vis_type == "pie" else "bucket",
            "params": {
                "field": segment_field,
                "size": size,
                "order": "desc",
                "orderBy": "1",
            },
        },
    ]
    if vis_type == "pie":
        params: dict[str, Any] = {
            "type": "pie",
            "addTooltip": True,
            "addLegend": True,
            "legendPosition": "right",
            "isDonut": True,
            "labels": {"show": True, "values": True, "percent": True},
        }
    else:
        params = {
            "perPage": 10,
            "showPartialRows": False,
            "showMetricsAtAllLevels": False,
            "showTotal": False,
            "totalFunc": "sum",
            "percentageCol": "",
        }
    vis_state = {
        "title": title,
        "type": vis_type,
        "aggs": aggs,
        "params": params,
        "query": {"query": "", "language": "kuery"},
    }
    return {
        "id": object_id,
        "type": "visualization",
        "attributes": {
            "title": title,
            "description": f"Visualisation BI : {title}",
            "visState": json.dumps(vis_state),
            "uiStateJSON": "{}",
            "version": 1,
            "kibanaSavedObjectMeta": {"searchSourceJSON": SEARCH_SOURCE},
        },
        "references": _references(),
    }


def visualizations() -> list[dict[str, Any]]:
    """Return the business intelligence visualizations (five chart types)."""
    return [
        visualization("vis-total-revenue", "Total Revenue", chart_type="metric", metric_type="sum", field="total_order_value"),
        visualization("vis-total-orders", "Total Orders", chart_type="metric", metric_type="count"),
        visualization("vis-avg-order-value", "Average Order Value", chart_type="metric", metric_type="avg", field="total_order_value"),
        visualization("vis-revenue-evolution", "Revenue Evolution Over Time", chart_type="line", metric_type="sum", field="total_order_value", timeseries=True),
        visualization("vis-orders-status", "Orders by Status", chart_type="bar", group_field="order_status"),
        visualization("vis-revenue-category", "Revenue by Product Category", chart_type="bar", metric_type="sum", field="total_order_value", group_field="product_categories"),
        visualization("vis-orders-state", "Orders by Brazilian State", chart_type="bar", group_field="customer_location.state"),
        visualization("vis-payment-methods", "Payment Method Distribution", chart_type="bar", group_field="payment_methods"),
        visualization("vis-delivery-delay", "Delivery Delay Analysis", chart_type="bar", group_field="has_delivery_delay"),
        visualization("vis-review-scores", "Customer Review Score Distribution", chart_type="bar", group_field="review_score"),
        visualization("vis-top-products", "Top 10 Products", chart_type="bar", group_field="product_ids"),
        visualization("vis-monthly-orders", "Monthly Order Trends", chart_type="line", group_field=None, timeseries=True, interval="1M"),
        legacy_visualization(
            "vis-status-donut",
            "Orders by Status (Donut)",
            vis_type="pie",
            segment_field="order_status",
            size=5,
        ),
        legacy_visualization(
            "vis-category-table",
            "Revenue by Category (Table)",
            vis_type="table",
            segment_field="product_categories",
            metric_type="sum",
            field="total_order_value",
            size=10,
        ),
    ]


def dashboard(vis_ids: list[str]) -> dict[str, Any]:
    """Create the main dashboard referencing all visualizations."""
    panels = []
    references = []
    positions = [
        (0, 0, 4, 3), (4, 0, 4, 3), (8, 0, 4, 3),
        (0, 3, 12, 6),
        (0, 9, 6, 6), (6, 9, 6, 6),
        (0, 15, 6, 6), (6, 15, 6, 6),
        (0, 21, 6, 6), (6, 21, 6, 6),
        (0, 27, 6, 6), (6, 27, 6, 6),
        (0, 33, 6, 6), (6, 33, 6, 6),
    ]
    for index, (vis_id, (x, y, w, h)) in enumerate(zip(vis_ids, positions), start=1):
        # Kibana 8.x stores panel references as "<panelIndex>:panel_<panelIndex>".
        panel_index = _uid()
        ref_name = f"{panel_index}:panel_{panel_index}"
        panels.append(
            {
                "type": "visualization",
                "gridData": {"x": x, "y": y, "w": w, "h": h, "i": panel_index},
                "panelIndex": panel_index,
                "panelRefName": f"panel_{panel_index}",
                "embeddableConfig": {"enhancements": {}},
            }
        )
        references.append({"name": ref_name, "type": "visualization", "id": vis_id})

    return {
        "id": DASHBOARD_ID,
        "type": "dashboard",
        "attributes": {
            "title": "E-COMMERCE BUSINESS ANALYTICS",
            "description": "Dashboard BI e-commerce Olist : revenus, commandes, paiements, livraison et avis.",
            "panelsJSON": json.dumps(panels),
            "optionsJSON": json.dumps(
                {
                    "hidePanelTitles": False,
                    "useMargins": True,
                    "syncColors": False,
                    "syncCursor": True,
                    "syncTooltips": False,
                }
            ),
            "timeRestore": True,
            "timeFrom": "2016-01-01T00:00:00.000Z",
            "timeTo": "2020-12-31T23:59:59.999Z",
            "version": 1,
            "kibanaSavedObjectMeta": {"searchSourceJSON": DASHBOARD_SEARCH_SOURCE},
        },
        "references": references,
    }


def build_saved_objects() -> list[dict[str, Any]]:
    """Build every saved object needed by the dashboard."""
    searches = [
        saved_search("search-all-orders", "All Orders", ""),
        saved_search("search-delayed-orders", "Delayed Deliveries", "has_delivery_delay: true"),
        saved_search("search-low-scores", "Low Review Scores", "review_score <= 2"),
    ]
    vis_objects = visualizations()
    objects = [data_view(), *searches, *vis_objects, dashboard([item["id"] for item in vis_objects])]
    # Declare a migration version matching the stack: otherwise Kibana runs its
    # legacy reference migration, renames the panel references to ``0:panel_0``
    # and the panels stay stuck in the loading state.
    migration_versions = {
        "dashboard": "8.9.0",
        "visualization": "8.5.0",
        "search": "10.2.0",
        "index-pattern": "7.11.0",
    }
    for item in objects:
        item["migrationVersion"] = {item["type"]: migration_versions[item["type"]]}
        item.setdefault("version", "WzEsMF0=")
    return objects


def export_ndjson(path: Path | None = None) -> Path:
    """Write the saved objects as a Kibana-importable NDJSON file."""
    target = path or settings.project_root / "kibana" / "exports" / "ecommerce_dashboard.ndjson"
    ensure_parent_dir(target)
    objects = build_saved_objects()
    target.write_text(
        "\n".join(json.dumps(obj, ensure_ascii=False) for obj in objects) + "\n",
        encoding="utf-8",
    )
    logger.info("Export Kibana écrit : %s (%d objets)", target, len(objects))
    return target


def import_ndjson(path: Path | None = None, overwrite: bool = True) -> dict[str, Any]:
    """Import the generated NDJSON through the Kibana Saved Objects API."""
    target = path or settings.project_root / "kibana" / "exports" / "ecommerce_dashboard.ndjson"
    if not target.is_file():
        export_ndjson(target)
    url = f"{settings.kibana_url}/api/saved_objects/_import"
    params = {"overwrite": "true"} if overwrite else {}
    with target.open("rb") as stream:
        response = requests.post(
            url,
            params=params,
            files={"file": (target.name, stream, "application/ndjson")},
            headers={"kbn-xsrf": "true"},
            timeout=120,
        )
    response.raise_for_status()
    result = response.json()
    logger.info("Import Kibana : %s", result)
    return result


def verify_dashboard() -> dict[str, Any]:
    """Fetch the imported dashboard from Kibana and return its metadata."""
    url = f"{settings.kibana_url}/api/saved_objects/dashboard/{DASHBOARD_ID}"
    response = requests.get(url, headers={"kbn-xsrf": "true"}, timeout=60)
    response.raise_for_status()
    payload = response.json()
    return {
        "id": payload.get("id"),
        "title": payload.get("attributes", {}).get("title"),
        "panels": len(json.loads(payload.get("attributes", {}).get("panelsJSON", "[]"))),
    }


def main() -> None:
    """CLI entry point: python -m src.kibana.setup_dashboard."""
    parser = argparse.ArgumentParser(description="Exporter ou importer le dashboard Kibana")
    parser.add_argument("--export-only", action="store_true", help="Générer le NDJSON sans contacter Kibana")
    parser.add_argument("--import", dest="do_import", action="store_true", help="Importer le NDJSON dans Kibana")
    parser.add_argument("--verify", action="store_true", help="Vérifier le dashboard importé")
    args = parser.parse_args()

    path = export_ndjson()
    print(f"Export NDJSON : {path}")
    if args.export_only:
        return
    if args.do_import:
        print("Import :", import_ndjson(path))
    if args.verify or args.do_import:
        try:
            print("Vérification :", verify_dashboard())
        except Exception as exc:
            logger.error("Vérification Kibana impossible : %s", exc)
            raise SystemExit(f"Vérification Kibana impossible : {exc}") from exc


if __name__ == "__main__":
    main()
