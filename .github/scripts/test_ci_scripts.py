"""CI 검사 스크립트 자체의 회귀 테스트 (표준 라이브러리 unittest만 사용).

각 검사 스크립트가 "정상 데이터는 PASS, 알려진 반례는 FAIL"하는지 확인한다. 반례 데이터는
전부 tempfile.TemporaryDirectory 안에서 만들고 지우므로 저장소 파일을 건드리지 않는다.
보호 경로 검사의 실제 반례(좌우 응시 JSON 변경 커밋 2183c3b)는 저장소 히스토리가 필요하므로
워크플로우의 checkout fetch-depth: 0을 전제로 한다.
"""
import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
REPO_ROOT = os.path.realpath(os.path.join(SCRIPT_DIR, "..", ".."))
sys.path.insert(0, SCRIPT_DIR)

import build_registry  # noqa: E402
import check_protected_paths  # noqa: E402
import check_readme_images  # noqa: E402
import validate_prompts  # noqa: E402

REAL_PROMPT_ROOT = os.path.join(REPO_ROOT, "prompts")
# 좌우 응시 프롬프트(prompts/공용/gaze_direction/*.json)만 바꾼 main 커밋 — 보호 경로 반례
GAZE_FIX_COMMIT = "2183c3bcbe65e38d1dd36b6961e92dbc27d73e8a"


