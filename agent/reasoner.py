KNOWN_OPERATIONAL_ZONES: dict[str, list[str]] = {
    "RC-135U": ["east china sea", "south china sea", "adiz", "kadena", "okinawa", "western pacific", "taiwan strait"],
    "RC-135S": ["north korea", "east sea", "japan sea", "korean peninsula"],
}


def analyze(search_text: str, entities: dict, history: dict) -> dict:
    """
    Inference, not summarization.
    Evidence A + B → compare vs baseline → conclude anomaly or normal.
    """
    anomaly_signals = []
    evidence_used = []
    contradictions = []

    entity_list = entities.get("entities", []) if isinstance(entities, dict) else []
    locations = entities.get("locations", []) if isinstance(entities, dict) else []
    # behavior_lookup now returns {"summary": ...} from Wikipedia
    typical_pattern = history.get("typical_pattern") or history.get("summary", "") if isinstance(history, dict) else ""
    transponder_baseline = history.get("transponder_behavior", "") if isinstance(history, dict) else ""
    incidents = history.get("historical_incidents", 1 if history.get("summary") else 0) if isinstance(history, dict) else 0

    # Evidence 1: Is transponder behavior in search results?
    transponder_in_report = "transponder" in search_text.lower()
    if transponder_in_report:
        if "disables" in transponder_baseline:
            evidence_used.append(
                f"transponder gap matches known behavior: '{transponder_baseline}'"
            )
        else:
            anomaly_signals.append("transponder gap detected but not in baseline — unexpected")

    # Evidence 2: Entity identification
    if entity_list:
        evidence_used.append(f"entities identified: {entity_list}")
    else:
        anomaly_signals.append("entity unidentified — cannot compare against baseline")

    # Evidence 3: Historical frequency
    if incidents >= 3:
        evidence_used.append(
            f"high historical precedent ({incidents} recorded incidents) supports pattern recognition"
        )
    elif incidents > 0:
        evidence_used.append(f"limited historical precedent ({incidents} incidents) — pattern uncertain")
    else:
        anomaly_signals.append("no historical baseline found — cannot assess normalcy")

    # Evidence 4: Location consistency — check against per-entity known operational zones
    if locations and entity_list:
        primary_entity = entity_list[0]
        known_zones = KNOWN_OPERATIONAL_ZONES.get(primary_entity, [])
        if known_zones:
            location_in_zone = any(
                zone in loc.lower()
                for loc in locations
                for zone in known_zones
            )
            if location_in_zone:
                evidence_used.append(
                    f"location {locations} within known operational zone for {primary_entity}"
                )
            else:
                contradictions.append(
                    f"location {locations} outside known operational zone for {primary_entity}"
                )

    anomaly_detected = len(anomaly_signals) > 0

    if not anomaly_detected and not contradictions:
        conclusion = f"Behavior consistent with known profile: {typical_pattern or 'standard operations'}"
    elif contradictions and not anomaly_detected:
        conclusion = f"Mostly consistent but with contradictions: {'; '.join(contradictions)}"
    else:
        conclusion = f"Anomalous signals detected: {'; '.join(anomaly_signals)}"

    return {
        "interpretation": typical_pattern or "unknown pattern",
        "evidence_used": evidence_used,
        "anomaly_signals": anomaly_signals,
        "contradictions": contradictions,
        "anomaly_detected": anomaly_detected,
        "conclusion": conclusion,
    }
