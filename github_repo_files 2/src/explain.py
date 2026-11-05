"""turn matched rules and derived facts into plain language explanation."""


def explain_results(results):
    if not results:
        return (
            "The answers did not match any of the system's rules. "
            "There is not enough information for a diagnosis. "
            "Check the provider's service page or contact its support team."
        )

    most_matches = len(next(iter(results.values()))["rules"])
    lines = ["Possible cause(s), ordered by the number of matched diagnostic rules:"]

    for diagnosis in results.values():
        details = diagnosis["details"]
        match_count = len(diagnosis["rules"])
        if match_count == most_matches:
            label = "Most-supported"
        else:
            label = "Also possible"

        lines.append("")
        lines.append(label + " (" + str(match_count) + " matched diagnostic rule(s)): " + details["name"])
        lines.append(details["description"])

        if diagnosis["derivations"]:
            lines.append("Intermediate inference:")
            for rule in diagnosis["derivations"]:
                lines.append("  " + rule["id"] + " derived " + rule["derive"] + " = " + str(rule.get("derive_value", True)) + ".")
                lines.append("  " + rule["explanation"])
                lines.append("  Knowledge facts: " + ", ".join(rule["sources"]))

        lines.append("Matched evidence:")
        for rule in diagnosis["rules"]:
            source_text = ", ".join(rule["sources"])
            lines.append("  " + rule["id"] + ": " + rule["explanation"])
            lines.append("  Knowledge facts: " + source_text)

        lines.append("Suggested next step: " + details["advice"])

    lines.append("")
    lines.append(
        "The order counts only rules that directly support a diagnosis. "
        "Intermediate rules are shown as reasoning steps but do not increase the count. "
        "The count is not a probability or a measure of rule reliability. "
        "Tied diagnoses are shown at the same level. These suggestions are not a confirmed diagnosis."
    )
    return "\n".join(lines)
