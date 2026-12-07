#!/usr/bin/env python3
"""Automated behavioral proof tests for scripts/verify_references.py (`csbl ref-check`).

Hooked into `csbl verify --strict` (runs 100% deterministically offline via MockHttpClient).
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import verify_references as vr  # noqa: E402


class MockHttpClient(vr.HttpClient):
    """Deterministic mock HTTP client simulating Crossref, PubMed, OpenAlex, DataCite, arXiv & URLs."""

    def __init__(self, routes: dict[str, tuple[int, str]] | None = None, fail_network: bool = False):
        super().__init__(timeout=1.0, cache_path=None)
        self.routes = routes or {}
        self.fail_network = fail_network

    def get(self, url: str, method: str = "GET", accept: str = "application/json") -> tuple[int, str]:
        if self.fail_network:
            raise vr.NetworkUnavailableError("Simulated offline sandbox")
        for key, val in self.routes.items():
            if key in url:
                return val
        return 404, "{}"


def _crossref_work(title: str, authors: list[tuple[str, str]], year: int, journal: str, doi: str, retracted: bool = False, wtype: str = "journal-article") -> str:
    msg = {
        "title": [title],
        "author": [{"given": g, "family": f} for g, f in authors],
        "published-print": {"date-parts": [[year]]},
        "container-title": [journal],
        "DOI": doi,
        "type": wtype,
    }
    if retracted:
        msg["relation"] = {"is-retracted-by": [{"id": "10.1000/retraction"}]}
    return json.dumps({"status": "ok", "message": msg})


def _pubmed_summary(pmid: str, title: str, authors: list[str], year: int, journal: str, doi: str = "", retracted: bool = False) -> str:
    rec = {
        "uid": pmid,
        "title": title,
        "authors": [{"name": a} for a in authors],
        "pubdate": f"{year} May",
        "fulljournalname": journal,
        "articleids": [{"idtype": "doi", "value": doi}] if doi else [],
        "pubtype": ["Journal Article", "Retracted Publication"] if retracted else ["Journal Article"],
    }
    return json.dumps({"result": {"uids": [pmid], pmid: rec}})


def _arxiv_atom(title: str, author: str, year: int) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<feed xmlns="http://www.w3.org/2005/Atom">'
        f"<entry><title>{title}</title><author><name>{author}</name></author>"
        f"<published>{year}-06-12T00:00:00Z</published></entry></feed>"
    )


class TestVerifyReferences(unittest.TestCase):
    def setUp(self) -> None:
        self.routes = {
            "api.crossref.org/works/10.1038%2Fs41586-021-03819-2": (
                200,
                _crossref_work(
                    "Highly accurate protein structure prediction with AlphaFold",
                    [("John", "Jumper"), ("Richard", "Evans")],
                    2021,
                    "Nature",
                    "10.1038/s41586-021-03819-2",
                ),
            ),
            "api.crossref.org/works/10.1073%2Fpnas.1803294115": (
                200,
                _crossref_work(
                    "Deep learning improves prediction of drug-drug and drug-food interactions",
                    [("Jae Yong", "Ryu"), ("Hyun Uk", "Kim"), ("Sang Yup", "Lee")],
                    2018,
                    "Proceedings of the National Academy of Sciences",
                    "10.1073/pnas.1803294115",
                ),
            ),
            "api.crossref.org/works/10.1016%2Fj.retracted.2020.01": (
                200,
                _crossref_work(
                    "Fabricated clinical efficacy trial",
                    [("Alex", "Fake")],
                    2020,
                    "Journal of Testing",
                    "10.1016/j.retracted.2020.01",
                    retracted=True,
                ),
            ),
            "api.crossref.org/works?query.bibliographic=": (
                200,
                json.dumps({
                    "message": {
                        "items": [
                            json.loads(_crossref_work(
                                "Deep learning improves prediction of drug-drug and drug-food interactions",
                                [("Jae Yong", "Ryu"), ("Hyun Uk", "Kim"), ("Sang Yup", "Lee")],
                                2018,
                                "PNAS",
                                "10.1073/pnas.1803294115",
                            ))["message"]
                        ]
                    }
                }),
            ),
            "esummary.fcgi?db=pubmed&id=29666228": (
                200,
                _pubmed_summary(
                    "29666228",
                    "Deep learning improves prediction of drug-drug and drug-food interactions.",
                    ["Ryu JY", "Kim HU", "Lee SY"],
                    2018,
                    "PNAS",
                    doi="10.1073/pnas.1803294115",
                ),
            ),
            "esummary.fcgi?db=pubmed&id=99999991": (
                200,
                json.dumps({"result": {"uids": [], "99999991": {"error": "cannot get document summary"}}}),
            ),
            "export.arxiv.org/api/query?id_list=1706.03762": (
                200,
                _arxiv_atom("Attention Is All You Need", "Ashish Vaswani", 2017),
            ),
            "https://example.org/valid-guide": (200, "ok"),
            "https://example.org/dead-page": (404, "not found"),
        }

    def test_valid_markdown_and_bibtex_pass(self) -> None:
        md = """# Draft Paper