def quiet(func, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = func(*args)
    return code, buf.getvalue()


def write_json(root, rel_path, data):
    path = os.path.join(root, *rel_path.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f, ensure_ascii=False)


def make_prompt(rel_path, id_, deps=()):
    parts = rel_path.split("/")
    return {
        "name": f"테스트 {id_}",
        "model": parts[0],
        "category": parts[-2],
        "positive": f"positive {id_}",
        "negative": "",
        "tags": ["test"],
        "settings": {"steps": 30, "cfg": 3.5, "sampler_name": "euler", "scheduler": "simple"},
        "notes": "",
        "source": "test",
        "created": "2026-12-18",
        "slot": {"domain": "slot", "asset_role": "character", "gate_allowed": False},
        "management": {
            "id": id_, "version": 1, "status": "draft",
            "workspace": {"id": "test"}, "project": None, "collection": None,
            "dependencies": [{"id": d, "relation": "requires"} for d in deps],
            "history": [], "test_results": [], "assets": [],
        },
    }


def git(cwd, *args):
    return subprocess.run(
        ["git", "-c", "user.name=ci-test", "-c", "user.email=ci-test@example.invalid",
         "-c", "commit.gpgsign=false", *args],
        cwd=cwd, capture_output=True, check=True,
    ).stdout.decode("utf-8").strip()


class ProtectedPathsTest(unittest.TestCase):
    def _run_main(self, env):
        old = {k: os.environ.get(k) for k in ("BASE_SHA", "HEAD_SHA", "GITHUB_EVENT_NAME")}
        try:
            for k in old:
                os.environ.pop(k, None)
            os.environ.update(env)
            return quiet(check_protected_paths.main)
        finally:
            for k, v in old.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v

    def test_real_gaze_commit_fails(self):
        # 리뷰 당시 BASE_SHA=main~1 HEAD_SHA=main 반례. 한글 경로 인용 때문에 PASS했던 경우.
        code, out = self._run_main({"BASE_SHA": GAZE_FIX_COMMIT + "~1", "HEAD_SHA": GAZE_FIX_COMMIT})
        self.assertEqual(code, 1, out)
        self.assertIn("prompts/공용/gaze_direction/오른쪽_응시.json", out)
        self.assertIn("prompts/공용/gaze_direction/왼쪽_응시.json", out)

    def test_ci_only_change_passes(self):
        # main(2183c3b) 위에 .github/ 파일만 추가한 이 PR의 첫 커밋
        code, out = self._run_main({"BASE_SHA": GAZE_FIX_COMMIT, "HEAD_SHA": "c9782aef8b8b1355aba1c716be1fda71d510ad4b"})
        self.assertEqual(code, 0, out)

    def test_missing_sha_in_pull_request_fails(self):
        code, out = self._run_main({"GITHUB_EVENT_NAME": "pull_request", "BASE_SHA": "", "HEAD_SHA": "abc"})
        self.assertEqual(code, 1, out)

    def test_missing_sha_outside_pull_request_skips(self):
        code, out = self._run_main({"GITHUB_EVENT_NAME": "push"})
        self.assertEqual(code, 0, out)

    def test_bad_sha_fails(self):
        code, out = self._run_main({"BASE_SHA": "0" * 40, "HEAD_SHA": "HEAD"})
        self.assertEqual(code, 1, out)

    def test_delete_and_rename_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            git(tmp, "init", "-q")
            write_json(tmp, "prompts/공용/style/스타일.json", {"a": 1})
            write_json(tmp, "prompts/공용/body_type/체형.json", {"a": 1})
            write_json(tmp, "README.md", "readme")
            git(tmp, "add", "-A")
            git(tmp, "commit", "-q", "-m", "base")
            base = git(tmp, "rev-parse", "HEAD")

            git(tmp, "rm", "-q", "prompts/공용/style/스타일.json")
            os.makedirs(os.path.join(tmp, "prompts", "공용", "misc_moved"))
            git(tmp, "mv", "prompts/공용/body_type/체형.json", "prompts/공용/misc_moved/체형.json")
            git(tmp, "commit", "-q", "-m", "delete+rename")
            head = git(tmp, "rev-parse", "HEAD")

            changes = check_protected_paths.changed_files(base, head, cwd=tmp)
            hits = {(s, p) for s, p, _ in check_protected_paths.find_hits(changes)}
            self.assertIn(("D", "prompts/공용/style/스타일.json"), hits)
            self.assertIn(("D", "prompts/공용/body_type/체형.json"), hits)
            self.assertNotIn("prompts/공용/misc_moved/체형.json", {p for _, p in hits})

    def test_exact_file_match_only(self):
        hits = check_protected_paths.find_hits([("M", "nodes.py.bak"), ("M", "_archived/nodes.py"), ("M", "nodes.py")])
        self.assertEqual([p for _, p, _ in hits], ["nodes.py"])


class RegistryTest(unittest.TestCase):
    def _run(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            for rel, data in files.items():
                write_json(tmp, rel, data)
            return quiet(build_registry.run, tmp)

    def test_real_data_passes(self):
        code, out = quiet(build_registry.run, REAL_PROMPT_ROOT)
        self.assertEqual(code, 0, out)

    def test_valid_fixture_passes(self):
        code, out = self._run({
            "공용/theme/a.json": make_prompt("공용/theme/a.json", "id-a"),
            "공용/style/b.json": make_prompt("공용/style/b.json", "id-b", deps=["id-a"]),
        })
        self.assertEqual(code, 0, out)

    def test_duplicate_id_reports_both_paths_and_keeps_broken_dep(self):
        code, out = self._run({
            "공용/theme/a.json": make_prompt("공용/theme/a.json", "dup", deps=["missing-id"]),
            "공용/theme/b.json": make_prompt("공용/theme/b.json", "dup"),
        })
        self.assertEqual(code, 1, out)
        self.assertIn("중복 dup", out)
        self.assertIn("공용/theme/a.json", out)
        self.assertIn("공용/theme/b.json", out)
        # 뒤 파일이 앞 파일을 덮어써서 깨진 참조가 가려지면 안 된다
        self.assertIn("missing-id", out)

    def test_broken_reference_fails(self):
        code, out = self._run({"공용/theme/a.json": make_prompt("공용/theme/a.json", "id-a", deps=["nope"])})
        self.assertEqual(code, 1, out)
        self.assertIn("nope", out)

    def test_bad_metadata_fails(self):
        cases = {
            "missing management": lambda d: d.pop("management"),
            "management not object": lambda d: d.__setitem__("management", "x"),
            "empty id": lambda d: d["management"].__setitem__("id", "  "),
            "int id": lambda d: d["management"].__setitem__("id", 5),
            "deps not list": lambda d: d["management"].__setitem__("dependencies", {"id": "x"}),
            "dep not object": lambda d: d["management"].__setitem__("dependencies", ["x"]),
            "dep empty id": lambda d: d["management"].__setitem__("dependencies", [{"id": "", "relation": "requires"}]),
            "dep no relation": lambda d: d["management"].__setitem__("dependencies", [{"id": "id-a"}]),
            "top-level list": None,
        }
        for label, mutate in cases.items():
            with self.subTest(label):
                data = make_prompt("공용/theme/a.json", "id-a")
                if mutate is None:
                    data = [data]
                else:
                    mutate(data)
                code, out = self._run({"공용/theme/a.json": data})
                self.assertEqual(code, 1, f"{label}: {out}")

    def test_empty_target_fails(self):
        code, out = self._run({"_archived/x/theme/a.json": make_prompt("_archived/x/theme/a.json", "a")})
        self.assertEqual(code, 1, out)
        code, out = self._run({})
        self.assertEqual(code, 1, out)

    def test_no_fixed_temp_file(self):
        self.assertFalse(hasattr(build_registry, "REGISTRY_PATH"))


class ValidatePromptsTest(unittest.TestCase):
    def test_real_data_passes_and_parses_everything(self):
        errors, warnings, parsed, schema = validate_prompts.validate(REAL_PROMPT_ROOT)
        self.assertEqual(errors, {})
        tracked = subprocess.run(
            ["git", "ls-files", "-z", "--", "prompts"], cwd=REPO_ROOT, capture_output=True, check=True,
        ).stdout.decode("utf-8").split("\0")
        tracked_json = [p for p in tracked if p.lower().endswith(".json")]
        # 추적 중인 JSON은 전부 파싱 대상에 포함되어야 한다(관리/보관 폴더 포함)
        self.assertGreaterEqual(parsed, len(tracked_json))
        self.assertLess(schema, parsed)
        self.assertGreater(schema, 0)

    def test_invalid_json_in_excluded_folders_fails(self):
        for rel in ("공용/slot_taxonomy/broken.json", "공용/slot_templates/broken.json",
                    "_archived/old/style/broken.json", "_template/broken.json"):
            with self.subTest(rel), tempfile.TemporaryDirectory() as tmp:
                write_json(tmp, "공용/theme/ok.json", make_prompt("공용/theme/ok.json", "ok"))
                write_json(tmp, rel, '{"name": "broken",')
                code, out = quiet(validate_prompts.run, tmp)
                self.assertEqual(code, 1, out)
                self.assertIn(rel, out)

    def test_excluded_folder_skips_schema_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_json(tmp, "공용/theme/ok.json", make_prompt("공용/theme/ok.json", "ok"))
            write_json(tmp, "공용/slot_taxonomy/values.json", {"values": [1, 2]})
            code, out = quiet(validate_prompts.run, tmp)
            self.assertEqual(code, 0, out)

    def test_empty_target_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = quiet(validate_prompts.run, tmp)
            self.assertEqual(code, 1, out)
        with tempfile.TemporaryDirectory() as tmp:
            write_json(tmp, "공용/slot_taxonomy/values.json", {"values": []})
            code, out = quiet(validate_prompts.run, tmp)
            self.assertEqual(code, 1, out)

    def _real_sample(self):
        rel = "공용/gaze_direction/오른쪽_응시.json"
        data, err = validate_prompts.load_json(os.path.join(REAL_PROMPT_ROOT, *rel.split("/")))
        self.assertIsNone(err)
        errors, warnings = validate_prompts.check_data(data, rel)
        self.assertEqual((errors, warnings), ([], []))
        return rel, data

    def test_type_mutations_fail_individually(self):
        mutations = {
            "positive=123": lambda d: d.__setitem__("positive", 123),
            "positive=''": lambda d: d.__setitem__("positive", "  "),
            "name=''": lambda d: d.__setitem__("name", ""),
            "missing created": lambda d: d.pop("created"),
            "tags=[42]": lambda d: d.__setitem__("tags", [42]),
            "tags=['']": lambda d: d.__setitem__("tags", [""]),
            "tags=str": lambda d: d.__setitem__("tags", "a, b"),
            "name=None": lambda d: d.__setitem__("name", None),
            "negative=[]": lambda d: d.__setitem__("negative", []),
            "notes=1": lambda d: d.__setitem__("notes", 1),
            "source=None": lambda d: d.__setitem__("source", None),
            "created=2026-02-30": lambda d: d.__setitem__("created", "2026-02-30"),
            "created=20261218": lambda d: d.__setitem__("created", 20261218),
            "settings=list": lambda d: d.__setitem__("settings", []),
            "settings.steps=str": lambda d: d["settings"].__setitem__("steps", "30"),
            "settings.steps=bool": lambda d: d["settings"].__setitem__("steps", True),
            "settings.cfg=str": lambda d: d["settings"].__setitem__("cfg", "3.5"),
            "settings.sampler_name=1": lambda d: d["settings"].__setitem__("sampler_name", 1),
            "slot=list": lambda d: d.__setitem__("slot", []),
            "slot.theme_family=1": lambda d: d["slot"].__setitem__("theme_family", 1),
            "slot.reference_traits=[1]": lambda d: d["slot"].__setitem__("reference_traits", [1]),
            "slot.gate_allowed='no'": lambda d: d["slot"].__setitem__("gate_allowed", "no"),
            "management=str": lambda d: d.__setitem__("management", "x"),
            "management.id=1": lambda d: d["management"].__setitem__("id", 1),
            "management.id=''": lambda d: d["management"].__setitem__("id", ""),
            "management.version='1'": lambda d: d["management"].__setitem__("version", "1"),
            "management.dependencies=dict": lambda d: d["management"].__setitem__("dependencies", {}),
            "management.dependencies=[1]": lambda d: d["management"].__setitem__("dependencies", [1]),
            "gaze_phrases=str": lambda d: d.__setitem__("gaze_phrases", "x"),
            "blocks_camera_gaze='yes'": lambda d: d.__setitem__("blocks_camera_gaze", "yes"),
        }
        rel, original = self._real_sample()
        for label, mutate in mutations.items():
            with self.subTest(label):
                data = copy.deepcopy(original)
                mutate(data)
                errors, _ = validate_prompts.check_data(data, rel)
                self.assertTrue(errors, f"{label}: 오류 0개")

    def test_top_level_not_object_fails(self):
        rel, original = self._real_sample()
        for value in ([original], "text", 1, None):
            with self.subTest(type(value).__name__):
                errors, _ = validate_prompts.check_data(value, rel)
                self.assertTrue(errors)

    def test_sub_theme_non_string_theme_family_reports_without_crash(self):
        # theme_family가 []/{}(해시 불가)이면 theme_index.get(family)에서 TypeError로 중단되던 반례.
        for label, family in (("list", []), ("dict", {}), ("int", 1)):
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                bad = make_prompt("공용/sub_theme/bad.json", "bad")
                bad["slot"]["theme_family"] = family
                bad["slot"]["suppress_parent_backdrop_phrases"] = ["x"]
                other = make_prompt("공용/style/other.json", "other")
                other["tags"] = [42]
                write_json(tmp, "공용/sub_theme/bad.json", bad)
                write_json(tmp, "공용/style/other.json", other)
                write_json(tmp, "공용/style/ok.json", make_prompt("공용/style/ok.json", "ok"))

                errors, _ = validate_prompts.check_data(bad, "공용/sub_theme/bad.json", {"fam": ["x"]})
                self.assertTrue(any("slot.theme_family" in e for e in errors), errors)

                code, out = quiet(validate_prompts.run, tmp)
                self.assertEqual(code, 1, out)
                # 두 파일 오류가 끝까지 모두 출력되어야 한다
                self.assertIn("[FAIL] 공용/sub_theme/bad.json", out)
                self.assertIn("slot.theme_family", out)
                self.assertIn("[FAIL] 공용/style/other.json", out)
                self.assertNotIn("[FAIL] 공용/style/ok.json", out)

    def test_errors_reported_per_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_a = make_prompt("공용/theme/a.json", "a")
            bad_a["positive"] = 123
            bad_b = make_prompt("공용/style/b.json", "b")
            bad_b["tags"] = [42]
            write_json(tmp, "공용/theme/a.json", bad_a)
            write_json(tmp, "공용/style/b.json", bad_b)
            write_json(tmp, "공용/style/c.json", make_prompt("공용/style/c.json", "c"))
            errors, _, _, _ = validate_prompts.validate(tmp)
            self.assertEqual(set(errors), {"공용/theme/a.json", "공용/style/b.json"})
            code, out = quiet(validate_prompts.run, tmp)
            self.assertEqual(code, 1)
            self.assertIn("[FAIL] 공용/theme/a.json", out)
            self.assertIn("[FAIL] 공용/style/b.json", out)


class ReadmeImagesTest(unittest.TestCase):
    def _run(self, readme_text, existing=("examples/a.webp",)):
        with tempfile.TemporaryDirectory() as tmp:
            for rel in existing:
                path = os.path.join(tmp, *rel.split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                open(path, "wb").close()
            readme = os.path.join(tmp, "README.md")
            with open(readme, "w", encoding="utf-8") as f:
                f.write(readme_text)
            return quiet(check_readme_images.run, readme, tmp)

    def test_real_readme_passes(self):
        code, out = quiet(check_readme_images.run, check_readme_images.README_PATH, REPO_ROOT)
        self.assertEqual(code, 0, out)

    def test_valid_formats_pass(self):
        text = (
            '<img src="examples/a.webp">\n'
            "<img width=200 src='examples/a.webp'>\n"
            "![a](examples/a.webp)\n"
            '![a](./examples/a.webp "title")\n'
            "![a](<examples/a b.webp>)\n"
            "![a](examples/a%20b.webp)\n"
            "![remote](https://example.com/x.png)\n"
        )
        code, out = self._run(text, existing=("examples/a.webp", "examples/a b.webp"))
        self.assertEqual(code, 0, out)

    def test_broken_paths_fail_in_each_format(self):
        for text in (
            '<img src="examples/missing.webp">',
            "<img src='examples/missing.webp'>",
            "![x](examples/missing.webp)",
            "![x](./examples/missing.webp)",
            '![x](./examples/missing.webp "t")',
            "![x](../outside.webp)",
        ):
            with self.subTest(text):
                code, out = self._run('<img src="examples/a.webp">\n' + text)
                self.assertEqual(code, 1, out)
                self.assertIn("missing" if "missing" in text else "outside", out)

    def test_zero_refs_fails(self):
        code, out = self._run("# README\n\n이미지 없음\n")
        self.assertEqual(code, 1, out)
        code, out = self._run("![remote](https://example.com/x.png)\n")
        self.assertEqual(code, 1, out)


class RepoFilesTest(unittest.TestCase):
    def test_root_init_syntax(self):
        for rel in ("__init__.py", "nodes.py"):
            with self.subTest(rel), open(os.path.join(REPO_ROOT, rel), "r", encoding="utf-8") as f:
                compile(f.read(), rel, "exec")


if __name__ == "__main__":
    unittest.main(verbosity=2)
