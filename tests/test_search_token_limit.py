from fast_app.utils.model_utils import MAX_SEARCH_TOKENS, _iter_search_tokens


def test_mixed_search_terms_keep_their_order_and_limit() -> None:
    terms = list(_iter_search_tokens("a A1B2 AB_12 Čaj-čaj ١٢!xy a7 ignored trailing"))
    assert terms == ["1", "2", "ab_", "12", "čaj", "١٢", "xy", "7"]
    assert len(terms) == MAX_SEARCH_TOKENS
