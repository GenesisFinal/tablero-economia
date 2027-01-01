#!/usr/bin/env python3
"""Audita la integridad estructural, consistencia e indicadores de frescura del tablero."""

from collections import Counter
from datetime import date, datetime, timedelta
import json
import math
import os
import sys

WORKSPACE = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(WORKSPACE, "master_dataset.json")
HTML_PATH = os.path.join(WORKSPACE, "index.html")

FRESHNESS_THRESHOLDS_DAYS = {
    "Diario": 10,
    "Mensual": 105,
    "Trimestral": 260,
    "Semestral": 270,
    "Anual": 420,
}

# Series publicadas con calendario anticipado oficial (ej. BCRA UVA)
FORWARD_PUBLISHED_MAX_DAYS = {
    "uva_val": 35,
}


def is_finite_number(val):
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val)


def audit_dataset_and_html():
    errors = []
    warnings = []
    today = datetime.now().date()
    current_ym = today.strftime("%Y-%m")

    if not os.path.exists(DATASET_PATH):
        return (["No se encontró master_dataset.json"], [], {}, [], {})

    try:
        with open(DATASET_PATH, "r", encoding="utf-8") as f:
            dataset = json.load(f)
    except Exception as exc:
        return ([f"master_dataset.json inválido: {exc}"], [], {}, [], {})

    required_top_keys = ("metadata", "categories", "historical_db", "sparklines_db")
    for key in required_top_keys:
        if key not in dataset:
            errors.append(f"Falta clave raíz obligatoria en master_dataset.json: {key}")
    if errors:
        return (errors, warnings, {}, [], {})

    metadata = dataset.get("metadata", {})
    categories = dataset.get("categories", [])
    historical_db = dataset.get("historical_db", {})
    sparklines_db = dataset.get("sparklines_db", {})

    total_categories_meta = metadata.get("total_categories")
    total_indicators_meta = metadata.get("total_indicators")
    if total_categories_meta != 12 or len(categories) != 12:
        errors.append(
            f"Cantidad de categorías inesperada: metadata={total_categories_meta}, actual={len(categories)} (esperado 12)"
        )
    if not isinstance(total_indicators_meta, int) or total_indicators_meta < 160:
        errors.append(
            f"metadata['total_indicators'] inválido: {total_indicators_meta} (esperado >= 160)"
        )

    card_count = 0
    ym_distribution = Counter()
    category_summaries = []

    for cat in categories:
        cat_name = cat.get("name", cat.get("id", "<sin nombre>"))
        cards = cat.get("cards", [])
        cat_dates = []
        cat_warnings = 0

        for card in cards:
            card_count += 1
            key = card.get("key")
            if not key:
                errors.append(f"Tarjeta sin 'key' en categoría {cat_name}")
                continue

            if key not in historical_db:
                errors.append(f"Indicador '{key}' ausente en historical_db")
            if key not in sparklines_db:
                errors.append(f"Indicador '{key}' ausente en sparklines_db")

            val = card.get("value")
            if not is_finite_number(val):
                errors.append(f"Indicador '{key}' tiene 'value' inválido: {val!r}")

            disp = str(card.get("display_value", ""))
            for bad_tok in ("NaN", "None", "undefined"):
                if bad_tok in disp:
                    errors.append(f"Indicador '{key}' contiene '{bad_tok}' en display_value: {disp!r}")

            hist = historical_db.get(key)
            if not isinstance(hist, dict):
                errors.append(f"historical_db['{key}'] no es un diccionario válido")
                continue

            dates = hist.get("dates")
            prices = hist.get("prices")
            if not isinstance(dates, list) or not isinstance(prices, list) or not dates:
                errors.append(f"historical_db['{key}'] tiene 'dates'/'prices' vacíos o inválidos")
                continue

            if len(dates) != len(prices):
                errors.append(
                    f"historical_db['{key}'] longitudes distintas: dates={len(dates)} vs prices={len(prices)}"
                )

            for i in range(len(dates) - 1):
                if not (isinstance(dates[i], str) and isinstance(dates[i + 1], str) and dates[i] < dates[i + 1]):
                    errors.append(
                        f"historical_db['{key}'] fechas no ordenadas o duplicadas cerca de {dates[i]!r} -> {dates[i+1]!r}"
                    )
                    break

            for idx, p in enumerate(prices):
                if not is_finite_number(p):
                    errors.append(f"historical_db['{key}'] precio no finito en índice {idx}: {p!r}")
                    break

            if card.get("value") != prices[-1]:
                errors.append(
                    f"Indicador '{key}' card.value={card.get('value')!r} difiere de historical_db último precio={prices[-1]!r}"
                )

            card_spark = card.get("sparkline") or []
            if card_spark and card_spark[-1] != prices[-1]:
                errors.append(
                    f"Indicador '{key}' card.sparkline[-1]={card_spark[-1]!r} difiere de historical_db último precio={prices[-1]!r}"
                )

            unit_type = card.get("unit_type")
            max_abs_p = max(abs(p) for p in prices)
            if unit_type == "currency_ars_billions" and max_abs_p >= 100_000:
                errors.append(
                    f"Indicador '{key}' (currency_ars_billions) contiene valores sin escalar (max_abs={max_abs_p:,.2f})"
                )
            if unit_type == "currency_usd_millions" and max_abs_p >= 10_000_000:
                errors.append(
                    f"Indicador '{key}' (currency_usd_millions) contiene valores sin escalar (max_abs={max_abs_p:,.2f})"
                )

            freq = card.get("freq", "Mensual")
            if freq != "Diario":
                recent_yms = [d[:7] for d in dates if d >= "2016-01"]
                if len(recent_yms) != len(set(recent_yms)):
                    errors.append(
                        f"Indicador '{key}' ({freq}) tiene meses YYYY-MM duplicados desde 2016-01"
                    )

            latest_raw = card.get("latest_date_raw")
            if latest_raw != dates[-1]:
                errors.append(
                    f"Indicador '{key}' latest_date_raw={latest_raw!r} difiere de historical_db última fecha={dates[-1]!r}"
                )

            if not isinstance(latest_raw, str) or len(latest_raw) < 7:
                errors.append(f"Indicador '{key}' latest_date_raw inválido: {latest_raw!r}")
                continue

            ym = latest_raw[:7]
            ym_distribution[ym] += 1
            cat_dates.append(latest_raw)

            try:
                latest_dt = date.fromisoformat(latest_raw)
                if key in FORWARD_PUBLISHED_MAX_DAYS:
                    max_future_dt = today + timedelta(days=FORWARD_PUBLISHED_MAX_DAYS[key])
                    if latest_dt > max_future_dt:
                        errors.append(
                            f"Indicador '{key}' excede ventana futura oficial ({max_future_dt.isoformat()}): {latest_raw}"
                        )
                elif ym > current_ym:
                    errors.append(
                        f"Indicador '{key}' tiene fecha futura más allá del mes actual ({current_ym}): {latest_raw}"
                    )

                age_days = (today - latest_dt).days
                freq = card.get("freq", "Mensual")
                threshold = FRESHNESS_THRESHOLDS_DAYS.get(freq, 120)
                if age_days > threshold:
                    cat_warnings += 1
                    warnings.append({
                        "key": key,
                        "name": card.get("name", key),
                        "category": cat_name,
                        "freq": freq,
                        "latest_date_raw": latest_raw,
                        "age_days": age_days,
                        "threshold": threshold,
                        "source": card.get("source", "N/D"),
                    })
            except ValueError:
                errors.append(f"Indicador '{key}' fecha ISO inválida: {latest_raw!r}")

        category_summaries.append({
            "name": cat_name,
            "count": len(cards),
            "newest": max(cat_dates) if cat_dates else "N/D",
            "oldest": min(cat_dates) if cat_dates else "N/D",
            "warnings": cat_warnings,
        })

    if card_count != total_indicators_meta:
        errors.append(
            f"Total de tarjetas ({card_count}) no coincide con metadata['total_indicators'] ({total_indicators_meta})"
        )

    # Validación de index.html compilado
    if not os.path.exists(HTML_PATH):
        errors.append("No se encontró index.html")
    else:
        html_size = os.path.getsize(HTML_PATH)
        if html_size <= 500_000:
            errors.append(f"index.html demasiado pequeño: {html_size} bytes (esperado > 500000)")
        with open(HTML_PATH, "r", encoding="utf-8") as f:
            html = f.read()
        last_updated = str(metadata.get("last_updated", ""))
        for token, desc in (
            ("window.DATASET =", "objeto embebido window.DATASET"),
            (last_updated, f"timestamp metadata.last_updated ({last_updated})"),
            ("formatDateSpanish", "función JS formatDateSpanish"),
            ("updateModalChart", "función JS updateModalChart"),
        ):
            if not token or token not in html:
                errors.append(f"index.html no contiene {desc}")

    info = {
        "last_updated": metadata.get("last_updated", "N/D"),
        "total_categories": len(categories),
        "total_indicators": card_count,
        "audit_date": today.isoformat(),
    }
    return errors, warnings, ym_distribution, category_summaries, info


