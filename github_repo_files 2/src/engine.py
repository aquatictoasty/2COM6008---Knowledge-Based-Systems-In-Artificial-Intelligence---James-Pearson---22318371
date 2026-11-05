"""Apply production rules and identify observations still relevant to inference."""

from rules import RULES, DIAGNOSES


def rule_matches(rule, facts):
    """Return True when every required condition matches working memory."""
    for fact_name, expected_value in rule["conditions"].items():
        if facts.get(fact_name) != expected_value:
            return False
    return True


def _producer_map(rules):
    """Map each intermediate fact to the rule or rules that can derive it."""
    producers = {}
    for rule in rules:
        if "derive" in rule:
            producers.setdefault(rule["derive"], []).append(rule)
    return producers


def _fact_can_match(fact_name, expected_value, facts, producers, visiting):
    """Check whether a known or still derivable fact could meet a condition."""
    current_value = facts.get(fact_name)
    if current_value is not None:
        return current_value == expected_value

    if fact_name not in producers:
        return True

    if fact_name in visiting:
        return False

    next_visiting = visiting | {fact_name}
    for producer in producers[fact_name]:
        derived_value = producer.get("derive_value", True)
        if derived_value != expected_value:
            continue
        possible = True
        for condition_name, condition_value in producer["conditions"].items():
            if not _fact_can_match(
                condition_name, condition_value, facts, producers, next_visiting
            ):
                possible = False
                break
        if possible:
            return True
    return False


def _unresolved_inputs(fact_name, expected_value, facts, producers, visiting):
    """Return primitive observations that could still establish a condition."""
    current_value = facts.get(fact_name)
    if current_value is not None:
        return set()

    if fact_name not in producers:
        return {fact_name}

    if fact_name in visiting:
        return set()

    next_visiting = visiting | {fact_name}
    unresolved = set()
    for producer in producers[fact_name]:
        if producer.get("derive_value", True) != expected_value:
            continue
        possible = True
        for condition_name, condition_value in producer["conditions"].items():
            if not _fact_can_match(
                condition_name, condition_value, facts, producers, next_visiting
            ):
                possible = False
                break
        if not possible:
            continue
        for condition_name, condition_value in producer["conditions"].items():
            unresolved.update(
                _unresolved_inputs(
                    condition_name, condition_value, facts, producers, next_visiting
                )
            )
    return unresolved


def remaining_relevant_facts(facts, rules=None):
    """Return unanswered primitive facts that could still enable a rule.

    derived conditions are expanded through there producer rules. A fact is
    retained if at least one possible rule path still depends on it, so the
    pruning is conservative rather than choosing one preferred diagnosis.
    """
    if rules is None:
        rules = RULES
    producers = _producer_map(rules)
    relevant = set()

    for rule in rules:
        possible = True
        for fact_name, expected_value in rule["conditions"].items():
            if not _fact_can_match(fact_name, expected_value, facts, producers, set()):
                possible = False
                break
        if not possible:
            continue

        for fact_name, expected_value in rule["conditions"].items():
            relevant.update(
                _unresolved_inputs(fact_name, expected_value, facts, producers, set())
            )

    return relevant


def question_is_relevant(question, facts, rules=None):
    """Return True if any answer to the question could affect a live rule."""
    relevant = remaining_relevant_facts(facts, rules)
    updated_facts = set()
    for updates in question["updates"].values():
        updated_facts.update(updates)
    return bool(updated_facts.intersection(relevant))


def run_inference(facts):
    """Use forward chaining to derive facts and collect supported diagnoses."""
    working_memory = facts.copy()
    results = {}
    fired_rules = set()
    derived_by_fact = {}

    while True:
        new_fact_added = False

        for rule in RULES:
            if rule["id"] in fired_rules:
                continue

            if not rule_matches(rule, working_memory):
                continue

            fired_rules.add(rule["id"])

            if "derive" in rule:
                fact_name = rule["derive"]
                derived_value = rule.get("derive_value", True)
                if working_memory.get(fact_name) != derived_value:
                    working_memory[fact_name] = derived_value
                    derived_by_fact[fact_name] = rule
                    new_fact_added = True
                continue

            diagnosis_id = rule["diagnosis"]
            if diagnosis_id not in results:
                results[diagnosis_id] = {
                    "details": DIAGNOSES[diagnosis_id],
                    "rules": [],
                    "derivations": [],
                }
            results[diagnosis_id]["rules"].append(rule)

            for fact_name, deriving_rule in derived_by_fact.items():
                if rule["conditions"].get(fact_name) == working_memory.get(fact_name):
                    if deriving_rule not in results[diagnosis_id]["derivations"]:
                        results[diagnosis_id]["derivations"].append(deriving_rule)

        if not new_fact_added:
            break

    ordered_results = sorted(
        results.items(),
        key=lambda item: len(item[1]["rules"]),
        reverse=True,
    )
    return dict(ordered_results)