Deep learning predicts interactions [1] and protein structures [2].

## References
1. Ryu JY, Kim HU, Lee SY. Deep learning improves prediction of drug-drug and drug-food interactions. PNAS. 2018. doi:10.1073/pnas.1803294115
2. Jumper J et al. (2021). Highly accurate protein structure prediction with AlphaFold. Nature. https://doi.org/10.1038/s41586-021-03819-2

```bibtex
@article{vaswani2017attention,
  author = {Vaswani, Ashish and Shazeer, Noam},
  title = {Attention Is All You Need},
  year = {2017},
  eprint = {1706.03762},
  archivePrefix = {arXiv}
}
```
"""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "paper.md"
            p.write_text(md, encoding="utf-8")
            rep = vr.verify_references(p, client=MockHttpClient(self.routes), max_workers=1)
            self.assertEqual(rep["verdict"], "PASS", rep)
            self.assertEqual(rep["exit_code"], 0)
            self.assertEqual(rep["summary"]["verified"], 3)
            preprints = [r for r in rep["results"] if r["is_preprint"]]
            self.assertEqual(len(preprints), 1)

    def test_catches_fake_doi_and_fake_pmid(self) -> None:
        md = """## References
1. Doe J. Imaginary DILI Transformer. Nature Medicine. 2024. doi:10.1038/s41591-024-99999-z
2. Roe K. Nonexistent PubMed Paper. Science. 2023. PMID: 99999991
"""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "fake.md"
            p.write_text(md, encoding="utf-8")
            rep = vr.verify_references(p, client=MockHttpClient(self.routes), max_workers=1)
            self.assertEqual(rep["verdict"], "FAIL")
            self.assertEqual(rep["exit_code"], 1)
            statuses = [r["status"] for r in rep["results"]]
            self.assertEqual(statuses, ["NOT_FOUND", "NOT_FOUND"])

    def test_catches_doi_metadata_hijack(self) -> None:
        # Real AlphaFold DOI attached to a totally fabricated citation!
        md = """## References
1. Smith A, Jones B. (2025). Quantum Hepatotoxicity Predictor for Rats. Cell. doi:10.1038/s41586-021-03819-2
"""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "hijack.md"
            p.write_text(md, encoding="utf-8")
            rep = vr.verify_references(p, client=MockHttpClient(self.routes), max_workers=1)
            self.assertEqual(rep["verdict"], "FAIL")
            self.assertEqual(rep["results"][0]["status"], "METADATA_MISMATCH")
            self.assertIn("author mismatch", rep["results"][0]["detail"])
            self.assertIn("year mismatch", rep["results"][0]["detail"])

    def test_catches_retracted_paper(self) -> None:
        md = """## References
1. Fake A. (2020). Fabricated clinical efficacy trial. Journal of Testing. doi:10.1016/j.retracted.2020.01
"""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "retracted.md"
            p.write_text(md, encoding="utf-8")
            rep = vr.verify_references(p, client=MockHttpClient(self.routes), max_workers=1)
            self.assertEqual(rep["verdict"], "FAIL")
            self.assertEqual(rep["results"][0]["status"], "RETRACTED")
            self.assertTrue(rep["results"][0]["is_retracted"])

    def test_freetext_matching_and_hallucination_detection(self) -> None:
        md = """## 참고문헌
1. Ryu JY, Kim HU, Lee SY. Deep learning improves prediction of drug-drug and drug-food interactions. PNAS. 2018.
2. Nobody Z. (2024). Completely Fabricated Quantum Unicorns in Metabolic Modeling. Fake Journal.
"""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "freetext.md"
            p.write_text(md, encoding="utf-8")
            rep = vr.verify_references(p, client=MockHttpClient(self.routes), max_workers=1)
            self.assertEqual(rep["verdict"], "FAIL")
            by_id = {r["entry_id"]: r for r in rep["results"]}
            self.assertEqual(by_id["ref[1]"]["status"], "VERIFIED")
            self.assertEqual(by_id["ref[1]"]["canonical_doi"], "10.1073/pnas.1803294115")
            self.assertEqual(by_id["ref[2]"]["status"], "NOT_FOUND")

    def test_static_guards_placeholder_duplicate_and_dangling_citations(self) -> None:
        md = """Body cites [1] and missing [5].