def build_markdown_report(errors, warnings, ym_distribution, category_summaries, info):
    status_label = "OK" if not errors else "ERROR"
    lines = [
        f"## Auditoría del Tablero Económico — Estado: {status_label}",
        "",
        f"- **Última actualización del dataset:** `{info.get('last_updated', 'N/D')}`",
        f"- **Fecha de auditoría:** `{info.get('audit_date', 'N/D')}`",
        f"- **Categorías:** {info.get('total_categories', 0)} | **Indicadores:** {info.get('total_indicators', 0)}",
        f"- **Errores bloqueantes:** {len(errors)} | **Alertas de rezago:** {len(warnings)}",
        "",
        "### Distribución de Frescura por Mes (`YYYY-MM`)",
        "",
        "| Mes (`YYYY-MM`) | Indicadores |",
        "| --- | ---: |",
    ]
    for ym, count in sorted(ym_distribution.items(), reverse=True):
        lines.append(f"| `{ym}` | {count} |")

    lines.extend([
        "",
        "### Resumen por Categoría",
        "",
        "| Categoría | Indicadores | Más reciente | Más antigua | Alertas de rezago |",
        "| --- | ---: | :---: | :---: | ---: |",
    ])
    for cat in category_summaries:
        lines.append(
            f"| {cat['name']} | {cat['count']} | `{cat['newest']}` | `{cat['oldest']}` | {cat['warnings']} |"
        )

    if warnings:
        lines.extend([
            "",
            "### Alertas de Rezago (Informativo — Calendario Oficial)",
            "",
            "| Indicador | Categoría | Frecuencia | Último dato | Antigüedad (días) | Umbral | Fuente |",
            "| --- | --- | :---: | :---: | ---: | ---: | --- |",
        ])
        for w in warnings:
            lines.append(
                f"| `{w['key']}` ({w['name']}) | {w['category']} | {w['freq']} | `{w['latest_date_raw']}` | {w['age_days']} | {w['threshold']} | {w['source']} |"
            )

    if errors:
        lines.extend(["", "### Errores Bloqueantes Detectados", ""])
        for err in errors:
            lines.append(f"- {err}")

    lines.append("")
    return "\n".join(lines)


def main():
    errors, warnings, ym_distribution, category_summaries, info = audit_dataset_and_html()

    print("=" * 65)
    print(f"AUDITORÍA TABLERO ECONÓMICO ({info.get('audit_date', 'N/D')})")
    print("=" * 65)
    print(
        f"Categorías: {info.get('total_categories', 0)} | "
        f"Indicadores: {info.get('total_indicators', 0)} | "
        f"last_updated: {info.get('last_updated', 'N/D')}"
    )
    print("Distribución por mes:", dict(sorted(ym_distribution.items(), reverse=True)))
    print(f"Alertas de rezago (no bloqueantes): {len(warnings)}")
    for w in warnings:
        print(
            f"  [WARN] {w['key']} ({w['freq']}): último dato {w['latest_date_raw']} "
            f"({w['age_days']} días > umbral {w['threshold']}d) [{w['source']}]"
        )
    print(f"Errores bloqueantes: {len(errors)}")
    for err in errors:
        print(f"  [ERROR] {err}")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary_path:
        md = build_markdown_report(errors, warnings, ym_distribution, category_summaries, info)
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write(md)
        print(f"Reporte Markdown anexado en GITHUB_STEP_SUMMARY: {summary_path}")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
