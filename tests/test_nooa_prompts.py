"""Verify that the atlas presents the public instructions, including omissions."""

import json

import pytest

from cinnamon_bench import agent, experiment, local_agent
from scripts import build_nooa_prompts as prompts
from scripts import ink_mini_v2


@pytest.fixture(scope="module")
def atlas():
    raw = prompts.TARGET.read_text().split("window.NOOA_PROMPTS=", 1)[1]
    return json.loads(raw.strip().removesuffix(";"))


def text(atlas, key, domain="city", section="system"):
    index = atlas["entries"][key][domain]["sections"][section]["text"]
    return atlas["texts"][index]


@pytest.mark.parametrize("domain", ["city", "guided"])
def test_release_and_mini_proposal_match_host_builders(atlas, domain):
    original = (
        agent._RULES + agent.INSTRUCTIONS
        if domain == "city"
        else local_agent._RULES + local_agent._GUIDE
    )
    messages = [{"role": "system", "content": original}]
    for model in experiment.configuration():
        key = model["key"]
        expected = original
        if key in experiment.ROUTES:
            expected = experiment.revised(
                messages, [], key in experiment.FOLLOW_UP_KEYS
            )[0][0]["content"]
        assert text(atlas, key, domain) == expected
    candidate = ink_mini_v2.prepare(ink_mini_v2.V2, messages, [])[0][0]
    assert text(atlas, ink_mini_v2.V2, domain) == candidate["content"]
    assert text(atlas, ink_mini_v2.V2, domain, "repair") == ink_mini_v2.REPAIR
    assert text(atlas, ink_mini_v2.BASE, domain, "repair") in ink_mini_v2.HINTS


def test_haiku_comparisons(atlas):
    assert text(atlas, "haiku-v3") == text(atlas, "haiku-high")
    assert text(atlas, "haiku-v3").startswith(text(atlas, "haiku-v2"))
    assert text(atlas, "study-2-A") == text(atlas, "haiku-v3")
    assert (
        text(atlas, "study-2-B")
        == text(atlas, "study-2-A") + "\n" + prompts.trial_sentence()
    )


def test_private_partial_and_intentionally_empty_are_distinct(atlas):
    items = [entry["city"] for entry in atlas["entries"].values()]
    assert len(items) == 130
    assert sum("partial" in item for item in items) == 16
    assert sum("missing" in item for item in items) == 2
    assert all(not item["sections"] for item in items if "missing" in item)
    assert text(atlas, "study-21-U") == ""
    assert text(atlas, "study-7-A") != text(atlas, "study-7-D")
    assert text(atlas, "study-7-G", section="alternate") in text(atlas, "study-7-D")
    assert text(atlas, "study-8-CG", section="verifier") == prompts.ink_boundary.INSPECT
    for arm, policy in prompts.public("luna-dialogue/policies.json").items():
        assert text(atlas, f"study-22-{arm}") == policy["system"]
