#!/usr/bin/env python3
"""Pull feedback reports from the Xbox (dev builds of the game) into a folder on this PC.

The dev UWP package (msbuild ... -p:RednukemDevFeedback=true) writes each report to its app
folder, LocalState\\feedback\\<date_time>\\ (shot.png, marked.png, report.txt). This script asks the
console's Device Portal for those folders and copies the new ones to the inbox, as
xbox-<date_time>\\. A folder is first downloaded as "<name>.partial" and renamed when complete,
so whatever watches the inbox never sees half a report. Nothing on the console is changed.

    python extras/devfeedback/pull_feedback.py --host https://<console>:11443               # once
    python extras/devfeedback/pull_feedback.py --host https://<console>:11443 --watch 30    # every 30 s
    python extras/devfeedback/pull_feedback.py --host https://<console>:11443 --list        # just list

--host can also come from the environment (REDNUKEM_XBOX_PORTAL). The inbox is --inbox, else
REDNUKEM_FEEDBACK_INBOX, else a feedback-inbox folder next to this checkout of the repository.

The console is often off: then the script says so in one line and exits with 0 (with --watch it
keeps trying, quietly). Only the Python standard library is needed.

Device Portal REST API used (GET only):
    /api/app/packagemanager/packages                      installed packages
    /api/filesystem/apps/files?knownfolderid=LocalAppData&packagefullname=...&path=...
    /api/filesystem/apps/file?knownfolderid=LocalAppData&packagefullname=...&path=...&filename=...
"""

import argparse
import base64
import json
import os
import shutil
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DEFAULT_HOST = os.environ.get("REDNUKEM_XBOX_PORTAL")
DEFAULT_INBOX = os.environ.get("REDNUKEM_FEEDBACK_INBOX") or os.path.join(os.path.dirname(REPO_ROOT), "feedback-inbox")
PACKAGE_PREFIX = "Ranitado.RednukemSplitScreen"   # the release app and the ".Dev" one
FEEDBACK_PATH = "\\LocalState\\feedback"
FOLDER_TYPE = 16                                  # Device Portal: Type of a folder entry


class Unreachable(Exception):
    pass


class Portal:
    def __init__(self, host, user=None, password=None, timeout=5.0):
        self.host = host.rstrip("/")
        self.timeout = timeout
        # The console's certificate is self-signed: no verification (local network only).
        self.context = ssl.create_default_context()
        self.context.check_hostname = False
        self.context.verify_mode = ssl.CERT_NONE
        self.headers = {"User-Agent": "rednukem-devfeedback-pull"}
        if user:
            token = base64.b64encode(f"{user}:{password or ''}".encode("utf-8")).decode("ascii")
            self.headers["Authorization"] = "Basic " + token

    def get(self, path, params=None):
        url = self.host + path
        if params:
            url += "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
        request = urllib.request.Request(url, headers=self.headers)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout, context=self.context) as response:
                return response.read()
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, OSError) as e:  # off, asleep, wrong address, timeout
            raise Unreachable(str(getattr(e, "reason", e)))

    def get_json(self, path, params=None):
        return json.loads(self.get(path, params).decode("utf-8"))

    def packages(self):
        # "Name" is the display name; the identity is the start of PackageFullName.
        data = self.get_json("/api/app/packagemanager/packages")
        found = []
        for p in data.get("InstalledPackages", []):
            identity = p.get("PackageFullName", "").split("_")[0]
            if identity == PACKAGE_PREFIX or identity.startswith(PACKAGE_PREFIX + "."):
                found.append(p)
        return found

    def list_dir(self, package, path):
        try:
            data = self.get_json("/api/filesystem/apps/files",
                                 {"knownfolderid": "LocalAppData", "packagefullname": package, "path": path})
        except urllib.error.HTTPError:
            return None  # no such folder (no reports yet, or not a dev build)
        return data.get("Items", [])

    def download(self, package, path, filename):
        return self.get("/api/filesystem/apps/file",
                        {"knownfolderid": "LocalAppData", "packagefullname": package, "path": path, "filename": filename})


def pull(portal, inbox, list_only=False, log=print):
    """Copies the reports not in the inbox yet. Returns how many were copied."""
    copied = listed = 0
    packages = portal.packages()
    if not packages:
        log("xbox: the game is not installed")
        return 0
    for package in packages:
        full_name = package["PackageFullName"]
        reports = portal.list_dir(full_name, FEEDBACK_PATH)
        if reports is None:
            continue
        for item in sorted(reports, key=lambda i: i.get("Name", "")):
            name = item.get("Name", "")
            if item.get("Type") != FOLDER_TYPE or not name:
                continue
            folder = FEEDBACK_PATH + "\\" + name
            files = None
            if name.endswith(".partial"):
                # The game is still writing it, or could not rename it: complete once report.txt
                # (written last) is there.
                files = portal.list_dir(full_name, folder) or []
                if not any(f.get("Name") == "report.txt" for f in files):
                    continue
                name = name[:-len(".partial")]
            target = os.path.join(inbox, "xbox-" + name)
            listed += 1
            if list_only:
                log(f"{package['Name']}: {name}" + ("  (pulled)" if os.path.isdir(target) else ""))
                continue
            if os.path.isdir(target):
                continue
            if files is None:
                files = portal.list_dir(full_name, folder) or []
            partial = target + ".partial"
            shutil.rmtree(partial, ignore_errors=True)
            os.makedirs(partial)
            for f in files:
                if f.get("Type") == FOLDER_TYPE:
                    continue
                data = portal.download(full_name, folder, f["Name"])
                with open(os.path.join(partial, f["Name"]), "wb") as out:
                    out.write(data)
            os.replace(partial, target)
            copied += 1
            log(f"xbox: pulled {target}")
    if list_only and not listed:
        log("xbox: no reports on the console")
    return copied


def main():
    parser = argparse.ArgumentParser(description="Pull feedback reports from the Xbox dev build.")
    parser.add_argument("--host", default=DEFAULT_HOST,
                        help="Device Portal address, like https://<console address>:11443 (or REDNUKEM_XBOX_PORTAL)")
    parser.add_argument("--inbox", default=DEFAULT_INBOX, help="folder the reports are copied to")
    parser.add_argument("--user", help="Device Portal user name, if it asks for one")
    parser.add_argument("--password", help="Device Portal password, if it asks for one")
    parser.add_argument("--timeout", type=float, default=5.0, help="seconds to wait for the console")
    parser.add_argument("--watch", type=float, metavar="SECONDS", help="keep pulling every SECONDS")
    parser.add_argument("--list", action="store_true", help="only list the reports on the console")
    args = parser.parse_args()
    if not args.host:
        parser.error("give the console's Device Portal address with --host (or REDNUKEM_XBOX_PORTAL)")

    portal = Portal(args.host, args.user, args.password, args.timeout)
    if not args.list:
        os.makedirs(args.inbox, exist_ok=True)

    was_reachable = None
    while True:
        try:
            n = pull(portal, args.inbox, args.list)
            if not args.watch and not args.list:
                print(f"xbox: {n} new report(s)")
            was_reachable = True
        except Unreachable as e:
            if not args.watch or was_reachable is not False:
                print(f"xbox: not reachable at {args.host} ({e}), nothing pulled")
            was_reachable = False
        except urllib.error.HTTPError as e:
            print(f"xbox: Device Portal answered {e.code} {e.reason}"
                  + (" (needs --user and --password?)" if e.code in (401, 403) else ""))
            if not args.watch:
                return 1
        if not args.watch:
            return 0
        time.sleep(args.watch)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