## References
1. Ryu JY. Deep learning improves prediction of drug-drug interactions. 2018. doi:10.1073/pnas.1803294115
2. Completely Different Author. Unrelated Paper Title About Zebrafish. 2022. doi:10.1073/pnas.1803294115
3. Placeholder Author. Future Paper. 2099. doi:10.1234/fake.001
4. Unverified Paper. [DOI 확인 필요]
"""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "static_fail.md"
            p.write_text(md, encoding="utf-8")
            rep = vr.verify_references(p, offline=True, strict=True, max_workers=1)
            self.assertEqual(rep["verdict"], "FAIL")
            codes = {s["code"] for s in rep["structural_issues"]}
            self.assertIn("DANGLING_CITATION", codes)
            self.assertIn("DUPLICATE_DOI_HIJACK", codes)
            statuses = {r["entry_id"]: r["status"] for r in rep["results"]}
            self.assertEqual(statuses["ref[3]"], "FORMAT_ERROR")
            self.assertEqual(statuses["ref[4]"], "NEEDS_VERIFICATION")

    def test_network_unavailable_returns_incomplete_never_pass(self) -> None:
        md = "## References\n1. Jumper J. (2021). AlphaFold. doi:10.1038/s41586-021-03819-2\n"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "net.md"
            p.write_text(md, encoding="utf-8")
            rep = vr.verify_references(p, client=MockHttpClient(fail_network=True), max_workers=1)
            self.assertEqual(rep["verdict"], "INCOMPLETE")
            self.assertEqual(rep["exit_code"], 2)
            self.assertEqual(rep["summary"]["incomplete_network"], 1)

    def test_multiformat_docx_hwpx_pptx_extraction(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            # Minimal DOCX
            docx_p = tdir / "test.docx"
            with zipfile.ZipFile(docx_p, "w") as zf:
                zf.writestr(
                    "word/document.xml",
                    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                    "<w:body><w:p><w:r><w:t>References</w:t></w:r></w:p>"
                    "<w:p><w:r><w:t>1. Jumper J. (2021). Highly accurate protein structure prediction with AlphaFold. doi:10.1038/s41586-021-03819-2</w:t></w:r></w:p>"
                    "</w:body></w:document>",
                )
            # Minimal HWPX
            hwpx_p = tdir / "test.hwpx"
            with zipfile.ZipFile(hwpx_p, "w") as zf:
                zf.writestr(
                    "Contents/section0.xml",
                    '<hs:sec xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph">'
                    "<hp:p><hp:run><hp:t>See PMID: 29666228 for details.</hp:t></hp:run></hp:p></hs:sec>",
                )
            rep = vr.verify_references(tdir, client=MockHttpClient(self.routes), max_workers=1)
            self.assertEqual(rep["verdict"], "PASS", rep)
            self.assertEqual(rep["summary"]["verified"], 2)

    def test_url_check_and_dangling_bib_key(self) -> None:
        tex = r"""
We refer to \cite{vaswani2017attention} and \cite{nonexistent2025}.
See also https://example.org/valid-guide and https://example.org/dead-page.
"""
        bib = """@article{vaswani2017attention,
  author = {Vaswani, Ashish},
  title = {Attention Is All You Need},
  year = {2017},
  eprint = {1706.03762},
  archivePrefix = {arXiv}
}
"""
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            tex_p = tdir / "paper.tex"
            bib_p = tdir / "refs.bib"
            tex_p.write_text(tex, encoding="utf-8")
            bib_p.write_text(bib, encoding="utf-8")
            rep = vr.verify_references(tex_p, extra_bib=bib_p, check_urls=True, client=MockHttpClient(self.routes), max_workers=1)
            self.assertEqual(rep["verdict"], "FAIL")
            codes = {s["code"] for s in rep["structural_issues"]}
            self.assertIn("DANGLING_BIB_KEY", codes)
            statuses = {r["identifier"]: r["status"] for r in rep["results"]}
            self.assertEqual(statuses["https://example.org/valid-guide"], "VERIFIED")
            self.assertEqual(statuses["https://example.org/dead-page"], "DEAD_URL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
