"""Configure this repository's milestone board or permanent branches using an authorized gh login."""
import argparse
import json
from pathlib import Path
import subprocess

REPO = "damiano-cacchiarelli/torrent-web-manager"
TITLE = "Torrent Web Manager"
STATES = {
    "Backlog": "GRAY", "Ready": "BLUE", "In Progress": "YELLOW",
    "In Review": "PURPLE", "In Testing": "ORANGE", "Done": "GREEN",
}
STATUS = 'field(name:"Status") { ... on ProjectV2SingleSelectField { id options { id name } } }'


def api(path, body=None):
    command = ["gh", "api", path]
    if body is not None:
        command.extend(["--input", "-"])
    return json.loads(subprocess.check_output(command, input=json.dumps(body) if body else None, text=True))


def graphql(query, **variables):
    return api("graphql", {"query": query, "variables": variables})["data"]


def mutate(name, fields, /, **values):
    input_type = name[0].upper() + name[1:] + "Input"
    query = f"mutation($input:{input_type}!){{{name}(input:$input){{{fields}}}}}"
    return graphql(query, input=values)[name]


def load_repository():
    owner, name = REPO.split("/")
    return graphql("""
        query($owner:String!, $name:String!) {
          repository(owner:$owner, name:$name) {
            id owner { id }
            projectsV2(first:100) { totalCount nodes { id title url closed } }
            issues(first:100, states:[OPEN]) { totalCount nodes { id number } }
          }
        }""", owner=owner, name=name)["repository"]


def find_or_create_project(repo):
    for key in ("projectsV2", "issues"):
        if repo[key]["totalCount"] != len(repo[key]["nodes"]):
            raise RuntimeError("Review the full list before setup. More than 100 entries.")
    matches = [p for p in repo["projectsV2"]["nodes"] if p["title"] == TITLE]
    if len(matches) > 1 or (matches and matches[0]["closed"]):
        raise RuntimeError("Review duplicate or closed projects before setup.")
    if matches:
        return matches[0]
    return mutate("createProjectV2", "projectV2 { id url }", ownerId=repo["owner"]["id"],
                  repositoryId=repo["id"], title=TITLE)["projectV2"]


def project_state(project_id):
    return graphql("""
        query($id:ID!) {
          node(id:$id) { ... on ProjectV2 {
            items(first:1) { totalCount }
            views(first:100) { nodes {
              name layout
              verticalGroupByFields(first:1) { nodes { ... on ProjectV2SingleSelectField { id } } }
            } }
            """ + STATUS + """
          } }
        }""", id=project_id)["node"]


def board():
    repo = load_repository()
    project = find_or_create_project(repo)
    print(project["url"], flush=True)
    pid = project["id"]
    state = project_state(pid)
    field = state["field"]
    if [v["name"] for v in field["options"]] != list(STATES):
        if state["items"]["totalCount"]:
            raise RuntimeError("Review existing Status values before changing a populated project.")
        options = [dict(name=name, color=color, description="") for name, color in STATES.items()]
        mutate("updateProjectV2Field", "projectV2Field { __typename }",
               fieldId=field["id"], singleSelectOptions=options)
    if not any(v["layout"] == "BOARD_LAYOUT" for v in state["views"]["nodes"]):
        mutate("createProjectV2View", "projectV2View { id }",
               projectId=pid, name="Milestone", layout="BOARD_LAYOUT")
    state = project_state(pid)
    options = {v["name"]: v["id"] for v in state["field"]["options"]}
    if list(options) != list(STATES) or not any(
            v["layout"] == "BOARD_LAYOUT"
            and any(group.get("id") == field["id"] for group in v["verticalGroupByFields"]["nodes"])
            for v in state["views"]["nodes"]):
        raise RuntimeError("Could not verify a board grouped by Status with the expected columns.")
    for issue in repo["issues"]["nodes"]:
        # GitHub returns the existing item when the issue is already on the board.
        result = mutate("addProjectV2ItemById", """
            item { id isArchived fieldValueByName(name:"Status") {
              ... on ProjectV2ItemFieldSingleSelectValue { name }
            } }""", projectId=pid, contentId=issue["id"])
        item = result["item"]
        if not item["isArchived"] and not item["fieldValueByName"]:
            mutate("updateProjectV2ItemFieldValue", "projectV2Item { id }",
                   projectId=pid, itemId=item["id"], fieldId=field["id"],
                   value={"singleSelectOptionId": options["Backlog"]})
            print(f"Added #{issue['number']} to Backlog.")


def branches():
    desired = json.loads((Path(__file__).parents[1] / "branch-rules.json").read_text())
    path = f"repos/{REPO}"
    existing = api(path + "/rulesets?per_page=100")
    matches = [rule for rule in existing if rule["name"] == desired["name"]]
    if len(existing) == 100 or len(matches) > 1:
        raise RuntimeError("Review the existing rulesets before setup.")
    if matches:
        rule = matches[0]
    else:
        rule = api(path + "/rulesets", desired)
    for branch in ("main", "develop"):
        active = api(path + "/rules/branches/" + branch)
        enforced = {r["type"]: r.get("parameters", {}) for r in active if r["ruleset_id"] == rule["id"]}
        for required in desired["rules"]:
            params = enforced.get(required["type"])
            if params is None or any(params.get(k) != v for k, v in required.get("parameters", {}).items()):
                raise RuntimeError(f"Check ruleset {rule['id']} on {branch}. Existing rules left intact.")
        print(f"Verified ruleset {rule['id']} on {branch}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("board", "branches"))
    args = parser.parse_args()
    try:
        {"board": board, "branches": branches}[args.target]()
    except subprocess.CalledProcessError:
        parser.exit(1, "GitHub API request failed. Check gh authentication and permissions.\n")
