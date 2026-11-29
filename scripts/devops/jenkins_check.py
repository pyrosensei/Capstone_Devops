"""Seed and verify an actual Jenkins Pipeline-from-SCM in the temporary CI lab."""

import argparse
import base64
import json
import re
import time
import xml.etree.ElementTree as ET
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("password_file", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("mode", choices=["seed", "initial", "automatic"])
    parser.add_argument("--revision")
    args = parser.parse_args()

    root = "http://127.0.0.1:18093"
    job = "/job/signaltrace-ci"
    credential = "lab-operator:" + args.password_file.read_text().strip()
    auth = "Basic " + base64.b64encode(credential.encode()).decode()
    opener = build_opener(HTTPCookieProcessor(CookieJar()))

    def call(path, body=None, headers=None):
        request = Request(root + path, data=body, headers={"Authorization": auth, **(headers or {})})
        with opener.open(request, timeout=15) as response:
            return response.status, response.read()

    if args.mode == "seed":
        for _ in range(75):
            try:
                call(job + "/api/json")
                break
            except (URLError, OSError):
                time.sleep(2)
        else:
            raise SystemExit("Authenticated pipeline was unavailable after 150 seconds")
        try:
            with urlopen(root + "/api/json", timeout=10) as response:
                raise RuntimeError(f"Unexpected anonymous Jenkins access: {response.status}")
        except HTTPError as error:
            assert error.code in (401, 403), error.code
            print(f"Anonymous access rejected: HTTP {error.code}")
        crumb = json.loads(call("/crumbIssuer/api/json")[1])
        status, _ = call(job + "/build", b"", {crumb["crumbRequestField"]: crumb["crumb"]})
        print(f"Manual seed accepted: HTTP {status}")
        return

    for _ in range(180):
        try:
            run = json.loads(call(job + "/lastBuild/api/json")[1])
        except HTTPError as error:
            if error.code != 404:
                raise
            time.sleep(3)
            continue
        number = run["number"]
        if run["building"] or (args.mode == "automatic" and number < 2):
            time.sleep(3)
            continue
        log = call(f"{job}/{number}/consoleText")[1].decode()
        revisions = re.findall(r"Checking out Revision ([a-f0-9]{40})", log)
        causes = [item["shortDescription"] for action in run["actions"] for item in action.get("causes", [])]
        (args.evidence / f"jenkins-build-{number}.log").write_text(log)
        print(f"Build #{number}: {run['result']}")
        print("Causes:", ", ".join(causes))
        print("Checkout:", revisions[-1] if revisions else "not found")
        for line in log.splitlines():
            if any(phrase in line for phrase in ("passed, ", "CSV, reset and readiness passed",
                                                 "Report Summary", "Finished:")):
                print(line)
        assert run["result"] == "SUCCESS", f"see jenkins-build-{number}.log"
        assert revisions and revisions[-1] == args.revision, revisions
        if args.mode == "automatic":
            assert any("SCM change" in cause for cause in causes), causes
            for filename in ("coverage.xml", "junit.xml"):
                data = call(f"{job}/{number}/artifact/{filename}")[1]
                (args.evidence / filename).write_bytes(data)
                if filename == "coverage.xml":
                    print("Statement coverage:", ET.fromstring(data).attrib["line-rate"])
            assert "Prediction, three scenarios, CSV, reset and readiness passed." in log
            assert "Report Summary" in log
        return
    raise SystemExit("The expected Jenkins build did not complete before the deadline")


if __name__ == "__main__":
    main()
