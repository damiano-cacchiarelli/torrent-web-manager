"""Verify repository setup without changing GitHub resources."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / ".github/scripts/setup_github.py"
spec = importlib.util.spec_from_file_location("setup_github", SCRIPT)
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


def board_state(names, items=0):
    view = {"layout": "BOARD_LAYOUT", "verticalGroupByFields": {"nodes": [{"id": "status"}]}}
    return {"field": {"id": "status", "options": [{"name": n, "id": n.lower()} for n in names]},
            "items": {"totalCount": items}, "views": {"nodes": [view] if items else []}}


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.repo = {"id": "repository", "owner": {"id": "owner"},
                     "projectsV2": {"totalCount": 0, "nodes": []},
                     "issues": {"totalCount": 1, "nodes": [{"id": "issue", "number": 33}]}}
        self.project = {"id": "project", "title": setup.TITLE, "url": "project-url", "closed": False}
        self.enterContext(patch.object(setup, "load_repository", return_value=self.repo))
        self.state = self.enterContext(patch.object(setup, "project_state"))
        self.mutate = self.enterContext(patch.object(setup, "mutate", autospec=True))

    def test_create_board_and_backlog(self):
        self.state.side_effect = [board_state(["Todo", "In Progress", "Done"]), board_state(setup.STATES, 1)]
        item = {"id": "item", "isArchived": False, "fieldValueByName": None}
        self.mutate.side_effect = [{"projectV2": self.project}, {}, {}, {"item": item}, {}]
        setup.board()
        calls = self.mutate.call_args_list
        self.assertEqual([x.args[0] for x in calls], [
            "createProjectV2", "updateProjectV2Field", "createProjectV2View",
            "addProjectV2ItemById", "updateProjectV2ItemFieldValue"])
        self.assertEqual(calls[0].kwargs["repositoryId"], "repository")
        self.assertEqual(calls[2].kwargs["name"], "Milestone")
        self.assertEqual([v["name"] for v in calls[1].kwargs["singleSelectOptions"]],
                         ["Backlog", "Ready", "In Progress", "In Review", "In Testing", "Done"])
        self.assertEqual(calls[-1].kwargs["value"], {"singleSelectOptionId": "backlog"})

    def test_existing_board_keeps_issue_progress(self):
        self.repo["projectsV2"] = {"totalCount": 1, "nodes": [self.project]}
        self.state.return_value = board_state(setup.STATES, 1)
        self.mutate.return_value = {"item": {"isArchived": False, "fieldValueByName": {"name": "In Testing"}}}
        setup.board()
        self.mutate.assert_called_once()
        self.assertEqual(self.mutate.call_args.args[0], "addProjectV2ItemById")

    def test_existing_custom_board_requires_review(self):
        self.repo["projectsV2"] = {"totalCount": 1, "nodes": [self.project]}
        self.state.return_value = board_state(["Custom"], 1)
        with self.assertRaises(RuntimeError):
            setup.board()
        self.mutate.assert_not_called()

    def test_board_grouped_by_another_field_requires_review(self):
        self.repo["projectsV2"] = {"totalCount": 1, "nodes": [self.project]}
        state = board_state(setup.STATES, 1)
        state["views"]["nodes"][0]["verticalGroupByFields"]["nodes"] = [{"id": "priority"}]
        self.state.return_value = state
        with self.assertRaisesRegex(RuntimeError, "grouped by Status"):
            setup.board()
        self.mutate.assert_not_called()

    @patch.object(setup, "api")
    def test_ruleset_creation_and_repeat(self, api):
        desired = json.loads((SCRIPT.parents[1] / "branch-rules.json").read_text())
        rule = {"name": desired["name"], "id": 42}
        active = [r | {"ruleset_id": 42} for r in desired["rules"]]
        api.side_effect = [[], rule, active, active, [rule], active, active]
        setup.branches()
        setup.branches()
        writes = [c.args[1] for c in api.call_args_list if len(c.args) > 1]
        self.assertEqual(writes, [desired])
        self.assertEqual(desired["conditions"]["ref_name"]["include"], ["refs/heads/main", "refs/heads/develop"])
        self.assertEqual({r["type"] for r in active},
                         {"deletion", "non_fast_forward", "pull_request", "required_status_checks"})

    @patch.object(setup, "api")
    def test_inactive_ruleset_is_not_reported_as_verified(self, api):
        api.side_effect = [[], {"id": 42}, []]
        with self.assertRaises(RuntimeError):
            setup.branches()
