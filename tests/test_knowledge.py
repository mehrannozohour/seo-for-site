from seo_agent.knowledge.seo_knowledge import (
    SEO_KNOWLEDGE,
    get_rule_by_id,
    get_all_rules,
    get_knowledge_summary,
)


class TestGetRuleById:
    def test_finds_existing_rule(self):
        rule = get_rule_by_id("https")
        assert rule is not None
        assert rule["id"] == "https"
        assert "check" in rule
        assert "why" in rule
        assert "fix" in rule

    def test_finds_rule_in_different_category(self):
        rule = get_rule_by_id("title_tag")
        assert rule is not None
        assert rule["id"] == "title_tag"

    def test_returns_none_for_unknown_id(self):
        assert get_rule_by_id("nonexistent_rule") is None

    def test_finds_off_page_rule(self):
        rule = get_rule_by_id("backlinks")
        assert rule is not None
        assert rule["id"] == "backlinks"


class TestGetAllRules:
    def test_returns_list(self):
        rules = get_all_rules()
        assert isinstance(rules, list)
        assert len(rules) > 0

    def test_all_rules_have_required_keys(self):
        for rule in get_all_rules():
            assert "id" in rule
            assert "check" in rule
            assert "why" in rule
            assert "fix" in rule

    def test_includes_rules_from_multiple_categories(self):
        rules = get_all_rules()
        ids = {r["id"] for r in rules}
        assert "https" in ids  # technical
        assert "title_tag" in ids  # on-page
        assert "content_length" in ids  # content
        assert "backlinks" in ids  # off-page


class TestGetKnowledgeSummary:
    def test_returns_markdown_string(self):
        summary = get_knowledge_summary()
        assert isinstance(summary, str)
        assert "# SEO Knowledge Base" in summary

    def test_contains_section_headers(self):
        summary = get_knowledge_summary()
        assert "##" in summary

    def test_not_empty(self):
        assert len(get_knowledge_summary()) > 100


class TestSEOKnowledgeStructure:
    def test_has_expected_categories(self):
        assert "technical_seo" in SEO_KNOWLEDGE
        assert "on_page_seo" in SEO_KNOWLEDGE
        assert "content_seo" in SEO_KNOWLEDGE
        assert "off_page_seo" in SEO_KNOWLEDGE
        assert "google_ranking_factors" in SEO_KNOWLEDGE
        assert "human_seo_workflow" in SEO_KNOWLEDGE

    def test_each_category_has_title(self):
        for key, section in SEO_KNOWLEDGE.items():
            assert "title" in section, f"{key} missing title"
