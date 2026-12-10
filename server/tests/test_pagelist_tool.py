from __future__ import annotations

import unittest
from types import SimpleNamespace

from app.api.routers import pagelist, tools
from app.schemas.pagelist import CHECK_PAGENAME_NOTE, CheckPagenameRequest


class _StubPageListService:
    def check_pagename(self, text: str) -> list[str]:
        candidates = ["长征五号", "文昌航天发射场"]
        return [title for title in candidates if title in text]


class PagelistToolTests(unittest.TestCase):
    def setUp(self):
        self.pagelist_svc = _StubPageListService()
        self.wiki = SimpleNamespace()

    def test_tools_list_includes_pagelist_check(self):
        data = tools.list_tools()
        items = {item["name"]: item for item in data["items"]}
        self.assertIn("pagelist.check", items)
        self.assertIn("仅供参考", items["pagelist.check"]["description"])
        self.assertIn("不", items["pagelist.check"]["description"])

    def test_tools_call_pagelist_check(self):
        data = tools.call_tool(
            {"name": "pagelist.check", "args": {"text": "长征五号在文昌航天发射场发射，未收录词条不匹配。"}},
            wiki=self.wiki,
            pagelist_svc=self.pagelist_svc,
        )
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["matched_titles"], ["长征五号", "文昌航天发射场"])
        self.assertEqual(data["note"], CHECK_PAGENAME_NOTE)

    def test_rest_check_pagename_includes_note(self):
        resp = pagelist.check_pagename(
            CheckPagenameRequest(text="长征五号发射任务"),
            svc=self.pagelist_svc,
        )
        self.assertEqual(resp.total, 1)
        self.assertEqual(resp.matched_titles, ["长征五号"])
        self.assertEqual(resp.note, CHECK_PAGENAME_NOTE)


if __name__ == "__main__":
    unittest.main()
