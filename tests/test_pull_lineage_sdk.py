"""pull(include_meta=...): the item carries its sources and the declared keys
the caller named, and nothing rides on a pull that did not ask."""
from __future__ import annotations

import asyncio

from memmry.vaults import VaultsNamespace


class FakeHTTP:
    def __init__(self):
        self.sent = []

    async def post(self, path: str, json: dict | None = None):
        self.sent.append(("post", path, json))
        return {"items": [{"title": "Returns", "content": "30 days", "source": "wiki",
                           "page_uuid": "p1", "slug": "returns", "score": 0.9,
                           "source_ids": ["s1", "s2"],
                           "meta": {"source_kind": ["derived", "stated"]}}]}



def test_pull_names_the_keys_it_wants_and_reads_them_back():
    http = FakeHTTP()
    items = asyncio.run(VaultsNamespace(http).pull(
        "v1", "returns", limit=50, include_meta=["source_kind"]))
    assert http.sent[0][2]["include_meta"] == ["source_kind"]
    assert items[0].source_ids == ["s1", "s2"]
    assert items[0].meta == {"source_kind": ["derived", "stated"]}


def test_a_pull_that_does_not_ask_sends_no_include_meta():
    http = FakeHTTP()
    asyncio.run(VaultsNamespace(http).pull("v1", "returns"))
    assert "include_meta" not in http.sent[0][2]


def test_an_item_without_lineage_fields_still_validates():
    from memmry.types import VaultItem
    it = VaultItem.model_validate({"title": "t", "content": "c"})
    assert it.source_ids == [] and it.meta == {}
