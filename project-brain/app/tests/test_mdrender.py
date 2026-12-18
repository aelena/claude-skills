"""Tests for the Markdown renderer, with the cases that tend to go wrong."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mdrender import Renderer, plain_text, render, slugify, split_front_matter  # noqa: E402


def html_of(text: str, **kwargs) -> str:
    return render(text, **kwargs).html


class FrontMatterTests(unittest.TestCase):
    def test_reads_keys_and_body(self) -> None:
        meta, body, used = split_front_matter("---\nupdated: 2026-12-18\nstatus: v1: draft\n---\n\n# T\n")
        self.assertEqual(meta, {"updated": "2026-12-18", "status": "v1: draft"})
        self.assertEqual(body.strip(), "# T")
        self.assertEqual(used, 4)

    def test_bom_crlf_and_continuation_lines(self) -> None:
        meta, body, _ = split_front_matter("\ufeff---\r\nsources: a,\r\n  b\r\nStatus: ok\r\n---\r\nBody\r\n")
        self.assertEqual(meta, {"sources": "a, b", "status": "ok"})
        self.assertEqual(body, "Body\n")

    def test_no_front_matter_or_unclosed(self) -> None:
        self.assertEqual(split_front_matter("# T\n---\nx")[0], {})
        meta, body, used = split_front_matter("---\nkey: v\nno end")
        self.assertEqual((meta, used), ({}, 0))
        self.assertIn("key: v", body)


class BlockTests(unittest.TestCase):
    def test_headings_get_unique_prefixed_ids_and_toc(self) -> None:
        out = render("# One\n\n## Two words\n\n## Two words\n\n#notheading\n")
        self.assertIn('<h1 id="h-one">One</h1>', out.html)
        self.assertIn('<h2 id="h-two-words-2">', out.html)
        self.assertEqual([t["slug"] for t in out.toc], ["one", "two-words", "two-words-2"])
        self.assertEqual([t["line"] for t in out.toc], [0, 2, 4])
        self.assertIn("<p>#notheading</p>", out.html)

    def test_paragraphs_and_hard_breaks(self) -> None:
        out = html_of("line one  \nline two\nline three\n\nnext")
        self.assertIn("line one<br>\nline two\nline three</p>", out)
        self.assertEqual(out.count("<p>"), 2)

    def test_nested_lists(self) -> None:
        out = html_of("- a\n  - a1\n  - a2\n    1. deep\n- b\n")
        self.assertEqual(out.count("<ul>"), 2)
        self.assertEqual(out.count("<ol>"), 1)
        flat = out.replace("\n", "")
        self.assertIn("<li>a<ul><li>a1</li><li>a2<ol><li>deep</li></ol></li></ul></li><li>b</li>", flat)

    def test_ordered_list_keeps_its_start_and_nests_bullets(self) -> None:
        out = html_of("7. seven\n   - under seven\n8. eight\n")
        self.assertIn('<ol start="7">', out)
        self.assertIn("<li>seven\n<ul>", out)
        self.assertEqual(out.count("<li>"), 3)

    def test_list_item_with_lazy_and_indented_continuation(self) -> None:
        out = html_of("1. first line\ncontinues lazily\n   and indented\n2. second\n")
        self.assertIn("first line\ncontinues lazily\nand indented</li>", out)
        self.assertEqual(out.count("<li>"), 2)

    def test_loose_list_and_paragraphs_inside_an_item(self) -> None:
        out = html_of("- one\n\n  second paragraph\n\n- two\n\nafter")
        self.assertEqual(out.count("<ul>"), 1)
        self.assertIn("<li><p>one</p>\n<p>second paragraph</p></li>", out)
        self.assertIn("<p>after</p>", out)

    def test_number_at_line_start_does_not_break_a_paragraph(self) -> None:
        out = html_of("The window ends in\n2027. That is all.")
        self.assertNotIn("<ol", out)

    def test_task_items(self) -> None:
        out = html_of("- [x] done\n- [ ] todo\n")
        self.assertIn('<input type="checkbox" disabled checked> done', out)
        self.assertIn('<input type="checkbox" disabled> todo', out)

    def test_code_fence_keeps_markdown_and_html_literal(self) -> None:
        src = "```md\n# not a heading\n- **not bold** <script>alert(1)</script>\n[x](y.md) Q5\n```\nafter"
        out = render(src, refs={"Q5": "#/questions/Q5"})
        self.assertIn('<pre><code class="lang-md"># not a heading\n- **not bold** &lt;script&gt;', out.html)
        self.assertNotIn("<strong>", out.html)
        self.assertNotIn("<a ", out.html)
        self.assertEqual(out.toc, [])
        self.assertIn("<p>after</p>", out.html)

    def test_longer_fence_wraps_a_shorter_one_and_unclosed_fence_runs_to_the_end(self) -> None:
        out = html_of("````\n```\ninner\n```\n````\ntext")
        self.assertIn("<code>```\ninner\n```</code>", out)
        self.assertIn("<p>text</p>", out)
        self.assertIn("<code>never closed\n# x</code>", html_of("~~~\nnever closed\n# x"))

    def test_fence_inside_a_list_item_does_not_end_the_item(self) -> None:
        out = render("- item\n  ```\n# comment at column zero\n  ```\n- next\n")
        self.assertEqual(out.html.count("<li>"), 2)
        self.assertEqual(out.toc, [])
        self.assertIn("# comment at column zero", out.html)

    def test_tables_alignment_escaped_pipes_and_inline(self) -> None:
        src = "| Name | Count | Note |\n|:-----|------:|:----:|\n| `a|b` | 3 | **x** \\| y |\n| short |\n\nafter"
        out = html_of(src)
        self.assertIn('<th class="al-l">Name</th><th class="al-r">Count</th><th class="al-c">Note</th>', out)
        self.assertIn('<td class="al-l"><code>a|b</code></td>', out)
        self.assertIn('<td class="al-c"><strong>x</strong> | y</td>', out)
        self.assertIn('<td class="al-l">short</td><td class="al-r"></td><td class="al-c"></td>', out)
        self.assertIn("<p>after</p>", out)

    def test_pipe_in_prose_is_not_a_table(self) -> None:
        self.assertNotIn("<table", html_of("a | b\nplain line"))

    def test_blockquote_with_list_and_lazy_line(self) -> None:
        out = html_of("> quoted line\n> - item\n>\n> second para\nlazy tail\n\nafter")
        self.assertIn("<blockquote><p>quoted line</p>\n<ul>", out)
        self.assertIn("<p>second para\nlazy tail</p></blockquote>", out)

    def test_horizontal_rule_is_not_a_list(self) -> None:
        out = html_of("text\n\n---\n\n* * *\n")
        self.assertEqual(out.count("<hr>"), 2)
        self.assertNotIn("<ul>", out)


class InlineTests(unittest.TestCase):
    def test_html_is_escaped_everywhere(self) -> None:
        out = html_of('# <img src=x onerror=1>\n\n<script>alert("x")</script> & `<b>` [<i>](http://e.com/?a=1&b="2")')
        self.assertNotIn("<script", out)
        self.assertNotIn("<img", out)
        self.assertNotIn("<i>", out)
        self.assertIn("&lt;script&gt;", out)
        self.assertIn("<code>&lt;b&gt;</code>", out)
        self.assertIn("&amp;", out)

    def test_dangerous_link_schemes_are_not_linked(self) -> None:
        out = html_of("[x](javascript:alert(1)) [y](data:text/html,hi) [z](C:\\Windows\\x.md)")
        self.assertNotIn("href", out)
        self.assertEqual(out.count('class="deadlink"'), 3)

    def test_attribute_injection_through_url_and_title(self) -> None:
        out = html_of('[x](http://e.com/"onmouseover="1 "t")\n\n[y](http://e.com/a "ti\'tle<")')
        self.assertNotIn('"onmouseover="', out)
        self.assertNotIn("<\"", out)

    def test_emphasis_code_and_snake_case(self) -> None:
        out = html_of("**bold** *it* _it2_ ~~gone~~ `a*b*c` device_model_registry.py and 2 * 3 * 4")
        self.assertIn("<strong>bold</strong> <em>it</em> <em>it2</em> <del>gone</del>", out)
        self.assertIn("<code>a*b*c</code>", out)
        self.assertIn("device_model_registry.py", out)
        self.assertIn("2 * 3 * 4", out)

    def test_backslash_escapes(self) -> None:
        self.assertIn("<p>*not em* and `not code`</p>", html_of("\\*not em\\* and \\`not code\\`"))

    def test_links_external_relative_and_dead(self) -> None:
        resolve = lambda url: "#/library/" + url if url.startswith("codebase/") else None  # noqa: E731
        out = html_of("[site](https://example.com/a_b) [doc](codebase/x.md#top) [gone](../other/y.md) "
                      "<https://e.org> and https://bare.example/path.", resolve_link=resolve)
        self.assertIn('<a class="ext" href="https://example.com/a_b" target="_blank" rel="noopener noreferrer">site</a>', out)
        self.assertIn('<a class="filelink" href="#/library/codebase/x.md#top">doc</a>', out)
        self.assertIn('<span class="deadlink" title="../other/y.md (not in the brain)">gone</span>', out)
        self.assertIn('href="https://e.org"', out)
        self.assertIn('rel="noopener noreferrer">https://bare.example/path</a>.</p>', out)

    def test_item_ids_become_links_only_when_known(self) -> None:
        refs = {"Q5": "#/questions/Q5", "D12": "#/dependencies/D12", "REPO-03": "#/assessment/REPO-03"}
        out = html_of("See Q5, Q50, (D12) and **REPO-03.** Not AB8, xQ5, Q5a or `Q5`. [Q5 label](https://e.com)",
                      refs=refs)
        self.assertEqual(out.count('class="ref"'), 3)
        self.assertIn('<a class="ref" data-ref="Q5" href="#/questions/Q5">Q5</a>, Q50,', out)
        self.assertIn('<strong><a class="ref" data-ref="REPO-03" href="#/assessment/REPO-03">REPO-03</a>.</strong>', out)
        self.assertIn("<code>Q5</code>", out)
        self.assertIn(">Q5 label</a>", out)

    def test_bare_paths_and_code_paths_link_when_they_resolve(self) -> None:
        resolve = lambda url: "#/library/" + url if url == "codebase/testing.md" else None  # noqa: E731
        out = html_of("Source: codebase/testing.md. Also `codebase/testing.md` and other/none.md.", resolve_link=resolve)
        self.assertEqual(out.count('href="#/library/codebase/testing.md"'), 2)
        self.assertIn("other/none.md", out)

    def test_render_inline_has_no_paragraph(self) -> None:
        self.assertEqual(Renderer().render_inline("a **b** <c>"), "a <strong>b</strong> &lt;c&gt;")

    def test_nul_bytes_cannot_forge_placeholders(self) -> None:
        out = html_of("`code` and \x000\x00 literal")
        self.assertEqual(out.count("<code>code</code>"), 1)

    def test_helpers(self) -> None:
        self.assertEqual(plain_text("**A** `b` [c](d.md) _e_"), "A b c e")
        self.assertEqual(slugify("What's next? (v2)"), "what-s-next-v2")
        self.assertEqual(slugify("***"), "section")


if __name__ == "__main__":
    unittest.main()
